"""
llm.py - one tiny client that talks to a model ONLINE or OFFLINE.

  offline  -> a local model running in Ollama on this laptop (no internet needed)
  online   -> a cloud model (Groq, OpenAI, Gemini, OpenRouter, Anthropic, Ollama Cloud ...)
  auto     -> use online when it's configured and reachable, otherwise offline,
              and switch over automatically if one of them fails mid-demo.

Standard library only: nothing to pip install, so it works on a laptop with no internet.

Usage:
    from llm import LLM
    llm = LLM()                      # mode comes from config.env / LLM_MODE (default: auto)
    reply = llm.chat([{"role": "user", "content": "Hi!"}])   # prints as it streams
    print(llm.label())               # e.g. "💻 offline · gemma3:1b"
"""

from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Iterator

ROOT = Path(__file__).resolve().parent.parent

# Windows terminals: make emoji/unicode and colours work.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
if os.name == "nt":
    os.system("")  # enables ANSI colour codes in cmd.exe / PowerShell


# --------------------------------------------------------------------------- config

def _load_config() -> dict:
    """Read config.env (KEY=value lines). Real environment variables win."""
    cfg: dict[str, str] = {}
    for name in ("config.env", ".env"):
        path = ROOT / name
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.split(" #", 1)[0].strip().strip('"').strip("'")
                cfg[k.strip()] = v
            break
    for k, v in os.environ.items():
        if k.startswith(("LLM_", "ONLINE_", "OFFLINE_", "OLLAMA_")):
            cfg[k] = v
    return cfg


# Online providers. All except ollama_cloud speak the OpenAI "chat/completions" format.
PROVIDERS = {
    "groq":         {"base_url": "https://api.groq.com/openai/v1",                          "model": "openai/gpt-oss-20b",    "kind": "openai"},
    "openai":       {"base_url": "https://api.openai.com/v1",                               "model": "gpt-4o-mini",           "kind": "openai"},
    "gemini":       {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai", "model": "gemini-flash-latest",   "kind": "openai"},
    "zai":          {"base_url": "https://api.z.ai/api/paas/v4",                            "model": "glm-4.7-flash",         "kind": "openai"},
    "openrouter":   {"base_url": "https://openrouter.ai/api/v1",                            "model": "meta-llama/llama-3.1-8b-instruct", "kind": "openai"},
    "anthropic":    {"base_url": "https://api.anthropic.com/v1",                            "model": "claude-haiku-5-5",      "kind": "openai"},
    "ollama_cloud": {"base_url": "https://ollama.com",                                      "model": "gpt-oss:120b",          "kind": "ollama"},
    # No API key: big models on Ollama's servers, through the Ollama app after `ollama signin`
    "ollama_signin": {"base_url": "LOCAL",                                                  "model": "gpt-oss:20b-cloud",     "kind": "ollama", "no_key": True},
    "custom":       {"base_url": "",                                                        "model": "",                      "kind": "openai"},
}

# Offline models, best first. We pick the first one that is installed and fits in RAM.
OFFLINE_PREFERENCE = [
    ("gemma3:4b", 16), ("llama3.2:3b", 16),
    ("gemma3:1b", 8),  ("llama3.2:1b", 8),
]

GREEN, YELLOW, RED, CYAN, DIM, BOLD, RESET = (
    "\033[92m", "\033[93m", "\033[91m", "\033[96m", "\033[2m", "\033[1m", "\033[0m")


class LLMError(RuntimeError):
    """A friendly, explain-it-to-a-student error."""


def ram_gb() -> float:
    try:
        if sys.platform.startswith("linux"):
            for line in open("/proc/meminfo"):
                if line.startswith("MemTotal"):
                    return int(line.split()[1]) / 1024 / 1024
        if sys.platform == "darwin":
            return int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 1024**3
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS(); m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 1024**3
    except Exception:
        pass
    return 8.0


def recommended_models(ram: float | None = None) -> list[str]:
    ram = ram_gb() if ram is None else ram
    return ["gemma3:4b", "llama3.2:3b"] if ram >= 15 else ["gemma3:1b", "llama3.2:1b"]


# --------------------------------------------------------------------------- client

class LLM:
    RETRY_ONLINE_AFTER = 60  # seconds to stay offline after the internet drops, then try again

    def __init__(self, mode: str | None = None, offline_model: str | None = None,
                 online_model: str | None = None, quiet: bool = False):
        self.cfg = _load_config()
        self.mode = (mode or self.cfg.get("LLM_MODE", "auto")).lower()
        if self.mode not in ("auto", "online", "offline"):
            raise LLMError(f"LLM_MODE must be auto, online or offline (got '{self.mode}')")
        self.quiet = quiet

        # offline settings
        self.ollama_host = self.cfg.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        if not self.ollama_host.startswith("http"):
            self.ollama_host = "http://" + self.ollama_host
        self._offline_model = offline_model or self.cfg.get("OFFLINE_MODEL") or None
        self.keep_alive = self.cfg.get("OFFLINE_KEEP_ALIVE", "30m")  # keep model in RAM during class

        # online settings
        self.provider = self.cfg.get("ONLINE_PROVIDER", "groq").lower()
        if self.provider not in PROVIDERS:
            raise LLMError(f"Unknown ONLINE_PROVIDER '{self.provider}'. Choose: {', '.join(PROVIDERS)}")
        preset = PROVIDERS[self.provider]
        self.online_kind = preset["kind"]
        self.online_no_key = preset.get("no_key", False)
        self.online_base = (self.cfg.get("ONLINE_BASE_URL") or preset["base_url"]).rstrip("/")
        if self.online_base == "LOCAL":
            self.online_base = self.ollama_host
        self.online_model = online_model or self.cfg.get("ONLINE_MODEL") or preset["model"]
        self.api_key = self.cfg.get("ONLINE_API_KEY", "").strip()
        self.online_timeout = float(self.cfg.get("ONLINE_TIMEOUT", "20"))

        self._online_down_until = 0.0
        self.simulated_cut = False   # pretend the internet is down (safe during a video call)
        self.last_backend: str | None = None   # "online" / "offline" - who answered last
        self.last_model: str | None = None

        # localhost must never go through a proxy (school networks often set one)
        self._local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self._web = urllib.request.build_opener()

    # ---------------------------------------------------------------- status helpers
    def online_configured(self) -> bool:
        return bool((self.api_key or self.online_no_key) and self.online_base and self.online_model)

    def internet_ok(self, timeout: float = 2.5) -> bool:
        u = urllib.parse.urlparse("https://ollama.com" if self.online_no_key
                                  else (self.online_base or "https://1.1.1.1"))
        host = u.hostname or "1.1.1.1"
        port = u.port or (80 if u.scheme == "http" else 443)
        try:
            socket.create_connection((host, port), timeout=timeout).close()
            return True
        except OSError:
            # behind an HTTP proxy direct sockets may fail; trust the proxy if one is set
            return bool(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"))

    def ollama_ok(self) -> bool:
        try:
            self._local.open(self.ollama_host + "/api/version", timeout=2).read()
            return True
        except Exception:
            return False

    def installed_models(self) -> list[str]:
        try:
            data = json.load(self._local.open(self.ollama_host + "/api/tags", timeout=3))
            return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    @property
    def offline_model(self) -> str:
        if self._offline_model:
            return self._offline_model
        installed = self.installed_models()
        names = set(installed) | {n.removesuffix(":latest") for n in installed}
        ram = ram_gb()
        for name, need in OFFLINE_PREFERENCE:
            if name in names and ram >= need - 1:
                self._offline_model = name
                return name
        if installed:  # something else the student pulled - use it
            self._offline_model = installed[0]
            return installed[0]
        return recommended_models(ram)[0]  # not installed yet; error message will say so

    def plan(self) -> list[str]:
        """Order of backends to try for the next request."""
        if self.mode == "offline":
            return ["offline"]
        if self.mode == "online":
            return ["online"]
        online_ready = (self.online_configured() and time.time() >= self._online_down_until
                        and self.internet_ok())
        return ["online", "offline"] if online_ready else ["offline", "online"] \
            if self.online_configured() else ["offline"]

    def label(self, backend: str | None = None) -> str:
        b = backend or self.last_backend or self.plan()[0]
        if b == "online":
            return f"🌐 online · {self.provider}/{self.online_model}"
        return f"💻 offline · {self.offline_model}"

    def simulate_cut(self, on: bool) -> None:
        """Pretend the internet dropped (on) or came back (off), without touching the real Wi-Fi."""
        self.simulated_cut = on
        self._online_down_until = 0.0

    def set_mode(self, mode: str) -> None:
        if mode not in ("auto", "online", "offline"):
            raise LLMError("mode must be auto, online or offline")
        self.mode = mode
        self._online_down_until = 0.0

    # ---------------------------------------------------------------- main API
    def stream(self, messages: list[dict], temperature: float = 0.7,
               max_tokens: int | None = None) -> Iterator[str]:
        """Yield the reply piece by piece. Falls back to the other backend on failure."""
        plan = self.plan()
        errors = []
        for i, backend in enumerate(plan):
            got_any = False
            try:
                gen = (self._stream_online if backend == "online" else self._stream_offline)(
                    messages, temperature, max_tokens)
                for piece in gen:
                    if not got_any:
                        got_any = True
                        self.last_backend = backend
                        self.last_model = self.online_model if backend == "online" else self.offline_model
                    yield piece
                if not got_any:  # empty answer still counts as an answer
                    self.last_backend = backend
                return
            except LLMError as e:
                errors.append(f"{backend}: {e}")
                if backend == "online":
                    self._online_down_until = time.time() + self.RETRY_ONLINE_AFTER
                if i + 1 < len(plan):
                    nxt = plan[i + 1]
                    note = (f"\n[{backend} stopped mid-answer - restarting {nxt}]\n" if got_any
                            else "")
                    self._notice(f"⚠️  {backend} unavailable ({e}). Switching to {nxt}...")
                    if note:
                        yield note
        raise LLMError("No model could answer.\n  " + "\n  ".join(errors) + _fix_hint(self))

    def chat(self, messages: list[dict], temperature: float = 0.7, max_tokens: int | None = None,
             echo: bool = True, prefix: str = "") -> str:
        """Return the full reply. With echo=True it is printed live as it streams."""
        out = []
        if echo and prefix:
            print(prefix, end="", flush=True)
        for piece in self.stream(messages, temperature, max_tokens):
            out.append(piece)
            if echo:
                print(piece, end="", flush=True)
        if echo:
            print()
        return "".join(out)

    def ask(self, prompt: str, system: str | None = None, **kw) -> str:
        msgs = ([{"role": "system", "content": system}] if system else []) + \
               [{"role": "user", "content": prompt}]
        return self.chat(msgs, **kw)

    def warm_up(self) -> bool:
        """Load the offline model into memory so the first live answer is fast."""
        try:
            req = urllib.request.Request(
                self.ollama_host + "/api/generate",
                data=json.dumps({"model": self.offline_model, "prompt": "",
                                 "keep_alive": self.keep_alive}).encode(),
                headers={"Content-Type": "application/json"})
            self._local.open(req, timeout=300).read()
            return True
        except Exception:
            return False

    # ---------------------------------------------------------------- backends
    def _notice(self, msg: str) -> None:
        if not self.quiet:
            print(f"\n{YELLOW}{msg}{RESET}", file=sys.stderr, flush=True)

    def _stream_offline(self, messages, temperature, max_tokens) -> Iterator[str]:
        if not self.ollama_ok():
            raise LLMError("Ollama is not running on this computer")
        model = self.offline_model
        options = {"temperature": temperature}
        if max_tokens:
            options["num_predict"] = max_tokens
        yield from self._ollama_chat(self._local, self.ollama_host, model, messages, options,
                                     headers={}, timeout=300, keep_alive=self.keep_alive)

    def _stream_online(self, messages, temperature, max_tokens) -> Iterator[str]:
        if self.simulated_cut:
            raise LLMError("internet cut (simulated for the demo)")
        if not self.online_configured():
            raise LLMError("no ONLINE_API_KEY set in config.env (or use ONLINE_PROVIDER=ollama_signin)")
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        if self.online_kind == "ollama":
            options = {"temperature": temperature}
            if max_tokens:
                options["num_predict"] = max(max_tokens, 1024) if "gpt-oss" in self.online_model else max_tokens
            if self.online_no_key:
                if not self.ollama_ok():
                    raise LLMError("the Ollama app is not running (needed for ollama_signin)")
                try:
                    yield from self._ollama_chat(self._local, self.online_base, self.online_model,
                                                 messages, options, {}, max(self.online_timeout, 60))
                except LLMError as e:
                    msg = str(e).lower()
                    if "401" in msg or "403" in msg or "unauthorized" in msg or "sign" in msg:
                        raise LLMError("not signed in to Ollama - run:  ollama signin") from e
                    if "not installed" in msg or "not found" in msg:
                        raise LLMError(f"cloud model '{self.online_model}' not available - run:  "
                                       f"ollama pull {self.online_model}") from e
                    raise
                return
            yield from self._ollama_chat(self._web, self.online_base, self.online_model, messages,
                                         options, headers, self.online_timeout)
            return
        body = {"model": self.online_model, "messages": messages, "stream": True,
                "temperature": temperature}
        if max_tokens:
            # reasoning models (e.g. gpt-oss) spend hidden tokens thinking first: leave room
            body["max_tokens"] = max(max_tokens, 1024)
        if "gpt-oss" in self.online_model:
            body["reasoning_effort"] = "low"   # faster answers for a live demo
        if self.provider == "openrouter":
            headers["X-Title"] = "Education Demo Kit"
        resp = self._post(self._web, self.online_base + "/chat/completions", body, headers,
                          self.online_timeout)
        finished = False
        try:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    finished = True
                    return
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if chunk.get("error"):
                    raise LLMError(str(chunk["error"].get("message", chunk["error"]))[:200])
                for choice in chunk.get("choices", []):
                    piece = (choice.get("delta") or {}).get("content")
                    if piece:
                        yield piece
                    if choice.get("finish_reason"):
                        finished = True
        except (OSError, socket.timeout) as e:
            raise LLMError(f"connection lost ({e.__class__.__name__})") from e
        finally:
            resp.close()
        if not finished:
            raise LLMError("connection lost mid-answer")

    def _ollama_chat(self, opener, host, model, messages, options, headers, timeout,
                     keep_alive=None) -> Iterator[str]:
        body = {"model": model, "messages": messages, "stream": True, "options": options}
        if keep_alive:
            body["keep_alive"] = keep_alive
        resp = self._post(opener, host + "/api/chat", body, headers, timeout, model=model)
        try:
            for raw in resp:
                if not raw.strip():
                    continue
                chunk = json.loads(raw)
                if chunk.get("error"):
                    raise LLMError(chunk["error"][:200])
                piece = (chunk.get("message") or {}).get("content", "")
                if piece:
                    yield piece
                if chunk.get("done"):
                    return
        except (OSError, socket.timeout, json.JSONDecodeError) as e:
            raise LLMError(f"connection lost ({e.__class__.__name__})") from e
        finally:
            resp.close()
        raise LLMError("connection lost mid-answer")

    @staticmethod
    def _post(opener, url, body, headers, timeout, model=None):
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              "User-Agent": "EducationDemoKit/1.0", **headers})
        try:
            return opener.open(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            if e.code == 404 and model and "not found" in detail.lower():
                raise LLMError(f"model '{model}' is not installed - run:  ollama pull {model}") from e
            if e.code in (401, 403):
                raise LLMError(f"API key rejected (HTTP {e.code}) - check ONLINE_API_KEY") from e
            if e.code == 429:
                raise LLMError("rate limit reached (HTTP 429) - wait a minute or use offline") from e
            raise LLMError(f"HTTP {e.code}: {detail}") from e
        except (urllib.error.URLError, OSError, socket.timeout) as e:
            reason = getattr(e, "reason", e)
            raise LLMError(f"cannot connect ({reason})") from e


def _fix_hint(llm: LLM) -> str:
    tips = []
    if llm.mode != "online":
        tips.append("Offline: install Ollama (ollama.com/download), then run  "
                    f"ollama pull {recommended_models()[0]}")
    if llm.mode != "offline":
        tips.append("Online: check your internet and ONLINE_API_KEY / ONLINE_MODEL in config.env"
                    if llm.online_configured() else
                    "Online: put ONLINE_API_KEY=... in config.env (see config.example.env)")
        if llm.mode == "online":
            tips.append("Or run fully offline: add --offline, or set LLM_MODE=auto in config.env")
    tips.append("Check everything with:  python setup/check_setup.py")
    return "\n\nHow to fix:\n  - " + "\n  - ".join(tips)


# --------------------------------------------------------------------------- CLI helpers

def mode_from_argv(default: str | None = None) -> str | None:
    """Lets every demo accept --online / --offline / --auto."""
    for flag in ("online", "offline", "auto"):
        if f"--{flag}" in sys.argv:
            return flag
    return default


def banner(title: str, llm: LLM) -> None:
    line = "═" * 62
    print(f"{CYAN}{line}\n  {BOLD}{title}{RESET}{CYAN}\n{line}{RESET}")
    print(f"  Mode: {BOLD}{llm.mode}{RESET}   Next answer from: {llm.label(llm.plan()[0])}")
    if llm.mode == "auto" and not llm.online_configured():
        print(f"  {DIM}(no ONLINE_API_KEY set - running fully offline){RESET}")
    print()


if __name__ == "__main__":
    llm = LLM(mode=mode_from_argv())
    banner("llm.py self-test", llm)
    try:
        llm.ask("In one sentence, say hello to a classroom of students.", prefix=f"{GREEN}AI:{RESET} ")
        print(f"{DIM}answered by {llm.label()}{RESET}")
    except LLMError as e:
        print(f"{RED}{e}{RESET}")
