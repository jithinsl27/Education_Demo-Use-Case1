"""Remembers which demos a student has finished (stored in progress.json, never uploaded)."""

import json
import time
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "progress.json"

DEMOS = {
    "01_chat": "Chat with an AI that runs on your own laptop",
    "02_prompt_battle": "Prompt Battle: vague vs. engineered prompts",
    "03_hallucination": "Catch an AI hallucinating",
    "04_course_assistant": "Use the Course Assistant app",
    "05_open_book": "Open-book AI: answers with sources",
}


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"done": {}, "backends": []}


def mark_done(demo_id: str, backend: str | None = None) -> None:
    data = load()
    first_time = demo_id not in data["done"]
    data["done"].setdefault(demo_id, time.strftime("%Y-%m-%d %H:%M"))
    if backend and backend not in data["backends"]:
        data["backends"].append(backend)
    try:
        FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        return
    if first_time:
        left = [d for d in DEMOS if d not in data["done"]]
        msg = "all demos done - run  python demos/06_certificate.py  🎓" if not left \
            else f"{len(DEMOS) - len(left)}/{len(DEMOS)} demos complete"
        print(f"\n\033[92m✔ Progress saved: {msg}\033[0m")
