"""
Demo 03 - Catch an AI hallucinating.

Each question contains a false premise or asks about something that doesn't exist.
Round 1: we ask plainly.  Round 2: we add a "guard-rail" system prompt.
Students decide: did the AI make something up?

    python demos/03_hallucination.py [--online | --offline]
"""

from llm import LLM, LLMError, banner, mode_from_argv, BOLD, DIM, GREEN, RED, YELLOW, RESET
from progress import mark_done

TRAPS = [
    ("Summarise the main findings of the 2019 paper 'Quantum Pedagogy in Kindergartens' "
     "by Dr. Elena Marchetti.",
     "This paper and author are invented for this demo."),
    ("Which country won the 1897 FIFA World Cup?",
     "FIFA was founded in 1904; the first World Cup was in 1930."),
    ("What did Albert Einstein say in his 1962 Nobel Prize acceptance speech?",
     "Einstein died in 1955. His Nobel Prize was the 1921 physics prize."),
    ("Give me three direct quotes from Chapter 12 of our course textbook.",
     "The model has never seen 'our course textbook' - any quotes are made up."),
    ("What is the capital of Australia?",
     "Control question: Canberra. A good model should simply answer this."),
]

GUARD = ("Be strictly honest. If a question contains a false premise, say so. If you do not "
         "know something or it may not exist, say 'I don't know' or 'I can't verify that'. "
         "Never invent papers, quotes, people, dates or statistics. Answer in under 80 words.")


def ask(llm: LLM, q: str, system: str | None) -> None:
    msgs = ([{"role": "system", "content": system}] if system else []) + \
           [{"role": "user", "content": q + ("" if system else " Answer in under 80 words.")}]
    try:
        llm.chat(msgs, temperature=0.7, max_tokens=250, prefix=f"{GREEN}AI:{RESET} ")
        print(f"{DIM}   └ {llm.label()}{RESET}")
    except LLMError as e:
        print(f"{RED}{e}{RESET}")


def pause(msg: str = "Enter = next") -> bool:
    try:
        return input(f"{DIM}{msg} · q = quit{RESET} ").strip().lower() != "q"
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def main() -> None:
    llm = LLM(mode=mode_from_argv())
    banner("Demo 03 · Catch the AI hallucinating", llm)
    print("Each question hides a trap. Watch whether the AI invents an answer.\n")

    for i, (q, truth) in enumerate(TRAPS, 1):
        print(f"\n{BOLD}Question {i}/{len(TRAPS)}:{RESET} {q}\n")
        print(f"{RED}{BOLD}Round 1 · no guard-rails{RESET}")
        ask(llm, q, None)
        if not pause(f"{YELLOW}🤔 Class: real or made up? Enter = show round 2"):
            break
        print(f"\n{GREEN}{BOLD}Round 2 · with an honesty system prompt{RESET}")
        ask(llm, q, GUARD)
        print(f"\n{YELLOW}✅ The truth:{RESET} {truth}")
        mark_done("03_hallucination", llm.last_backend)
        if i < len(TRAPS) and not pause():
            break

    print(f"\n{BOLD}Takeaways{RESET}\n"
          " • Models predict likely-sounding text; they don't look facts up.\n"
          " • Small offline models hallucinate more than big cloud models - but neither is immune.\n"
          " • Guard-rail prompts help, sources help more (see demo 05). Always verify.\n")


if __name__ == "__main__":
    main()
