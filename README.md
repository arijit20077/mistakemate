<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">MistakeMate 🧠</h1>

<p align="center">A maths tutor that remembers <i>why</i> each student got it wrong, for school students in classes 1–8 and their teachers.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--03-f26a1b?style=flat-square" alt="Problem statement PS-03" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#team">Team</a>
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) | https://youtu.be/wW9L2VTYbaw |
| Live app | https://mistakemate.streamlit.app |
| Slides (PDF) | [docs/slides.pdf](docs/slides.pdf) |
| Problem statement | PS-03 · Adaptive Tutoring from Past Mistakes ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

**The memory moment:** start a session as a student and answer `1/2 + 1/3` with `2/5`. MistakeMate spots *adding the denominators* and saves it to that student's Geniffy memory. Start a new session as the same student: the tutor says "Last time you struggled with… 🧠 from memory", opens Level 2 by itself and asks questions aimed at that mistake. Two right answers in a row retire it with `correct()`. Turn **Memory OFF** in the sidebar and the tutor remembers nothing.

## The problem

Students preparing for board and national exams make the same maths mistakes for months. Practice apps track **scores**, not **misunderstandings**, so a student who writes `1/2 + 1/3 = 2/5`, or forgets the ½ in the area of a triangle, just sees "wrong" again and again. Teachers with batches of 60+ students can't follow every student's gaps.

## What we built

MistakeMate is a maths tutor in 4 levels (Number Basics, Fraction Basics, Mixed Fractions, Shapes & Word Problems) that:

1. **Names the exact mistake.** Questions are generated so that each of 18 common misconceptions gives a different wrong answer, so the diagnosis needs no AI guessing. It then shows the method: column sums, fraction bars, BODMAS steps or a drawn shape with the formula.
2. **Remembers it and plans around it.** Every misconception goes into the student's own Geniffy memory. Next session, the tutor opens the right level, marks "🎯 2 to fix" and targets that mistake until it is mastered, then awards a badge.
3. **Shows progress to students and teachers.** A *My progress* page (score ring, session chart, badges, memory timeline) and a password-locked *Teacher* class report with one column per misconception, a CSV download and an AI summary of the batch. Works in English and Bengali.

## How Geniffy is used

All Geniffy code is in [`app.py`](app.py).

| Step | What happens | Code |
| --- | --- | --- |
| Save | Each wrong answer is saved **with the misconception behind it** to the student's own space (`memories.add`), plus a copy in the shared batch space for the teacher | [`save_memory()`](app.py#L632-L645), called from [`handle_answer()`](app.py#L1704-L1713) |
| Return | The student starts a new session, days later, on the same name | [`start_session()`](app.py#L1557-L1595) |
| Retrieve | `briefing(cue=...)` gives a recap, and `search(...)` finds the mistakes that are still open and the levels already completed | [`start_session()`](app.py#L1579), [`open_misconceptions()`](app.py#L708-L716), [`completed_levels()`](app.py#L1546-L1554) |
| Continue | The tutor opens the level where the mistake lives and targets it. After 2 right answers in a row, `memories.correct(...)` marks it MASTERED and keeps the old note in history | [`retire_misconception()`](app.py#L719-L737) |

More Geniffy calls:

| What | Geniffy call | Code |
| --- | --- | --- |
| One private space per student | `client.space("student_<name>")` | [`space_id_for()`](app.py#L627-L629) |
| Session scores saved and read back | `memories.add(..., external_id=...)` + `search` | [`save_score()`](app.py#L1623-L1639), [`session_scores()`](app.py#L787-L800) |
| My progress: mistake journey and memory timeline | `search` | [`student_progress()`](app.py#L750-L765), [`render_progress()`](app.py#L2061-L2184) |
| Teacher class report from a shared space | `client.space("batch_aot_2026")` + `search` | [`batch_records()`](app.py#L816-L876), [`class_report()`](app.py#L879-L936) |
| Teacher's AI summary of the batch | `ask(...)` | [teacher view](app.py#L2373) |
| "Forget me": the teacher removes a student | `forget_space(...)` + `memories.delete(id)` | [`forget_student()`](app.py#L648-L679) |

- **Spaces:** one private space per student (`student_<name>`), plus one shared batch space for the teacher report
- **Data:** test data only (made-up student names), each student's memory kept separate, and "Forget me" supported through the teacher's **Remove student** button


## Built with Geniffy (MCP)

My coding agent, GitHub Copilot in VS Code (Agent mode), is connected to Geniffy over MCP at `https://api.geniffy.com/mcp`. I connected it on 25 December 2026, after the online round, for my final-day work. It saves project notes to Geniffy and recalls them in a new chat.

![Copilot connected to Geniffy over MCP](docs/mcp-proof.png)

## Impact

- A mistake is no longer just "wrong": it is one of **18 named misconceptions**, and it keeps coming back until the student fixes it.
- The student doesn't have to say what they struggled with: the tutor picks the level and the questions from memory.
- Teachers see which student still makes which mistake across the whole batch, instead of checking every notebook.

## How it works

![Architecture](docs/architecture.png)

A student answers in the Streamlit app. The app diagnoses the misconception with plain Python rules, teaches the method, and saves the mistake to that student's own Geniffy space. When the student returns, `briefing()` and `search()` bring the open mistakes back, so the app picks the level and targets them, until `correct()` marks each one mastered. The teacher view reads the shared class space and uses `ask()` for a summary. The app runs on Streamlit Community Cloud.

## Project structure

```
.
├── README.md              # this file
├── .env.example           # every key the app needs, no values
├── .gitignore             # includes .env
├── docs/
│   ├── slides.pdf         # the Buildathon presentation template, filled in
│   └── architecture.png   # one diagram of how it works
├── app.py                 # the whole app (Streamlit UI, diagnosis, Geniffy memory)
├── requirements.txt       # Python packages
├── test_geniffy.py        # checks your API key: saves one memory and reads it back
└── .streamlit/config.toml # theme
```

MistakeMate is a single-file Streamlit app, so there is no separate `src/` folder. Inside `app.py`, the code that talks to Geniffy is kept together in the **Geniffy helpers** section ([app.py lines 619–936](app.py#L619-L936)), which plays the role of `src/memory/`. The UI and the question logic are in the rest of the file.

## Run it locally

Requires Python 3.9+ and a Geniffy API key (Geniffy app → API keys).

```bash
git clone https://github.com/arijit20077/mistakemate.git
cd mistakemate
pip install -r requirements.txt
cp .env.example .env    # then add your GENIFFY_API_KEY (and TEACHER_PASSWORD) to .env
python -m streamlit run app.py
```

Never commit `.env`. On Streamlit Cloud, put the same keys in **App settings → Secrets**.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Streamlit with custom HTML/CSS, SVG diagrams |
| Backend | Python (question generator, rule-based diagnosis) |
| AI model | Geniffy `briefing()` and `ask()` for recaps and the teacher summary |
| Memory | Geniffy |
| Hosting | Streamlit Community Cloud |

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| Arijit Kumar Das | Solo builder: code, design and AI | [@arijit20077](https://github.com/arijit20077) |

## Submission checklist

- [x] The demo shows save, return, retrieve and continue
- [x] Geniffy is used in the core flow, with links to the files above
- [x] The 3-minute video and the slides (PDF) are linked
- [x] `.env.example` is included and no keys are committed
- [x] The developer feedback form is submitted

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
