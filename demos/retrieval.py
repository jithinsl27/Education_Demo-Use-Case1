"""
retrieval.py - tiny "search engine" over the course notes in course/.

Splits every .md / .txt file into sections and ranks them with BM25 (a classic
keyword-ranking formula). No embeddings, no downloads: works fully offline.
Drop your own notes into course/ and they are picked up automatically.
"""

import math
import re
from collections import Counter
from pathlib import Path

COURSE_DIR = Path(__file__).resolve().parent.parent / "course"

STOP = set("""a an and are as at be but by can do does for from has have how i if in into is it
its me my of on or our so that the their them then there these this to was we what when where
which who why will with you your about should would could tell explain please""".split())


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in words if w not in STOP]


def load_chunks(folder: Path = COURSE_DIR) -> list[dict]:
    chunks = []
    for path in sorted(list(folder.glob("*.md")) + list(folder.glob("*.txt"))):
        text = path.read_text(encoding="utf-8", errors="replace")
        title = path.stem
        m = re.search(r"^#\s+(.+)$", text, re.M)
        if m:
            title = m.group(1).strip()
        for part in re.split(r"(?m)^##\s+", text):
            part = part.strip()
            if not part or part.startswith("# "):
                continue
            heading, _, body = part.partition("\n")
            chunks.append({"source": path.name, "doc": title, "heading": heading.strip(),
                           "text": body.strip(), "tokens": tokens(heading + " " + body)})
    return chunks


class Index:
    def __init__(self, folder: Path = COURSE_DIR):
        self.chunks = load_chunks(folder)
        self.df = Counter(t for c in self.chunks for t in set(c["tokens"]))
        self.avg = sum(len(c["tokens"]) for c in self.chunks) / max(len(self.chunks), 1)

    def search(self, query: str, k: int = 3) -> list[dict]:
        q = tokens(query)
        n = len(self.chunks)
        scored = []
        for c in self.chunks:
            tf = Counter(c["tokens"])
            s = 0.0
            for t in q:
                if t in tf:
                    idf = math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                    s += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(c["tokens"]) / self.avg))
            if s > 0:
                scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        return [dict(c, score=round(s, 2)) for s, c in scored[:k]]

    def full_text(self, max_chars: int = 9000) -> str:
        """All notes in one string (for the course assistant's system prompt)."""
        out = "\n\n".join(f"[{c['source']} · {c['heading']}]\n{c['text']}" for c in self.chunks)
        return out[:max_chars]


def format_sources(hits: list[dict]) -> str:
    return "\n\n".join(f"[{i}] ({h['source']} · {h['heading']})\n{h['text']}"
                       for i, h in enumerate(hits, 1))
