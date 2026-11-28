"""
Demo 06 - Your completion certificate 🎓

Checks that you finished demos 01-05, asks your name, and creates a printable
certificate in certificates/ (open it in a browser, then Print → Save as PDF).

    python demos/06_certificate.py
    python demos/06_certificate.py --preview   # presenter: show a sample without finishing the demos
"""

import hashlib
import html
import re
import sys
import time
import webbrowser
from pathlib import Path

from progress import DEMOS, load
from llm import BOLD, DIM, GREEN, RED, YELLOW, RESET

OUT = Path(__file__).resolve().parent.parent / "certificates"


def build(name: str, done: dict, backends: list[str], preview: bool) -> Path:
    today = time.strftime("%d %B %Y")
    code = hashlib.sha256(f"{name}|{sorted(done.items())}".encode()).hexdigest()[:10].upper()
    rows = "".join(f"<li>✔ {html.escape(DEMOS[d])}</li>" for d in DEMOS if d in done)
    ran = {"offline": "💻 offline (on-device)", "online": "🌐 online (cloud)"}
    ran_on = " and ".join(ran[b] for b in ("offline", "online") if b in backends) or "a local model"
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Certificate · {html.escape(name)}</title>
<style>
@page{{size:A4 landscape;margin:0}}body{{margin:0;background:#eef0f5;font-family:Georgia,'Times New Roman',serif}}
.c{{width:277mm;height:190mm;margin:10mm auto;background:#fff;border:3mm double #2f4a9e;padding:16mm 22mm;box-sizing:border-box;text-align:center;position:relative}}
h1{{font-size:40px;letter-spacing:3px;color:#2f4a9e;margin:6px 0 2px}}.sub{{font-size:15px;letter-spacing:5px;color:#777;text-transform:uppercase}}
.name{{font-size:46px;font-style:italic;margin:22px 0 6px;border-bottom:1px solid #bbb;display:inline-block;padding:0 30px}}
p{{font-size:17px;color:#333;margin:8px 0}}ul{{list-style:none;padding:0;margin:14px auto;font-size:15px;color:#333;line-height:1.7;font-family:system-ui,sans-serif}}
.foot{{position:absolute;bottom:14mm;left:22mm;right:22mm;display:flex;justify-content:space-between;font:13px system-ui,sans-serif;color:#555}}
.seal{{font-size:54px}}.wm{{position:absolute;top:40%;left:0;right:0;font:bold 90px system-ui;color:rgba(200,0,0,.12);transform:rotate(-18deg)}}
@media print{{body{{background:#fff}}.c{{margin:0 auto}}}}
</style></head><body><div class="c">
{'<div class="wm">PREVIEW</div>' if preview else ''}
<div class="seal">🎓</div><div class="sub">Certificate of completion</div>
<h1>Hands-on AI · Education Demo Kit</h1>
<p>This certifies that</p><div class="name">{html.escape(name)}</div>
<p>has completed every hands-on demo, running AI models {ran_on}:</p>
<ul>{rows}</ul>
<div class="foot"><span>Date: {today}</span><span>github.com/jithinsl27/Education_Demo-Use-Case1</span><span>Code: {code}</span></div>
</div></body></html>"""
    OUT.mkdir(exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "student"
    path = OUT / f"certificate_{slug}{'_preview' if preview else ''}.html"
    path.write_text(page, encoding="utf-8")
    return path


def main() -> None:
    preview = "--preview" in sys.argv
    data = load()
    done, backends = data.get("done", {}), data.get("backends", [])
    print(f"{BOLD}🎓 Demo 06 · Completion certificate{RESET}\n")
    for d, title in DEMOS.items():
        mark = f"{GREEN}✔{RESET}" if d in done else f"{RED}✘{RESET}"
        print(f"  {mark} {d}  {DIM}{title}{RESET}")
    missing = [d for d in DEMOS if d not in done]
    if missing and not preview:
        print(f"\n{YELLOW}Almost there! Finish the demos marked ✘, then run this again.{RESET}")
        return
    if preview:
        done = {d: "preview" for d in DEMOS}
        backends = backends or ["offline", "online"]
    try:
        name = input(f"\nYour name for the certificate: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if not name:
        print("No name entered.")
        return
    path = build(name[:60], done, backends, preview)
    print(f"\n{GREEN}🎉 Certificate saved: {path}{RESET}\n{DIM}Opening it - use Print → Save as PDF to keep a copy.{RESET}")
    webbrowser.open(path.as_uri())
    print(f"\nNext: pick a project from STUDENT_PROJECTS.md 🚀")


if __name__ == "__main__":
    main()
