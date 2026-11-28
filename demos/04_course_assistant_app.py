"""
Demo 04 - Course Assistant web app.

A chat page in your browser that answers questions about the course notes in course/,
with an Auto / Online / Offline switch at the top and a badge on every answer showing
which model replied. Pull the Wi-Fi during the demo: Auto keeps answering offline.

    python demos/04_course_assistant_app.py              # opens http://localhost:8000
    python demos/04_course_assistant_app.py --share      # students on the same Wi-Fi can open it
    python demos/04_course_assistant_app.py --port 8080 --no-browser

No extra packages needed (Python standard library only).
"""

import json
import socket
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from llm import LLM, LLMError, mode_from_argv, BOLD, CYAN, DIM, GREEN, RESET
from progress import mark_done
from retrieval import Index, format_sources

INDEX = Index()
DEFAULT_MODE = mode_from_argv() or LLM(quiet=True).mode
_clients: dict[str, LLM] = {}
_lock = threading.Lock()
_cut = {"on": False}  # simulated internet cut, shared by all clients


def client(mode: str) -> LLM:
    mode = mode if mode in ("auto", "online", "offline") else DEFAULT_MODE
    with _lock:
        if mode not in _clients:
            _clients[mode] = LLM(mode=mode, quiet=True)
        c = _clients[mode]
        if c.simulated_cut != _cut["on"]:
            c.simulate_cut(_cut["on"])
        return c


SYSTEM = """You are the friendly AI course assistant for AI101 (Introduction to AI).
Help students understand the material, quiz them, and answer questions about the course.
Base course facts (deadlines, grading, policies, people) ONLY on the course notes below and cite
them like [1]. If the notes don't cover something course-specific, say so and suggest asking the
teaching team. For general explanations you may use your own knowledge, but keep it accurate.
Keep answers short and well structured (under 150 words unless asked for more).

MOST RELEVANT COURSE NOTES:
{sources}"""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt, *args):  # keep the terminal clean for the demo
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/status"):
            llm = client("auto")
            self._json({
                "default_mode": DEFAULT_MODE,
                "offline_ready": llm.ollama_ok() and bool(llm.installed_models()),
                "offline_model": llm.offline_model,
                "online_configured": llm.online_configured(),
                "online_ready": llm.online_configured() and llm.internet_ok() and not _cut["on"],
                "cut": _cut["on"],
                "online_model": f"{llm.provider}/{llm.online_model}",
                "auto_next": llm.plan()[0],
                "sections": len(INDEX.chunks),
            })
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path == "/api/cut":
            _cut["on"] = not _cut["on"]
            return self._json({"cut": _cut["on"]})
        if self.path != "/api/chat":
            return self._json({"error": "not found"}, 404)
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            messages = [m for m in req.get("messages", [])
                        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)][-12:]
            mode = req.get("mode", DEFAULT_MODE)
        except Exception:
            return self._json({"error": "bad request"}, 400)
        if not messages or messages[-1]["role"] != "user":
            return self._json({"error": "last message must be from the user"}, 400)

        hits = INDEX.search(messages[-1]["content"], k=3)
        llm = client(mode)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        def send(obj):
            self.wfile.write((json.dumps(obj) + "\n").encode())
            self.wfile.flush()

        try:
            send({"sources": [f"{h['source']} · {h['heading']}" for h in hits]})
            full = [{"role": "system", "content": SYSTEM.format(sources=format_sources(hits) or "(none matched)")}]
            sent_backend = None
            for piece in llm.stream(full + messages, temperature=0.4):
                if llm.last_backend != sent_backend:
                    sent_backend = llm.last_backend
                    send({"backend": sent_backend, "label": llm.label()})
                send({"t": piece})
            send({"done": True, "backend": llm.last_backend, "label": llm.label()})
            mark_done("04_course_assistant", llm.last_backend)
        except LLMError as e:
            send({"error": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass


def lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    port = 8000
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    host = "0.0.0.0" if "--share" in sys.argv else "127.0.0.1"
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://localhost:{port}"
    print(f"{CYAN}{BOLD}Demo 04 · Course Assistant{RESET}")
    print(f"  Open {GREEN}{url}{RESET}   (default mode: {DEFAULT_MODE}, {len(INDEX.chunks)} note sections)")
    if host == "0.0.0.0":
        print(f"  Students on the same Wi-Fi: {GREEN}http://{lan_ip()}:{port}{RESET}")
    print(f"  {DIM}Ctrl+C to stop{RESET}")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI101 Course Assistant</title>
<style>
:root{--bg:#f6f7fb;--card:#fff;--ink:#1d2433;--muted:#6b7385;--line:#e3e6ee;--accent:#3b5bdb;--on:#1c7c54;--off:#7048e8;--warn:#c2410c}
@media (prefers-color-scheme:dark){:root{--bg:#12151c;--card:#1b1f29;--ink:#e8ebf2;--muted:#9aa3b5;--line:#2a3040;--accent:#748ffc;--on:#40c08a;--off:#a68bff;--warn:#fb923c}}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink);display:flex;flex-direction:column;height:100vh}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;padding:14px 20px;background:var(--card);border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0}h1 small{color:var(--muted);font-weight:400}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden}
.seg button{border:0;background:none;color:var(--ink);padding:7px 14px;font:inherit;font-size:14px;cursor:pointer}
.seg button.active{background:var(--accent);color:#fff}
.status{display:flex;gap:14px;font-size:13px;color:var(--muted)}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;background:#aaa}
.dot.ok{background:var(--on)}.dot.bad{background:var(--warn)}
main{flex:1;overflow-y:auto;padding:20px;display:flex;flex-direction:column;gap:14px;max-width:860px;width:100%;margin:0 auto}
.msg{padding:12px 16px;border-radius:14px;max-width:85%;white-space:pre-wrap;word-wrap:break-word}
.user{align-self:flex-end;background:var(--accent);color:#fff}
.bot{align-self:flex-start;background:var(--card);border:1px solid var(--line)}
.meta{font-size:12px;color:var(--muted);margin-top:8px;white-space:normal}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-weight:600;color:#fff;margin-right:6px}
.badge.online{background:var(--on)}.badge.offline{background:var(--off)}
.err{color:var(--warn)}
.chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;padding:0 20px 8px}
.chips button{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 12px;font:inherit;font-size:13px;cursor:pointer}
form{display:flex;gap:10px;padding:12px 20px 20px;max-width:860px;width:100%;margin:0 auto}
textarea{flex:1;resize:none;border:1px solid var(--line);border-radius:12px;padding:12px;font:inherit;background:var(--card);color:var(--ink);height:52px}
form button{border:0;border-radius:12px;background:var(--accent);color:#fff;font:inherit;font-weight:600;padding:0 20px;cursor:pointer}
form button:disabled{opacity:.5}
.cutbtn{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:7px 14px;font:inherit;font-size:14px;cursor:pointer}
.cutbtn.on{background:var(--warn);color:#fff;border-color:var(--warn)}
.empty{color:var(--muted);text-align:center;margin-top:8vh}
</style></head><body>
<header>
  <h1>🎓 AI101 Course Assistant <small>· answers from your course notes</small></h1>
  <div class="seg" id="seg">
    <button data-m="auto">⚡ Auto</button><button data-m="online">🌐 Online</button><button data-m="offline">💻 Offline</button>
  </div>
  <button id="cut" class="cutbtn" title="Pretend the internet dropped - safe on a video call">✂️ Cut internet</button>
  <div class="status"><span><i class="dot" id="dOff"></i><span id="tOff">Offline</span></span><span><i class="dot" id="dOn"></i><span id="tOn">Online</span></span></div>
</header>
<main id="log"><div class="empty" id="empty">Ask about deadlines, grading, AI policy, or any week's topic.<br>Switch <b>Online / Offline</b> at any time — each answer shows which model replied.</div></main>
<div class="chips">
  <button>When is the final project due, and what's the late penalty?</button>
  <button>Quiz me with 3 questions on prompt engineering</button>
  <button>Explain tokens like I'm 12</button>
  <button>Make 5 flashcards on responsible AI</button>
  <button>Can I use AI tools in my assignments?</button>
</div>
<form id="f"><textarea id="q" placeholder="Ask the course assistant…  (Enter to send)"></textarea><button id="send">Send</button></form>
<script>
let mode = null, history = [], busy = false;
const $ = id => document.getElementById(id);
function setMode(m){ mode = m; document.querySelectorAll('#seg button').forEach(b => b.classList.toggle('active', b.dataset.m === m)); }
document.querySelectorAll('#seg button').forEach(b => b.onclick = () => setMode(b.dataset.m));
document.querySelectorAll('.chips button').forEach(b => b.onclick = () => ask(b.textContent));
async function status(){
  try{
    const s = await (await fetch('/api/status')).json();
    if(!mode) setMode(s.default_mode);
    $('cut').classList.toggle('on', s.cut); $('cut').textContent = s.cut ? '🔌 Restore internet' : '✂️ Cut internet';
    $('dOff').className = 'dot ' + (s.offline_ready ? 'ok' : 'bad'); $('tOff').textContent = 'Offline · ' + s.offline_model;
    $('dOn').className = 'dot ' + (s.online_ready ? 'ok' : 'bad');
    $('tOn').textContent = s.online_configured ? 'Online · ' + s.online_model : 'Online · no API key';
  }catch(e){ $('dOff').className = $('dOn').className = 'dot bad'; $('tOff').textContent = 'App server stopped'; }
}
status(); setInterval(status, 8000);
function esc(s){ return s.replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }
function render(s){ return esc(s).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>'); }
function bubble(cls, html){ $('empty')?.remove(); const d = document.createElement('div'); d.className = 'msg ' + cls; d.innerHTML = html; $('log').appendChild(d); $('log').scrollTop = 1e9; return d; }
async function ask(text){
  text = text.trim(); if(!text || busy) return;
  busy = true; $('send').disabled = true; $('q').value = '';
  bubble('user', esc(text)); history.push({role:'user', content:text});
  const d = bubble('bot', '<span class="body">…</span><div class="meta"></div>');
  const body = d.querySelector('.body'), meta = d.querySelector('.meta');
  let answer = '', sources = [], label = '', backend = '';
  try{
    const r = await fetch('/api/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({messages: history, mode})});
    const reader = r.body.getReader(), dec = new TextDecoder(); let buf = '';
    while(true){
      const {value, done} = await reader.read(); if(done) break;
      buf += dec.decode(value, {stream:true}); let i;
      while((i = buf.indexOf('\n')) >= 0){
        const line = buf.slice(0, i); buf = buf.slice(i + 1); if(!line.trim()) continue;
        const ev = JSON.parse(line);
        if(ev.sources) sources = ev.sources;
        if(ev.backend){ backend = ev.backend; label = ev.label; }
        if(ev.t){ answer += ev.t; body.innerHTML = render(answer); $('log').scrollTop = 1e9; }
        if(ev.error){ body.innerHTML = '<span class="err">' + esc(ev.error).replace(/\n/g,'<br>') + '</span>'; }
      }
    }
  }catch(e){ body.innerHTML = '<span class="err">Lost connection to the app server.</span>'; }
  if(answer){ history.push({role:'assistant', content:answer}); }
  else { history.pop(); }
  if(backend) meta.innerHTML = '<span class="badge ' + backend + '">' + (backend === 'online' ? '🌐 ONLINE' : '💻 OFFLINE') + '</span>' + esc(label.replace(/^\S+ \S+ · /,''))
     + (sources.length ? '<br>📎 ' + sources.map(esc).join(' &nbsp;·&nbsp; ') : '');
  busy = false; $('send').disabled = false; $('q').focus(); status();
}
$('cut').onclick = async () => { await fetch('/api/cut', {method:'POST'}); status(); };
$('f').onsubmit = e => { e.preventDefault(); ask($('q').value); };
$('q').onkeydown = e => { if(e.key === 'Enter' && !e.shiftKey){ e.preventDefault(); ask($('q').value); } };
</script></body></html>"""


if __name__ == "__main__":
    main()
