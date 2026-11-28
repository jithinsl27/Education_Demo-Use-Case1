# Education Demo Kit · AI that runs online *and* offline

Hands-on AI demos for the classroom. Every demo runs on a **local model on your laptop** (no internet, no API key, no GPU) and can also use a **cloud model** when you're online. In the default `auto` mode it switches over automatically: if the Wi-Fi drops mid-demo, the next answer simply comes from the laptop.

**🌐 No install? Try the browser playground:** https://jithinsl27.github.io/Education_Demo-Use-Case1/ — 8 Gen AI for Education demos where a small AI runs inside your browser (free, no key, no limit). Guided labs for faculty: [FACULTY_LABS.md](FACULTY_LABS.md).

Inside: **5 demos · a course-assistant web app · 15 student tasks · 🎓 a completion certificate when you finish**

## What you need

- [Ollama](https://ollama.com/download) (free) · Python 3.10+ · ~5 GB disk
- No cloud account, no API key, no GPU (a key is only needed for the optional online mode)
- 8 GB RAM → `gemma3:1b` / `llama3.2:1b`
- 16 GB RAM → `gemma3:4b` / `llama3.2:3b`

No `pip install` needed: everything uses the Python standard library.

## Three steps

**1 · Install Ollama** from [ollama.com/download](https://ollama.com/download)

**2 · Clone the repo and run the setup script**

```bash
git clone https://github.com/jithinsl27/Education_Demo-Use-Case1
cd Education_Demo-Use-Case1
bash setup/setup.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File setup\setup.ps1   # Windows
```

The script picks the right model for your RAM, downloads it, creates `config.env` and checks everything.

**3 · Start chatting**

```bash
python demos/01_chat_offline.py
```

(On macOS/Linux use `python3` if `python` isn't found. On Windows, if you see *"Python was not found"*, install it with `winget install -e --id Python.Python.3.12`, open a **new** PowerShell window, and use `py` instead of `python`, e.g. `py demos\01_chat_offline.py`.)

## The demos

| Demo | What it shows |
|------|---------------|
| `01_chat_offline.py` | Chat with an AI that runs on your laptop. Type `/online`, `/offline` or `/auto` to switch live. |
| `02_prompt_battle.py` | Vague vs engineered prompts, and **laptop model vs cloud model** on the same prompt. Class votes on the winner. |
| `03_hallucination.py` | Trick questions that make the AI invent things, then the same questions with an honesty prompt. |
| `04_course_assistant_app.py` | A browser chat app that answers from the course notes, with an Auto / Online / Offline switch and a badge on every answer. |
| `05_open_book.py` | Closed-book vs open-book (RAG): the AI searches `course/` and cites its sources. |
| `06_certificate.py` | Generates your printable 🎓 certificate once demos 01–05 are done. |

Every demo accepts `--online`, `--offline` or `--auto`, e.g. `python demos/05_open_book.py --offline`.

## Online mode (optional)

1. Get a key. Free options: [Groq](https://console.groq.com/keys) or [Google Gemini](https://aistudio.google.com/apikey). OpenAI, Anthropic, OpenRouter, Ollama Cloud and any OpenAI-compatible server also work.
2. In `config.env` set:
   ```
   ONLINE_PROVIDER=groq
   ONLINE_API_KEY=your-key-here
   ```
3. Run `python setup/check_setup.py`. It sends a test question to both models and tells you what's ready.

`config.env` is git-ignored, so your key is never committed.

| `LLM_MODE` | Behaviour |
|------------|-----------|
| `auto` (default) | Cloud model when a key is set and the internet works; laptop model otherwise. If one fails mid-answer, it retries on the other. After a drop it tries the cloud again after 60 s. |
| `online` | Cloud only. |
| `offline` | Laptop only. Works with Wi-Fi off. |

## Presenter checklist for a live session

1. **Before the class:** run `python setup/check_setup.py`. You want `💻 Offline: READY`. It also loads the model into memory, so the first answer is fast (it stays loaded for 30 min, see `OFFLINE_KEEP_ALIVE`).
2. Keep `LLM_MODE=auto`. If the venue Wi-Fi is bad, the demo keeps going on the laptop model.
3. **The wow moment:** in demo 01 or the web app, ask a question online, then turn Wi-Fi off and ask again. The badge flips from 🌐 ONLINE to 💻 OFFLINE and the conversation continues.
4. Want students to use the web app on their phones? `python demos/04_course_assistant_app.py --share` prints a link for anyone on the same Wi-Fi.
5. Showing the certificate before finishing the demos: `python demos/06_certificate.py --preview`.

## Presenting on Google Meet, Zoom or Teams

- **Don't switch Wi-Fi off** - you'd drop the call. Show the fallback with a *simulated* cut instead:
  - Demo 01: type `/cut` (online model "loses internet", the next answer comes from the laptop), then `/restore`.
  - Demo 04 web app: click **✂️ Cut internet** / **🔌 Restore internet** at the top.
- Share a **single window** (terminal or browser tab), not your whole screen, and never open `config.env` while sharing - it holds your API key.
- Remote attendees can't open `localhost` links; they watch your shared screen. (`--share` only works on the same Wi-Fi.)
- Close other heavy apps: the local model and the video call share the laptop's CPU. `gemma3:1b` is the safest choice.
- Turn on Windows "Do not disturb" so notifications don't pop up on the shared screen.

## Use your own course material

Replace the files in `course/` with your own `.md` or `.txt` notes (use `##` headings to split them into sections). Demos 04 and 05 pick them up automatically.

## Project layout

```
Education_Demo-Use-Case1/
├─ demos/        01_chat · 02_prompt_battle · 03_hallucination
│               04_course_assistant_app · 05_open_book · 06_certificate
│               llm.py (online/offline client) · retrieval.py · progress.py
├─ course/       sample AI101 notes used by demos 04 and 05
├─ setup/        setup.sh · setup.ps1 · check_setup.py
├─ config.example.env
└─ STUDENT_PROJECTS.md  (9 projects + 6 think-first tasks)
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Ollama is not running` | Open the Ollama app, or run `ollama serve` in another terminal. |
| `model 'gemma3:1b' is not installed` | `ollama pull gemma3:1b` |
| First answer is slow | Normal: the model is loading. Run `check_setup.py` before class to pre-load it. |
| `API key rejected` | Check `ONLINE_API_KEY` and `ONLINE_PROVIDER` in `config.env`. |
| Cloud model name not found | Set `ONLINE_MODEL=` to a model your provider currently lists. |
| Laptop is slow or runs out of memory | Use a 1B model: `OFFLINE_MODEL=gemma3:1b` in `config.env`. |
