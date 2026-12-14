# MistakeMate 🧠 — a fractions tutor that remembers your mistakes

**Studio1 Buildathon 2026 · PS-03: Adaptive Tutoring from Past Mistakes · Path 1 (Geniffy inside a product)**

## The problem
Students preparing for Bengal board and national exams make the same mistakes for months.
Practice apps track **scores**, not **misunderstandings**, so a student who adds the denominators in
`1/2 + 1/3 = 2/5` just sees "wrong" again and again. Teachers with batches of 60+ students can't
follow every student's gaps.

**Who it's for:** a school student practising fractions (class 5–8, or anyone revising basics), and
their teacher who wants to see the common mistakes across a batch.

## What MistakeMate does
1. **Spots the misconception, not just the wrong answer.** It knows 5 common fraction mistakes and
   recognises each one from the answer the student types (for example, `2/5` for `1/2 + 1/3` means
   "added the denominators").
2. **Remembers it with Geniffy.** Every misconception is saved to that student's own memory space.
3. **Plans the next session around it.** Days later, the tutor reads the student's memory, shows
   "Last time you struggled with…", and picks questions — even the topic — that target that exact
   mistake.
4. **Retires the mistake once it's mastered.** After 2 correct answers in a row, the memory is
   corrected to "MASTERED", so the mistake stops coming back (the earlier note stays in Geniffy's
   history).
5. **Teacher view.** A shared batch memory shows which mistakes are most common and who made them.
6. **Bengali and English**, switchable at any time.

**Memory ON vs OFF:** a toggle in the sidebar turns Geniffy off. With memory off, the tutor knows
nothing about past sessions and can't target the student's mistakes — the key moment fails.

## Where and how Geniffy is used
All Geniffy code is in [`app.py`](app.py).

| What | Geniffy call | Where in the code |
|---|---|---|
| Connect with the API key from `.env` | `Geniffy()` | [`get_client()`](app.py#L207-L209) |
| One private memory space per student | `client.space("student_<name>")` | [`space_id_for()`](app.py#L212-L214), [`start_session()`](app.py#L379) |
| Save each wrong answer **with the misconception behind it** and the date | `memories.add(text, labels=...)` | [`save_memory()`](app.py#L217-L224), called from [`handle_answer()`](app.py#L426-L432) |
| Recap of the student's past at the start of every session | `briefing(cue=...)` | [`start_session()`](app.py#L381) |
| Find which mistakes are still open, to plan the session | `search(...)` | [`misconception_memories()`](app.py#L240-L250), [`open_misconceptions()`](app.py#L253-L261) |
| Retire a mastered mistake, keeping the earlier note in history | `memories.correct(id, new_text)` | [`retire_misconception()`](app.py#L264-L283) |
| Shared batch space for the teacher | `client.space("batch_aot_2026")` + `ask(...)` + `search(...)` | [teacher view](app.py#L461-L483) |

The tutor's decisions come from memory: the plan ("Today's plan"), the target mistake, and the topic
of the next question are all chosen from what Geniffy returns.

## Demo flow (the save-and-return moment)
1. Start a session as **Riya**. Answer `1/2 + 1/3` with `2/5`.
   → "Mistake spotted: Adding/subtracting the denominators" — saved to Geniffy.
2. Close the page. Come back later, start a session as **Riya** again.
   → "Last time you struggled with: 🎯 Adding/subtracting the denominators". The questions now target it.
3. Answer 2 questions correctly → 🎈 "Mistake retired — mastered!" (`memories.correct`).
4. Turn **memory OFF** and start again → the tutor remembers nothing.
5. Open the **Teacher** view → common mistakes across the batch.

## Mistakes it can spot
| Topic | Misconception | Example |
|---|---|---|
| Add / subtract | Adding/subtracting the denominators | `1/2 + 1/3 = 2/5` |
| Add / subtract | Keeping one denominator without converting | `1/2 + 1/3 = 2/3` |
| Add / subtract | Common denominator, numerators not scaled | `1/2 + 1/3 = 2/6` |
| Multiply | Cross-multiplying (mixing up × with ÷) | `2/3 × 1/5 = 10/3` |
| Multiply | Keeping the denominator when multiplying | `2/3 × 1/5 = 2/3` |

Questions are generated so that every misconception produces a different answer, which lets the
tutor tell them apart reliably — no AI guessing needed for diagnosis.

## Run it yourself
Requires Python 3.9+ and a Geniffy API key (from the Geniffy app → API keys).

```bash
pip install -r requirements.txt
```

Create a file named `.env` in the project folder (it is git-ignored, never commit it):

```
GENIFFY_API_KEY=gnf_live_your_key_here
```

Then run:

```bash
python -m streamlit run app.py
```

`test_geniffy.py` is a small script that checks your key works: it saves one memory and reads it back.

## Tech
Python · Streamlit · Geniffy Python SDK · python-dotenv

## Data
Only test data is used (made-up student names). Each student's memory lives in its own Geniffy space.

## Team
Built solo by **Arijit Kumar Das** ([@arijit20077](https://github.com/arijit20077)) for Studio1 Buildathon 2026, Kolkata.