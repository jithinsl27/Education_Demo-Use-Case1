"""
check_setup.py - is this laptop ready for the demo?

    python setup/check_setup.py           # check everything + test a real answer offline and online
    python setup/check_setup.py --quick   # skip the test answers

Run it the morning of a live session. It also warms the offline model up so the
first answer in front of the class is fast.
"""

import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "demos"))
from llm import LLM, LLMError, ram_gb, recommended_models, ROOT, BOLD, DIM, GREEN, RED, YELLOW, RESET  # noqa: E402

ok_all = True


def row(ok, label, detail="", warn=False):
    global ok_all
    if ok:
        mark = f"{GREEN}✔{RESET}"
    elif warn:
        mark = f"{YELLOW}!{RESET}"
    else:
        mark, ok_all = f"{RED}✘{RESET}", False
    print(f"  {mark} {label:<26} {DIM}{detail}{RESET}")


def test(llm: LLM, name: str) -> bool:
    t = time.time()
    try:
        out = "".join(llm.stream([{"role": "user", "content": "Reply with just the word: ready"}],
                                 temperature=0, max_tokens=10)).strip()
        row(True, f"{name} test answer", f"'{out[:30]}' in {time.time() - t:.1f}s · {llm.label()}")
        return True
    except LLMError as e:
        lines = [l.strip() for l in str(e).splitlines() if l.strip()]
        reason = next((l.split(":", 1)[1].strip() for l in lines if l.lower().startswith(name.lower() + ":")),
                      lines[0] if lines else "unknown error")
        row(False, f"{name} test answer", reason, warn=(name == "Online"))
        return False


def main():
    quick = "--quick" in sys.argv
    print(f"\n{BOLD}Education Demo Kit · setup check{RESET}\n")

    v = sys.version_info
    row(v >= (3, 10), "Python 3.10+", f"found {v.major}.{v.minor}.{v.micro}")
    ram = ram_gb()
    row(ram >= 7, "RAM", f"{ram:.0f} GB → recommended models: {', '.join(recommended_models(ram))}", warn=True)
    free = shutil.disk_usage(ROOT).free / 1024**3
    row(free >= 5, "Free disk space", f"{free:.0f} GB (need ~5 GB)", warn=True)
    cfg = ROOT / "config.env"
    row(cfg.exists(), "config.env", "found" if cfg.exists() else "missing - copy config.example.env to config.env", warn=True)

    llm = LLM(quiet=True)
    print(f"\n{BOLD}Offline (local model via Ollama){RESET}")
    running = llm.ollama_ok()
    row(shutil.which("ollama") is not None, "Ollama installed",
        shutil.which("ollama") or "get it from ollama.com/download", warn=running)
    row(running, "Ollama running", llm.ollama_host if running else "start the Ollama app, or run: ollama serve")
    models = llm.installed_models()
    row(bool(models), "Models downloaded", ", ".join(models) or f"run: ollama pull {recommended_models(ram)[0]}")
    offline_ok = False
    if running and models:
        row(True, "Offline model to use", llm.offline_model)
        if not quick:
            print(f"  {DIM}warming up {llm.offline_model} (first load can take ~30s)...{RESET}")
            llm.warm_up()
            offline_ok = test(LLM(mode="offline", quiet=True), "Offline")

    print(f"\n{BOLD}Online (cloud model) - optional{RESET}")
    online_ok = False
    if not llm.online_configured():
        row(False, "API key", "none set - online mode off (fine for an offline-only class)", warn=True)
    else:
        row(True, "Provider / model", f"{llm.provider} / {llm.online_model}")
        net = llm.internet_ok()
        row(net, "Internet reachable", "https://ollama.com" if llm.online_no_key else llm.online_base, warn=True)
        if net and not quick:
            online_ok = test(LLM(mode="online", quiet=True), "Online")

    print(f"\n{BOLD}Live demo readiness{RESET}  (LLM_MODE={llm.mode})")
    if quick:
        print(f"  {DIM}--quick: test answers skipped{RESET}")
    else:
        print(f"  💻 Offline: {'READY' if offline_ok else 'NOT READY'}")
        print(f"  🌐 Online:  {'READY' if online_ok else 'not available'}")
        if offline_ok and online_ok:
            print(f"  {GREEN}{BOLD}✅ Both work. In auto mode the demo falls back to offline if the Wi-Fi drops.{RESET}")
        elif offline_ok:
            print(f"  {GREEN}✅ Offline works - every demo will run without internet.{RESET}")
        elif online_ok:
            print(f"  {YELLOW}⚠️  Only online works - if the Wi-Fi fails, the demo stops. Install a local model!{RESET}")
        else:
            print(f"  {RED}❌ No model can answer yet - fix the ✘ items above.{RESET}")
    print(f"\nNext:  python demos/01_chat_offline.py\n")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
