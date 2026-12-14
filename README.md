# MistakeMate 🧠 — a maths tutor that remembers your mistakes

**Studio1 Buildathon 2026 · PS-03: Adaptive Tutoring from Past Mistakes · Path 1 (Geniffy inside a product)**

## The problem
Students preparing for Bengal board and national exams make the same mistakes for months.
Practice apps track **scores**, not **misunderstandings**, so a student who adds the denominators in
`1/2 + 1/3 = 2/5`, or forgets the ½ in the area of a triangle, just sees "wrong" again and again.
Teachers with batches of 60+ students can't follow every student's gaps.

**Who it's for:** school students (class 4–9) practising maths, and their teachers who want to see
the common mistakes across a batch.

## A structured course in 4 levels
| Level | Name | Questions | Mistakes it spots |
|---|---|---|---|
| 1 🔢 | Number Basics | + − × ÷ with whole numbers | forgetting to carry, not borrowing, times-table slips, wrong operation |
| 2 🍕 | Fraction Basics | add, subtract, multiply, divide fractions | adding denominators, keeping one denominator, numerators not scaled, cross-multiplying, keeping the denominator in ×, dividing without flipping, flipping the wrong fraction |
| 3 🧩 | Mixed Fractions | two operations, e.g. `1/2 + 1/3 × 3/4`, `(1/2 + 1/3) × 3/4` | ignoring BODMAS, ignoring brackets |
| 4 📐 | Shapes & Word Problems | area, perimeter and volume of squares, rectangles, triangles, circles, cubes, cuboids, cylinders | mixing up area and perimeter, forgetting the ½ in a triangle, radius vs diameter, forgetting to square or cube, adding only two sides |

18 misconceptions in total. Questions are generated so that every misconception produces a different
answer, which lets the tutor tell them apart reliably — no AI guessing needed for diagnosis.

## What MistakeMate does
1. **Spots the misconception, not just the wrong answer** — on every level.
2. **Shows the method, step by step:** column sums with carries and borrows (Level 1), coloured
   fraction bars (Level 2), BODMAS steps (Level 3), and for word problems a drawn diagram of the shape,
   the formula and the full working (Level 4).
3. **Remembers it with Geniffy.** Every misconception is saved to that student's own memory space
   (a "💾 Saved to memory" pop-up shows it happening).
4. **Plans the next session around it.** When the student comes back, the tutor reads their memory,
   shows "Last time you struggled with… 🧠 from memory", **opens the level where that mistake lives**,
   marks each level card with "🎯 2 to fix", and picks questions that target that exact mistake.
5. **Retires the mistake once it's mastered.** After 2 correct answers in a row the memory is corrected
   to "MASTERED" with `correct()`, the mistake stops coming back (the earlier note stays in Geniffy's
   history), and the student earns a badge such as 🛡️ *Denominator Defender* or 🔺 *Triangle Pro*.
6. **Levels are remembered too.** 5 correct answers complete a level; the 🏆 is saved to memory and shows
   on the level card in every later session.
7. **My progress page:** stats, badges, a mistake-journey card per misconception and the full memory
   timeline from Geniffy — including the old notes that `correct()` replaced.
8. **Teacher view:** a class report built from a shared batch memory — every student who practised gets
   a row. An **Overview** tab shows all 4 levels side by side, and a tab per level shows one column for
   every misconception in that level (❌ still making it ×n · ✅ mastered · — never made it), plus a
   "needs attention" list, the most common mistakes, an AI summary from Geniffy, a CSV download for
   Excel, and each student's full report one click away.
9. **Bengali and English**, switchable at any time. XP, a 🔥 streak, stars and badges keep practice fun.

**Memory ON vs OFF:** a toggle in the sidebar turns Geniffy off. With memory off, the tutor knows
nothing about past sessions: it can't pick the level, mark mistakes to fix, or target them — the key
moment fails.

## Where and how Geniffy is used
All Geniffy code is in [`app.py`](app.py).

| What | Geniffy call | Where in the code |
|---|---|---|
| Connect with the API key from `.env` | `Geniffy()` | [`get_client()`](app.py#L574-L576) |
| One private memory space per student | `client.space("student_<name>")` | [`space_id_for()`](app.py#L579-L581), [`start_session()`](app.py#L1416) |
| Save each wrong answer **with the misconception behind it** and the date | `memories.add(text, labels=...)` | [`save_memory()`](app.py#L584-L592), called from [`handle_answer()`](app.py#L1515-L1524) |
| Recap of the student's past at the start of every session | `briefing(cue=...)` | [`start_session()`](app.py#L1418) |
| Find which mistakes are still open, to choose the level and plan the session | `search(...)` | [`misconception_memories()`](app.py#L608-L618), [`open_misconceptions()`](app.py#L621-L629) |
| Retire a mastered mistake, keeping the earlier note in history | `memories.correct(id, new_text)` | [`retire_misconception()`](app.py#L632-L650) |
| Save and recall completed levels | `memories.add(...)` + `search(...)` | [`level_progress()`](app.py#L1443-L1459), [`completed_levels()`](app.py#L1388-L1396) |
| "My progress" page: mistake journey + memory timeline, including notes replaced by `correct()` | `search(...)` | [`student_progress()`](app.py#L663-L678), [`render_progress()`](app.py#L1734-L1814) |
| Teacher's class report: one row per student, one column per misconception | shared `client.space("batch_aot_2026")` + `search(...)` | [`batch_records()`](app.py#L681-L739), [`class_report()`](app.py#L742-L778) |
| Teacher's AI summary of the whole batch | `ask(...)` | [teacher view](app.py#L1922-L1998) |

## Demo flow (the save-and-return moment)
1. Start a session as **Priya** → Level 1 opens. Pick **Level 2** and answer `1/2 + 1/3` with `2/5`.
   → "Mistake spotted: Adding/subtracting the denominators" — saved to Geniffy, with fraction bars
   showing the right method.
2. Come back later and start a session as **Priya** again.
   → The tutor **opens Level 2 by itself**, the card says "🎯 1 to fix", and the plan says
   "Last time you struggled with… 🧠 from memory". The questions now target that mistake.
3. Answer 2 questions correctly → 🎈 "Mistake retired — mastered!" (`memories.correct`) and a badge.
4. Try **Level 4**: a word problem with a drawn diagram; a wrong answer shows the formula and working.
5. Turn **memory OFF** and start again → the tutor remembers nothing.
6. Open **My progress** and the **Teacher** class report.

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
Python · Streamlit (custom theme in `.streamlit/config.toml`, custom HTML/CSS) · SVG fraction bars and
shape diagrams · Geniffy Python SDK · python-dotenv

## Data
Only test data is used (made-up student names). Each student's memory lives in its own Geniffy space.

## Team
Built solo by **Arijit Kumar Das** ([@arijit20077](https://github.com/arijit20077)) for Studio1 Buildathon 2026, Kolkata.