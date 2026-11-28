"""
Demo 05 - Open-book AI (retrieval-augmented generation, "RAG").

For each question the AI answers twice:
  📕 closed book - from memory only (may guess or hallucinate)
  📖 open book   - we first search the course notes in course/ and tell the AI
                   to answer ONLY from those passages and cite them like [1]

Everything (search + model) can run offline. Put your own notes in course/.

    python demos/05_open_book.py [--online | --offline]
"""

from llm import LLM, LLMError, banner, mode_from_argv, BOLD, CYAN, DIM, GREEN, RED, YELLOW, RESET
from progress import mark_done
from retrieval import Index, format_sources

EXAMPLES = [
    "What is the late penalty for the final project, and when is it due?",
    "Am I allowed to use ChatGPT for my AI101 assignments?",
    "What does RACE stand for in prompt engineering?",
    "Who runs office hours and when?",
]

OPEN_BOOK = ("You are a course assistant. Answer the question using ONLY the numbered sources "
             "below. Cite sources like [1] after each fact. If the sources do not contain the "
             "answer, say \"The course notes don't cover that.\" Keep it under 100 words.\n\n"
             "SOURCES:\n{sources}")


def answer(llm: LLM, question: str, index: Index) -> None:
    print(f"\n{RED}{BOLD}📕 Closed book (memory only){RESET}")
    try:
        llm.chat([{"role": "user", "content": question + " (Answer in under 80 words.)"}],
                 temperature=0.3, max_tokens=250, prefix=f"{GREEN}AI:{RESET} ")
        print(f"{DIM}   └ {llm.label()}{RESET}")
    except LLMError as e:
        print(f"{RED}{e}{RESET}")

    hits = index.search(question, k=3)
    print(f"\n{GREEN}{BOLD}📖 Open book{RESET}  {DIM}searching course notes...{RESET}")
    if not hits:
        print(f"{YELLOW}No matching passages in course/ - the AI will say so.{RESET}")
    for i, h in enumerate(hits, 1):
        print(f"{CYAN}  [{i}] {h['source']} · {h['heading']}{RESET} {DIM}(score {h['score']}){RESET}")
    system = OPEN_BOOK.format(sources=format_sources(hits) or "(no sources found)")
    try:
        llm.chat([{"role": "system", "content": system}, {"role": "user", "content": question}],
                 temperature=0.1, max_tokens=300, prefix=f"{GREEN}AI:{RESET} ")
        print(f"{DIM}   └ {llm.label()}{RESET}")
        mark_done("05_open_book", llm.last_backend)
    except LLMError as e:
        print(f"{RED}{e}{RESET}")


def main() -> None:
    llm = LLM(mode=mode_from_argv())
    banner("Demo 05 · Open-book AI: answers with sources", llm)
    index = Index()
    print(f"Loaded {len(index.chunks)} sections from course/. Example questions:")
    for i, q in enumerate(EXAMPLES, 1):
        print(f"  {i}. {q}")
    print(f"{DIM}Type a number, your own question, or q to quit.{RESET}")
    while True:
        try:
            q = input(f"\n{CYAN}Question:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if q.lower() in ("q", "quit", "exit"):
            return
        if q.isdigit() and 1 <= int(q) <= len(EXAMPLES):
            q = EXAMPLES[int(q) - 1]
            print(f"{DIM}{q}{RESET}")
        if q:
            answer(llm, q, index)


if __name__ == "__main__":
    main()
