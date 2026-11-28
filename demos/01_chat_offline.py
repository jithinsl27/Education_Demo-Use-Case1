"""
Demo 01 - Chat with an AI running on YOUR laptop.

    python demos/01_chat_offline.py            # auto: online if available, else offline
    python demos/01_chat_offline.py --offline  # force the local model
    python demos/01_chat_offline.py --online   # force the cloud model

Live-demo trick: start chatting, then switch Wi-Fi OFF. In auto mode the next
answer comes from the local model - same conversation, no restart.

Commands while chatting:  /online  /offline  /auto  /cut  /restore  /status  /clear  /quit

On a video call (Google Meet, Zoom, Teams) don't switch Wi-Fi off - you'd drop the call.
Type /cut instead: the online model "loses internet", auto mode falls back to the laptop,
and /restore brings it back.
"""

from llm import LLM, LLMError, banner, mode_from_argv, GREEN, CYAN, DIM, RED, RESET
from progress import mark_done

SYSTEM = ("You are a friendly teaching assistant for a classroom demo. "
          "Keep answers short (under 120 words) and clear for students.")


def main() -> None:
    llm = LLM(mode=mode_from_argv())
    banner("Demo 01 · Chat with an AI on your own laptop", llm)
    print(f"{DIM}Commands: /online /offline /auto /cut /restore /status /clear /quit"
          f"\nTry: 'Explain what a neural network is to a 12-year-old'{RESET}\n")

    history = [{"role": "system", "content": SYSTEM}]
    while True:
        try:
            text = input(f"{CYAN}You:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye! 👋")
            return
        if not text:
            continue
        cmd = text.lower()
        if cmd in ("/quit", "/exit", "quit", "exit"):
            print("Bye! 👋")
            return
        if cmd in ("/online", "/offline", "/auto"):
            llm.set_mode(cmd[1:])
            print(f"{DIM}Mode → {llm.mode}. Next answer from: {llm.label(llm.plan()[0])}{RESET}\n")
            continue
        if cmd in ("/cut", "/restore"):
            llm.simulate_cut(cmd == "/cut")
            print(f"{DIM}{'✂️  Internet cut (simulated) - the next answer must come from the laptop.' if cmd == '/cut' else '🔌 Internet restored (simulated).'}{RESET}\n")
            continue
        if cmd == "/status":
            print(f"{DIM}Mode: {llm.mode} | online configured: {llm.online_configured()} | "
                  f"Ollama running: {llm.ollama_ok()} | next: {llm.label(llm.plan()[0])}{RESET}\n")
            continue
        if cmd == "/clear":
            history = history[:1]
            print(f"{DIM}Conversation cleared.{RESET}\n")
            continue

        history.append({"role": "user", "content": text})
        try:
            reply = llm.chat(history, prefix=f"{GREEN}AI:{RESET} ")
        except LLMError as e:
            history.pop()
            print(f"{RED}{e}{RESET}\n")
            continue
        history.append({"role": "assistant", "content": reply})
        print(f"{DIM}   └ {llm.label()}{RESET}\n")
        mark_done("01_chat", llm.last_backend)


if __name__ == "__main__":
    main()
