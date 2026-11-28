"""Small secure gateway in front of Ollama on Cloud Run (Python standard library only).

It also serves the playground web page itself (from ./site), so the Cloud Run address
is a complete web app: open it in any browser and it uses this server's AI.

Ollama has no password, so it listens only inside the container (127.0.0.1:11434).
This gateway is the only thing exposed to the internet. It:
  * answers only the playground's web address (ALLOWED_ORIGINS) and handles CORS
  * allows chat only (POST /api/chat) plus a model list and a health check,
    never pull/delete/create or any other Ollama endpoint
  * always uses the configured MODEL and caps answer length and prompt size
  * limits requests per person (IP) per minute and per day, plus a daily total
  * does not log or store what people type

Environment:
  PORT             port to listen on (Cloud Run sets this)
  MODEL            model to serve, e.g. gemma3:4b
  ALLOWED_ORIGINS  comma-separated, e.g. https://jithinsl27.github.io
  PER_MINUTE       requests per IP per minute (default 90; a whole college Wi-Fi shares one IP)
  PER_DAY          requests per IP per day (default 4000)
  DAILY_TOTAL      requests per day for everyone together (default 15000)
  MAX_TOKENS       longest answer, in tokens (default 800)
  MAX_PROMPT_CHARS largest request, in characters (default 16000)
  OLLAMA           upstream address (default http://127.0.0.1:11434)
  OPEN_WINDOW      optional "START/END" in ISO format with time zone, e.g.
                   2026-11-28T14:00+05:30/2026-11-28T18:00+05:30. Outside it, chat is refused.
"""
import http.client
import json
import os
import threading
import time
from datetime import datetime, timezone
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORT = int(os.environ.get("PORT", "8080"))
MODEL = os.environ.get("MODEL", "gemma3:4b")
ORIGINS = {o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()}
PER_MINUTE = int(os.environ.get("PER_MINUTE", "90"))
PER_DAY = int(os.environ.get("PER_DAY", "4000"))
DAILY_TOTAL = int(os.environ.get("DAILY_TOTAL", "15000"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "800"))
MAX_PROMPT_CHARS = int(os.environ.get("MAX_PROMPT_CHARS", "16000"))
WINDOW = None
if os.environ.get("OPEN_WINDOW", "").strip():
    a, b = os.environ["OPEN_WINDOW"].split("/")
    WINDOW = (datetime.fromisoformat(a.strip()), datetime.fromisoformat(b.strip()))


def window_state():
    """(is_open, message) for the session time window."""
    if not WINDOW:
        return True, ""
    now = datetime.now(timezone.utc)
    start, end = WINDOW
    when = f"{start.strftime('%-d %b %Y, %-I:%M %p')} to {end.strftime('%-I:%M %p')} India time"
    if now < start:
        return False, f"The trainer's cloud AI opens at {start.strftime('%-I:%M %p')} India time on {start.strftime('%-d %b %Y')} (open until {end.strftime('%-I:%M %p')})."
    if now >= end:
        return False, f"The trainer's cloud AI session has ended (it was open {when})."
    return True, ""


# Latest playground page is fetched from GitHub Pages (so page edits need no redeploy),
# cached for a couple of minutes; the copy built into the image is the fallback.
SITE_URL = os.environ.get("SITE_URL", "https://jithinsl27.github.io/Education_Demo-Use-Case1/").rstrip("/") + "/"
_site_cache = {}


def site_file(name):
    import urllib.request
    hit = _site_cache.get(name)
    if hit and time.time() - hit[0] < 120:
        return hit[1]
    if SITE_URL.startswith("http"):
        try:
            req = urllib.request.Request(SITE_URL + name, headers={"User-Agent": "GenAIEduGateway/1.0"})
            with urllib.request.urlopen(req, timeout=5) as r:
                body = r.read()
            _site_cache[name] = (time.time(), body)
            return body
        except Exception:
            pass
    if hit:
        return hit[1]
    with open(os.path.join(SITE, name), "rb") as f:
        return f.read()


SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
STATIC = {"/signature.png": "image/png"}


UP = urlparse(os.environ.get("OLLAMA", "http://127.0.0.1:11434"))

_lock = threading.Lock()
_minute = defaultdict(deque)          # ip -> request times in the last 60 s
_day = defaultdict(int)               # ip -> requests today
_day_key = [time.strftime("%Y-%m-%d"), 0]   # [date, total today]


def allow(ip):
    """Return None if allowed, else a friendly reason."""
    now = time.time()
    with _lock:
        today = time.strftime("%Y-%m-%d")
        if _day_key[0] != today:
            _day.clear()
            _day_key[:] = [today, 0]
        q = _minute[ip]
        while q and now - q[0] > 60:
            q.popleft()
        if _day_key[1] >= DAILY_TOTAL:
            return "The trainer's cloud AI has reached today's limit. Please try again tomorrow."
        if _day[ip] >= PER_DAY:
            return "Your network has reached today's limit on the trainer's cloud AI. Please try again tomorrow."
        if len(q) >= PER_MINUTE:
            return "The cloud AI is very busy right now. Please wait a few seconds and click Run again."
        q.append(now)
        _day[ip] += 1
        _day_key[1] += 1
    return None


class Gateway(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GenAIEduGateway/1.0"

    def log_message(self, fmt, *args):     # status lines only, never request bodies
        print("%s %s" % (self.command, args[1] if len(args) > 1 else ""), flush=True)

    # ---------------------------------------------------------------- helpers
    def origin_ok(self):
        o = (self.headers.get("Origin") or "").rstrip("/")
        if not o and self.headers.get("Sec-Fetch-Site") == "same-origin":
            return True, ""                      # the page served by this server itself
        if o and o == "https://" + (self.headers.get("Host") or ""):
            return True, o                       # same server, browser sent Origin anyway
        return (o in ORIGINS) if ORIGINS else True, o

    def cors(self, origin):
        if origin and (not ORIGINS or origin in ORIGINS or origin == "https://" + (self.headers.get("Host") or "")):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Max-Age", "3600")

    def reply(self, code, obj, origin=""):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.cors(origin)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def client_ip(self):
        xff = self.headers.get("X-Forwarded-For", "")
        return xff.split(",")[0].strip() or self.client_address[0]

    def static(self, path):
        name = "index.html" if path in ("/", "/index.html") else path.lstrip("/")
        try:
            body = site_file(name)
        except OSError:
            return self.reply(404, {"error": "not found"})
        ctype = STATIC.get(path, "text/html; charset=utf-8")
        if name == "index.html":   # tell the page to use this server's AI
            body = body.replace(b"<head>", b'<head>\n<meta name="cloud-ai" content="same-origin">', 1)
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    # ---------------------------------------------------------------- routes
    def do_OPTIONS(self):
        ok, origin = self.origin_ok()
        self.send_response(204 if ok else 403)
        self.cors(origin if ok else "")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        ok, origin = self.origin_ok()
        path = self.path.split("?")[0]
        if path == "/health":
            return self.reply(200, {"ok": True, "model": MODEL}, origin if ok else "")
        if path in ("/", "/index.html") or path in STATIC:
            return self.static(path)
        if path in ("/api/tags", "/api/version"):
            if not ok:
                return self.reply(403, {"error": "This AI server only answers the training playground."})
            if path == "/api/version":
                return self.reply(200, {"version": "gateway"}, origin)
            is_open, msg = window_state()
            return self.reply(200, {"models": [{"name": MODEL}], "open": is_open, "message": msg}, origin)
        self.reply(404, {"error": "not found"}, origin if ok else "")

    def do_POST(self):
        ok, origin = self.origin_ok()
        if not ok:
            return self.reply(403, {"error": "This AI server only answers the training playground."})
        if self.path.split("?")[0] != "/api/chat":
            return self.reply(404, {"error": "not found"}, origin)
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = 0
        if n <= 0 or n > MAX_PROMPT_CHARS * 2:
            return self.reply(413, {"error": "That text is too long for the cloud AI. Please shorten it."}, origin)
        try:
            req = json.loads(self.rfile.read(n))
            msgs = [{"role": str(m.get("role", "user"))[:16], "content": str(m.get("content", ""))}
                    for m in req.get("messages", []) if isinstance(m, dict)][-12:]
        except Exception:
            return self.reply(400, {"error": "bad request"}, origin)
        if not msgs or sum(len(m["content"]) for m in msgs) > MAX_PROMPT_CHARS:
            return self.reply(413, {"error": "That text is too long for the cloud AI. Please shorten it."}, origin)
        is_open, msg = window_state()
        if not is_open:
            return self.reply(403, {"error": msg}, origin)
        why = allow(self.client_ip())
        if why:
            return self.reply(429, {"error": why}, origin)

        opts = req.get("options") if isinstance(req.get("options"), dict) else {}
        try:
            temp = max(0.0, min(1.5, float(opts.get("temperature", 0.7))))
        except (TypeError, ValueError):
            temp = 0.7
        try:
            npred = max(1, min(MAX_TOKENS, int(opts.get("num_predict", MAX_TOKENS))))
        except (TypeError, ValueError):
            npred = MAX_TOKENS
        upstream = json.dumps({"model": MODEL, "messages": msgs, "stream": True, "keep_alive": -1,
                               "options": {"temperature": temp, "num_predict": npred}}).encode()

        conn = http.client.HTTPConnection(UP.hostname, UP.port or 80, timeout=300)
        try:
            conn.request("POST", "/api/chat", upstream, {"Content-Type": "application/json"})
            r = conn.getresponse()
        except OSError:
            conn.close()
            return self.reply(503, {"error": "The cloud AI is starting up. Please click Run again in a few seconds."}, origin)
        if r.status != 200:
            detail = r.read()[:300].decode("utf-8", "replace")
            conn.close()
            return self.reply(502, {"error": "Cloud AI error: " + detail}, origin)

        self.send_response(200)
        self.cors(origin)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            while True:
                line = r.readline()
                if not line:
                    break
                self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass                      # the browser pressed Stop or closed the tab
        finally:
            conn.close()


if __name__ == "__main__":
    print(f"window={os.environ.get('OPEN_WINDOW') or 'always open'}", flush=True)
    print(f"gateway on :{PORT} -> {UP.geturl()} model={MODEL} origins={sorted(ORIGINS) or 'ANY'}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Gateway).serve_forever()
