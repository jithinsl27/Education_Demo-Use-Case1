# Week 2 · Prompt engineering

## What is a prompt?
A prompt is the input text you give a language model. The same model can give very different answers depending on how the prompt is written.

## The RACE checklist
A strong prompt usually covers four things, remembered as RACE:
- Role: who the model should act as, for example "a patient maths tutor".
- Audience: who the answer is for, for example "a first-year student".
- Constraints: length, tone, what to avoid.
- Example or format: a table, bullet points, or a sample of the output you want.

## Techniques
Few-shot prompting means including one or more worked examples in the prompt so the model copies the pattern. Chain-of-thought prompting asks the model to reason step by step before answering, which often helps with maths and logic. A system prompt is a hidden instruction that sets the model's behaviour for the whole conversation.

## Temperature
Temperature controls randomness. A low temperature such as 0.2 gives focused, repeatable answers that suit factual tasks. A high temperature such as 0.9 gives more varied, creative answers that suit brainstorming.
