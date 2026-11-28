# Student projects 🚀

15 tasks: **6 think-first tasks** (no code, 15–30 min each) and **9 build projects** (1–6 hours).
Every project works fully offline with Ollama. Add `--online` to compare with a cloud model.

Finished all 5 demos? Run `python demos/06_certificate.py` for your 🎓 certificate.

---

## Part A · Think first (no code)

**T1 · Spot the hallucination.** Run `demos/03_hallucination.py`. Write 3 trick questions of your own that make the model invent something. Which "trap" worked best, and why do you think it did?

**T2 · Laptop vs cloud.** In `demos/02_prompt_battle.py` choose *Laptop model vs cloud model* and run 3 prompts. Make a table: quality, speed, privacy, cost, needs internet. Which would you let a school use for student essays, and why?

**T3 · The privacy line.** List 5 kinds of information you would *never* paste into a cloud AI, and 3 you would only put in an offline model. Explain your reasoning in one sentence each.

**T4 · Prompt surgery.** Take a vague prompt you've used before. Rewrite it with the RACE checklist (Role, Audience, Constraints, Example/format — see `course/week2_prompting.md`). Run both. What changed?

**T5 · Who's responsible?** An AI course assistant tells a student the wrong deadline and they submit late. Who is responsible: the student, the teacher, the tool maker? Write 150 words arguing one position, then 50 words for the other side.

**T6 · Design a fair AI policy.** Read the "Use of AI tools" section of `course/syllabus.md`. Rewrite it for a school you know: what is allowed, what is not, and how students declare AI use.

---

## Part B · Build projects

Each one starts from code already in `demos/`. Import the shared client:

```python
from llm import LLM
llm = LLM()                       # auto: online if available, otherwise offline
answer = llm.ask("Your prompt here", system="You are ...")
```

| # | Project | Start from | Level |
|---|---------|-----------|-------|
| P1 | **Quiz generator** – turn any `course/*.md` file into 5 multiple-choice questions with answers, then let the user take the quiz in the terminal and score it. | `05_open_book.py`, `retrieval.py` | ⭐ |
| P2 | **Flashcard maker** – generate Q/A flashcards from your notes and save them as a CSV you can import into Anki or Quizlet. | `llm.py` | ⭐ |
| P3 | **Explain-it-3-ways** – one concept explained for a 10-year-old, a university student and an expert, side by side. | `02_prompt_battle.py` | ⭐ |
| P4 | **Your own course assistant** – replace the files in `course/` with notes from a real subject and change the system prompt in the app. | `04_course_assistant_app.py` | ⭐⭐ |
| P5 | **Study-plan builder** – ask for exam date, hours per day and weak topics; output a day-by-day table and save it as Markdown. | `llm.py` | ⭐⭐ |
| P6 | **Essay feedback bot** – paste a paragraph, get feedback on argument, structure and grammar using a rubric you write. Must never rewrite the whole essay. | `03_hallucination.py` (system prompts) | ⭐⭐ |
| P7 | **Hallucination scoreboard** – run the same 10 trick questions on every model you have (offline + online) and score how often each one admits "I don't know". Show a results table. | `03_hallucination.py` | ⭐⭐⭐ |
| P8 | **Language-practice partner** – a chat that only replies in the language you're learning, corrects your mistakes at the end of each reply, and keeps a list of words you got wrong. | `01_chat_offline.py` | ⭐⭐⭐ |
| P9 | **Better open-book search** – improve `retrieval.py` (e.g. smaller chunks, synonyms, or embeddings with `ollama pull nomic-embed-text`) and measure whether answers to 10 test questions get more accurate. | `retrieval.py`, `05_open_book.py` | ⭐⭐⭐ |

### What to hand in
1. Your code or prompts.
2. Three screenshots: one working, one where the AI got something wrong, one comparing offline vs online.
3. A short reflection (max 300 words): what the AI did well, where it failed, and how you'd make it safer.
