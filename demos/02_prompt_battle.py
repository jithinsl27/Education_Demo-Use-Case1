"""
Demo 02 - Prompt Battle.

Round type A: the SAME model gets a vague prompt and an engineered prompt.
Round type B: the SAME prompt goes to the offline (laptop) model and the online (cloud) model.

The class votes for the winner after each round.

    python demos/02_prompt_battle.py [--online | --offline]
"""

from llm import LLM, LLMError, banner, mode_from_argv, BOLD, CYAN, DIM, GREEN, RED, YELLOW, RESET
from progress import mark_done

BATTLES = [
    {
        "topic": "Explain photosynthesis",
        "vague": "explain photosynthesis",
        "engineered": (
            "You are a science teacher for 11-year-olds.\n"
            "Explain photosynthesis in exactly 3 bullet points, each under 20 words.\n"
            "Then give one everyday analogy, and end with one quiz question (no answer)."),
    },
    {
        "topic": "Write a study plan",
        "vague": "make me a study plan",
        "engineered": (
            "I'm a university student with an Intro to Statistics exam in 5 days. "
            "I can study 2 hours per day and I'm weakest at hypothesis testing.\n"
            "Make a day-by-day plan as a table (Day | Topic | Activity | Minutes). "
            "Put hypothesis testing early and leave Day 5 for a practice exam."),
    },
    {
        "topic": "Feedback on an essay intro",
        "vague": "is this good? 'Technology is very important in today's world and it has many good and bad effects.'",
        "engineered": (
            "Act as a kind but honest writing tutor. Here is the first sentence of my essay "
            "on AI in schools:\n'Technology is very important in today's world and it has "
            "many good and bad effects.'\nGive: 1) one strength, 2) the biggest weakness, "
            "3) a rewritten version that states a clear argument. Max 80 words total."),
    },
]


def fight(llm: LLM, label: str, prompt: str, colour: str) -> None:
    print(f"\n{colour}{BOLD}━━ {label} ━━{RESET}")
    print(f"{DIM}Prompt: {prompt}{RESET}\n")
    try:
        llm.chat([{"role": "user", "content": prompt}], temperature=0.4, max_tokens=400)
        print(f"{DIM}   └ {llm.label()}{RESET}")
    except LLMError as e:
        print(f"{RED}{e}{RESET}")


def vote() -> None:
    try:
        input(f"\n{YELLOW}🗳️  Class vote: which answer wins? (press Enter to continue){RESET} ")
    except (EOFError, KeyboardInterrupt):
        print()


def prompt_vs_prompt(llm: LLM, battle: dict) -> None:
    print(f"\n{BOLD}Round: {battle['topic']}{RESET} - same model, two prompts")
    fight(llm, "🥊 Fighter 1: the vague prompt", battle["vague"], RED)
    fight(llm, "🥊 Fighter 2: the engineered prompt", battle["engineered"], GREEN)
    print(f"\n{DIM}What changed? Role · audience · format · length · constraints.{RESET}")
    vote()


def offline_vs_online(prompt: str) -> None:
    off, on = LLM(mode="offline"), LLM(mode="online")
    if not on.online_configured():
        print(f"{YELLOW}Online model not configured (no ONLINE_API_KEY) - skipping this round.{RESET}")
        return
    print(f"\n{BOLD}Round: laptop vs cloud{RESET} - same prompt, two models")
    fight(off, f"💻 Laptop model ({off.offline_model})", prompt, CYAN)
    fight(on, f"🌐 Cloud model ({on.provider}/{on.online_model})", prompt, GREEN)
    print(f"\n{DIM}Discuss: quality vs privacy vs cost vs needing the internet.{RESET}")
    vote()


def main() -> None:
    llm = LLM(mode=mode_from_argv())
    banner("Demo 02 · Prompt Battle", llm)
    while True:
        print(f"{BOLD}Pick a battle:{RESET}")
        for i, b in enumerate(BATTLES, 1):
            print(f"  {i}. {b['topic']}  (vague vs engineered)")
        print(f"  {len(BATTLES) + 1}. Your own prompt: vague vs engineered")
        print(f"  {len(BATTLES) + 2}. Laptop model vs cloud model (same prompt)")
        print("  q. Quit")
        try:
            choice = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if choice in ("q", "quit", "exit"):
            return
        try:
            n = int(choice)
        except ValueError:
            continue
        try:
            if 1 <= n <= len(BATTLES):
                prompt_vs_prompt(llm, BATTLES[n - 1])
            elif n == len(BATTLES) + 1:
                vague = input("Vague prompt: ").strip()
                eng = input("Engineered prompt: ").strip()
                if vague and eng:
                    prompt_vs_prompt(llm, {"topic": "Your battle", "vague": vague, "engineered": eng})
            elif n == len(BATTLES) + 2:
                p = input("Prompt for both models (Enter = default): ").strip() or BATTLES[0]["engineered"]
                offline_vs_online(p)
            else:
                continue
        except (EOFError, KeyboardInterrupt):
            print()
            return
        mark_done("02_prompt_battle", llm.last_backend)
        print()


if __name__ == "__main__":
    main()
