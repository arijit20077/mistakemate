"""
MistakeMate - "Practice by Class" page.

Flow:   Board  ->  Class (1 to 10)  ->  Topic  ->  a set of 10 questions (MCQ and/or integer type)

app.py only calls   render(lang)   from here. All questions come from question_bank.py.
"""

import html

import streamlit as st

from question_bank import BOOKS, BOARDS, CLASSES, CURRICULUM, make_question, topic_icon, topic_types, topics_for

SET_SIZE = 10           # questions in one practice set

S = {
    "en": {
        "title": "Practice by Class", "sub": "Pick your board, your class and a chapter from your textbook - then solve MCQ and integer-type questions.",
        "home": "Boards", "step_board": "Step 1 · Choose your board", "step_class": "Step 2 · Choose your class",
        "step_topic": "Step 3 · Choose a chapter", "class": "Class", "topics": "chapters", "choose": "Choose",
        "back": "← Back", "mode": "Question type", "mixed": "🔀 Mixed", "mcq": "🔘 MCQ", "int": "🔢 Integer",
        "mcq_short": "MCQ", "int_short": "Integer", "start": "Start practice ▶", "q_of": "Question {i} of {n}",
        "pick": "Choose one answer:", "type_int": "Type your answer (a whole number):", "check": "Check answer",
        "next": "Next question ➜", "finish": "See my result 🏁", "quit": "✖ Stop this set",
        "right": "Correct! Well done.", "wrong": "Not quite. The correct answer is **{a}**.", "how": "How to solve",
        "not_int": "Please type a whole number, for example 42 or -7.", "pick_first": "Pick an option first.",
        "result": "Your result", "score": "Score", "correct": "Correct", "wrong_n": "Wrong", "acc": "Accuracy",
        "again": "🔁 Practise this topic again", "other": "📚 Choose another topic", "review": "Review your answers",
        "yours": "Your answer", "ans": "Correct answer", "only_mcq": "This topic has MCQ questions only.",
        "great": "Excellent work! 🌟", "good": "Good job - a little more practice and you'll master it! 💪",
        "keep": "Keep going - read the solutions and try again. You can do it! 🚀",
        "board_classes": "Class 1 - 10", "streak": "🔥 Streak", "mastery": "Mastery score",
        "m_master": "🏆 Chapter mastered", "m_strong": "💪 Strong", "m_learning": "📈 Learning", "m_start": "🌱 Getting started",
        "m_tip": "Mistakes help you learn - open “Review your answers” to see each solution.",
        "note": "Chapters follow each board's current maths textbook, in the same order. Questions are generated fresh every time, so you never run out.",
        "book": "Textbook", "ch": "Ch", "no_quiz": "✏️ Construction / drawing chapter - practise it in your notebook",
        "your_name": "Your name (so MistakeMate can remember your mistakes)", "name_ph": "e.g. Riya",
        "mem_past": "🧠 MistakeMate remembers - last time in this chapter you got these wrong:",
        "mem_none": "🧠 No past mistakes in this chapter yet - fresh start!", "mem_saved": "🧠 Saved to your memory",
    },
    "bn": {
        "title": "শ্রেণি অনুযায়ী অনুশীলন", "sub": "তোমার বোর্ড, শ্রেণি আর পাঠ্যবইয়ের অধ্যায় বেছে নাও - তারপর MCQ ও পূর্ণসংখ্যার প্রশ্ন সমাধান করো।",
        "home": "বোর্ড", "step_board": "ধাপ 1 · তোমার বোর্ড বেছে নাও", "step_class": "ধাপ 2 · তোমার শ্রেণি বেছে নাও",
        "step_topic": "ধাপ 3 · একটি অধ্যায় বেছে নাও", "class": "শ্রেণি", "topics": "টি অধ্যায়", "choose": "বেছে নাও",
        "back": "← ফিরে যাও", "mode": "প্রশ্নের ধরন", "mixed": "🔀 মিশ্র", "mcq": "🔘 MCQ", "int": "🔢 পূর্ণসংখ্যা",
        "mcq_short": "MCQ", "int_short": "পূর্ণসংখ্যা", "start": "অনুশীলন শুরু করো ▶", "q_of": "প্রশ্ন {i} / {n}",
        "pick": "একটি উত্তর বেছে নাও:", "type_int": "তোমার উত্তর লেখো (পূর্ণসংখ্যা):", "check": "উত্তর মিলিয়ে দেখো",
        "next": "পরের প্রশ্ন ➜", "finish": "আমার ফল দেখো 🏁", "quit": "✖ এই সেট বন্ধ করো",
        "right": "একদম ঠিক! দারুণ।", "wrong": "হয়নি। সঠিক উত্তর **{a}**।", "how": "কীভাবে সমাধান করবে",
        "not_int": "একটি পূর্ণসংখ্যা লেখো, যেমন 42 বা -7।", "pick_first": "আগে একটি উত্তর বেছে নাও।",
        "result": "তোমার ফল", "score": "স্কোর", "correct": "ঠিক", "wrong_n": "ভুল", "acc": "নির্ভুলতা",
        "again": "🔁 এই অধ্যায় আবার অনুশীলন করো", "other": "📚 অন্য অধ্যায় বেছে নাও", "review": "তোমার উত্তরগুলো দেখো",
        "yours": "তোমার উত্তর", "ans": "সঠিক উত্তর", "only_mcq": "এই অধ্যায়ে শুধু MCQ প্রশ্ন আছে।",
        "great": "অসাধারণ! 🌟", "good": "ভালো হয়েছে - আর একটু অনুশীলন করলেই পুরোপুরি পারবে! 💪",
        "keep": "চালিয়ে যাও - সমাধানগুলো পড়ে আবার চেষ্টা করো। তুমি পারবে! 🚀",
        "board_classes": "প্রথম - দশম শ্রেণি", "streak": "🔥 টানা ঠিক", "mastery": "দক্ষতা স্কোর",
        "m_master": "🏆 অধ্যায় আয়ত্ত", "m_strong": "💪 দক্ষ", "m_learning": "📈 শিখছে", "m_start": "🌱 শুরু করেছে",
        "m_tip": "ভুল থেকেই শেখা হয় - প্রতিটি সমাধান দেখতে “তোমার উত্তরগুলো দেখো” খোলো।",
        "note": "অধ্যায়গুলো প্রতিটি বোর্ডের বর্তমান গণিত বই অনুযায়ী, একই ক্রমে সাজানো। প্রতিবার নতুন প্রশ্ন তৈরি হয়, তাই প্রশ্ন কখনও ফুরোবে না।",
        "book": "পাঠ্যবই", "ch": "অধ্যায়", "no_quiz": "✏️ অঙ্কন / সম্পাদ্যের অধ্যায় - খাতায় অনুশীলন করো",
        "your_name": "তোমার নাম (যাতে MistakeMate তোমার ভুলগুলো মনে রাখে)", "name_ph": "যেমন রিয়া",
        "mem_past": "🧠 MistakeMate মনে রেখেছে - গতবার এই অধ্যায়ে এগুলো ভুল হয়েছিল:",
        "mem_none": "🧠 এই অধ্যায়ে আগের কোনো ভুল নেই - নতুন শুরু!", "mem_saved": "🧠 তোমার মেমরিতে রাখা হল",
    },
}

CSS = """<style>
.hero.blue {background: linear-gradient(135deg, #0369a1 0%, #4f46e5 55%, #7c3aed 100%);}
.hero.blue:after {content: "+ − × ÷"; }
.crumbs {display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin: 0 0 14px 0;}
.crumb {background: white; border: 1px solid #e0e7ff; color: #3730a3; padding: 5px 12px; border-radius: 999px;
        font-size: .85rem; font-weight: 600;}
.crumb.on {background: var(--c, #4f46e5); color: white; border-color: transparent;}
.crumbs .sep {color: #a5b4fc; font-weight: 800;}
.steph {font-weight: 800; color: #1e1b4b; font-size: 1.15rem; margin: 4px 0 10px 0;}
.bcard {background: white; border-radius: 20px; padding: 22px 20px 14px 20px; border-top: 6px solid var(--c);
        box-shadow: 0 6px 18px rgba(30, 27, 75, .08); text-align: center; min-height: 200px;}
.bcard .ic {font-size: 2.6rem;}
.bcard .nm {font-size: 1.25rem; font-weight: 800; color: #1e1b4b; margin-top: 6px;}
.bcard .fl {font-size: .8rem; color: #6b7280; margin-top: 4px; min-height: 34px;}
.bcard .pill {display: inline-block; margin-top: 10px; background: color-mix(in srgb, var(--c) 14%, white);
              color: var(--c); border-radius: 999px; padding: 3px 12px; font-weight: 700; font-size: .78rem;}
.ccard {background: white; border-radius: 18px; padding: 14px 10px 8px 10px; text-align: center;
        border: 1px solid #e0e7ff; box-shadow: 0 4px 12px rgba(30, 27, 75, .06);}
.ccard .n {font-size: 2.1rem; font-weight: 800; color: var(--c); line-height: 1.1;}
.ccard .l {font-size: .8rem; font-weight: 700; color: #1e1b4b; text-transform: uppercase; letter-spacing: 1px;}
.ccard .t {font-size: .75rem; color: #6b7280; margin-top: 2px;}
.tcard {background: white; border-radius: 16px; padding: 14px 16px 10px 16px; border-left: 5px solid var(--c);
        box-shadow: 0 4px 12px rgba(30, 27, 75, .06); min-height: 108px;}
.tcard .ic {font-size: 1.5rem;}
.tcard .nm {font-weight: 700; color: #1e1b4b; margin: 4px 0 6px 0; line-height: 1.3;}
.tchip {display: inline-block; border-radius: 999px; padding: 2px 9px; font-size: .7rem; font-weight: 700; margin-right: 4px;}
.tchip.mcq {background: #ede9fe; color: #6d28d9;}
.tchip.int {background: #dcfce7; color: #15803d;}
.tchip.none {background: #f3f4f6; color: #6b7280; font-weight: 600;}
.tcard .chno {float: right; font-size: .72rem; font-weight: 800; color: var(--c); background: color-mix(in srgb, var(--c) 12%, white);
              border-radius: 999px; padding: 2px 8px; margin-top: 4px;}
.qprog {display: flex; gap: 4px; margin: 4px 0 6px 0;}
.qprog span {flex: 1; height: 8px; border-radius: 999px; background: #e5e7eb;}
.qprog span.ok {background: #10b981;} .qprog span.bad {background: #ef4444;} .qprog span.now {background: var(--c);}
.qtype {display: inline-block; border-radius: 999px; padding: 2px 10px; font-size: .75rem; font-weight: 800; margin-left: 6px;}
.qtype.mcq {background: #ede9fe; color: #6d28d9;} .qtype.int {background: #dcfce7; color: #15803d;}
.cpres {display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 6px 0 14px 0;}
.cpres > div {background: white; border-radius: 16px; padding: 14px; text-align: center; box-shadow: 0 4px 12px rgba(30,27,75,.07);
            border-top: 5px solid var(--c);}
.cpres .l {font-size: .78rem; color: #6b7280; font-weight: 600;} .cpres .v {font-size: 1.8rem; font-weight: 800; color: #1e1b4b;}
.rv {background: white; border-radius: 12px; padding: 10px 14px; margin: 6px 0; border-left: 5px solid var(--c);
     font-size: .92rem; color: #1e1b4b;}
.rv small {color: #6b7280;}
.qcard .q.word {font-size: 1.35rem;}
@media (max-width: 700px) {.cpres {grid-template-columns: repeat(2, 1fr);}}
/* --- polish: cards lift on hover, tiles, big MCQ option cards, mastery meter --- */
.bcard, .ccard, .tcard {transition: transform .18s ease, box-shadow .18s ease;}
.bcard:hover, .ccard:hover, .tcard:hover {transform: translateY(-4px); box-shadow: 0 14px 30px rgba(30, 27, 75, .14);}
.bcard .ic {width: 76px; height: 76px; margin: 0 auto; border-radius: 50%; display: flex; align-items: center; justify-content: center;
            background: color-mix(in srgb, var(--c) 14%, white); font-size: 2.4rem;}
.ccard {background: linear-gradient(160deg, white 0%, color-mix(in srgb, var(--c) 9%, white) 100%); border-top: 4px solid var(--c);}
.stMain [data-testid="stForm"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]), .stMain [data-testid="stForm"] [data-testid="stRadio"], .stMain [data-testid="stForm"] [data-testid="stRadio"] > div {width: 100% !important;}
.stMain [data-testid="stForm"] [role="radiogroup"] {display: grid !important; grid-template-columns: 1fr 1fr; gap: 12px; width: 100% !important;}
.stMain [data-testid="stForm"] [role="radiogroup"] label {background: white; border: 2px solid #e0e7ff; border-radius: 14px;
    padding: 14px 16px !important; margin: 0 !important; width: 100%; transition: all .15s ease; box-shadow: 0 2px 6px rgba(30,27,75,.05);}
.stMain [data-testid="stForm"] [role="radiogroup"] label:hover {border-color: #a5b4fc; transform: translateY(-2px);}
.stMain [data-testid="stForm"] [role="radiogroup"] label:has(input:checked) {border-color: #6366f1; background: #eef2ff;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, .18);}
.stMain [data-testid="stForm"] [role="radiogroup"] label p {font-size: 1.05rem; font-weight: 700; color: #1e1b4b;}
.stMain [data-testid="stForm"] input[type="text"] {font-size: 1.3rem; font-weight: 700; text-align: center;}
@media (max-width: 700px) {.stMain [data-testid="stForm"] [role="radiogroup"] {grid-template-columns: 1fr;}}
.mastery {display: flex; align-items: center; gap: 12px; background: white; border-radius: 14px; padding: 10px 14px;
          box-shadow: 0 4px 12px rgba(30,27,75,.07); font-family: 'Poppins', sans-serif; margin: 4px 0 6px 0;}
.mastery .lbl {font-size: .72rem; font-weight: 800; color: #6b7280; text-transform: uppercase; letter-spacing: .5px; white-space: nowrap;}
.mastery .tk {flex: 1; height: 12px; background: #eef2ff; border-radius: 999px; overflow: hidden;}
.mastery .fl {height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--c), #8b5cf6); transition: width .4s ease;}
.mastery .num {font-weight: 800; font-size: 1.2rem; color: #1e1b4b; min-width: 44px; text-align: right;}
.mastery .st {font-size: .78rem; font-weight: 700; color: #f97316; white-space: nowrap;}
.ringwrap {display: flex; gap: 20px; align-items: center; background: white; border-radius: 20px; padding: 18px 22px;
           box-shadow: 0 6px 18px rgba(30,27,75,.08); margin: 6px 0 14px 0; font-family: 'Poppins', sans-serif;}
.ringwrap .msg b {font-size: 1.2rem; color: #1e1b4b;} .ringwrap .msg p {margin: 4px 0 0 0; color: #4b5563;}
.mbadge {display: inline-block; border-radius: 999px; padding: 4px 12px; font-weight: 800; font-size: .8rem; margin-top: 6px;}
</style>"""


HOOKS = {}            # memory callbacks given by app.py: save(student, kind, text, **labels), recall(student, topic)


def _student():
    return (st.session_state.get("cp_name") or "").strip()


def _remember(kind, text, **labels):
    """Save to Geniffy memory through app.py (never lets a memory error stop the practice)."""
    if HOOKS.get("save") and _student() and HOOKS.get("memory_on"):
        try:
            HOOKS["save"](_student(), kind, text, **labels)
        except Exception:
            pass


def s(key, **kw):
    return S[st.session_state.get("lang", "en")][key].format(**kw)


def _lang():
    return st.session_state.get("lang", "en")


def _board_name(b):
    return BOARDS[b][_lang()]


def _class_name(n):
    return f"{s('class')} {n}"


def _go(**changes):
    """Move around the flow. Clearing a step clears everything after it."""
    order = ["cp_board", "cp_class", "cp_topic", "cp_set"]
    for k, v in changes.items():
        st.session_state[k] = v
        if v is None:
            for later in order[order.index(k) + 1:]:
                st.session_state[later] = None


def _start_set(board, cls, ti, kind):
    _, _, skills = topics_for(board, cls)[ti]
    qs, seen = [], set()
    for _ in range(SET_SIZE):
        for _try in range(8):
            q = make_question(skills, kind)
            if q["en"] not in seen:
                break
        seen.add(q["en"])
        qs.append(q)
    recalled = None
    if HOOKS.get("recall") and _student() and HOOKS.get("memory_on"):
        try:
            recalled = HOOKS["recall"](_student(), topics_for(board, cls)[ti][0])
        except Exception:
            recalled = None
    st.session_state.cp_topic = ti
    st.session_state.cp_set = {"qs": qs, "i": 0, "results": [], "checked": False, "kind": kind, "streak": 0,
                               "recalled": recalled, "saved": False}


def _parse_int(raw):
    t = raw.strip().replace("−", "-").replace(",", "").replace(" ", "").replace("₹", "")
    try:
        return int(t)
    except ValueError:
        try:
            f = float(t)
            return int(f) if f.is_integer() else None
        except ValueError:
            return None


def _crumbs():
    b, c, ti = st.session_state.get("cp_board"), st.session_state.get("cp_class"), st.session_state.get("cp_topic")
    col = BOARDS[b]["colour"] if b else "#4f46e5"
    items = [("🏫 " + s("home"), b is None)]
    if b:
        items.append((f"{BOARDS[b]['icon']} {_board_name(b)}", c is None))
    if c:
        items.append((f"🎒 {_class_name(c)}", ti is None))
    if ti is not None:
        en, bn, _ = topics_for(b, c)[ti]
        items.append((f"{topic_icon(en)} {bn if _lang() == 'bn' else en}", True))
    parts = [f'<span class="crumb{" on" if on else ""}">{html.escape(txt)}</span>' for txt, on in items]
    st.markdown(f'<div class="crumbs" style="--c:{col}">' + '<span class="sep">›</span>'.join(parts) + "</div>",
                unsafe_allow_html=True)


def _pick_board():
    st.markdown(f'<div class="steph">{s("step_board")}</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for col, (k, b) in zip(cols, BOARDS.items()):
        n_topics = sum(len(CURRICULUM[k][c]) for c in CLASSES)          # chapters across Class 1-10
        with col:
            st.markdown(f'<div class="bcard" style="--c:{b["colour"]}"><div class="ic">{b["icon"]}</div>'
                        f'<div class="nm">{b[_lang()]}</div><div class="fl">{b["full_" + _lang()]}</div>'
                        f'<span class="pill">{s("board_classes")} · {n_topics} {s("topics")}</span></div>',
                        unsafe_allow_html=True)
            st.button(f"{s('choose')} {b[_lang()]}", key=f"cp_b_{k}", type="primary", width="stretch",
                      on_click=_go, kwargs={"cp_board": k, "cp_class": None})
    st.caption("ℹ️ " + s("note"))


def _pick_class(board):
    col = BOARDS[board]["colour"]
    c_back, c_h = st.columns([1, 5], vertical_alignment="center")
    c_back.button(s("back"), key="cp_back_b", on_click=_go, kwargs={"cp_board": None}, width="stretch")
    c_h.markdown(f'<div class="steph" style="margin:0">{s("step_class")}</div>', unsafe_allow_html=True)
    for row in (CLASSES[:5], CLASSES[5:]):
        cols = st.columns(5)
        for c, n in zip(cols, row):
            with c:
                st.markdown(f'<div class="ccard" style="--c:{col}"><div class="l">{s("class")}</div>'
                            f'<div class="n">{n}</div><div class="t">{len(CURRICULUM[board][n])} {s("topics")}</div></div>',
                            unsafe_allow_html=True)
                st.button(_class_name(n), key=f"cp_c_{n}", width="stretch", on_click=_go, kwargs={"cp_class": n})


def _pick_topic(board, cls):
    colour = BOARDS[board]["colour"]
    c_back, c_h = st.columns([1, 5], vertical_alignment="center")
    c_back.button(s("back"), key="cp_back_c", on_click=_go, kwargs={"cp_class": None}, width="stretch")
    c_h.markdown(f'<div class="steph" style="margin:0">{s("step_topic")}</div>', unsafe_allow_html=True)

    st.caption(f"📖 {s('book')}: {BOOKS[board][cls]}")
    c_name, c_mode = st.columns([2, 3], vertical_alignment="bottom")
    c_name.text_input(s("your_name"), key="cp_name", placeholder=s("name_ph"))
    modes = {"mixed": s("mixed"), "mcq": s("mcq"), "int": s("int")}
    kind = c_mode.radio(s("mode"), list(modes), format_func=modes.get, horizontal=True, key="cp_mode")

    topics = topics_for(board, cls)
    for start in range(0, len(topics), 3):
        cols = st.columns(3)
        for col, ti in zip(cols, range(start, min(start + 3, len(topics)))):
            en, bn, skills = topics[ti]
            types = topic_types(skills)
            chips = ('<span class="tchip mcq">MCQ</span>' if types else "") + (
                f'<span class="tchip int">{s("int_short")}</span>' if "int" in types else "")
            if not types:
                chips = f'<span class="tchip none">{s("no_quiz")}</span>'
            with col:
                st.markdown(f'<div class="tcard" style="--c:{colour}"><div class="ic">{topic_icon(en)}'
                            f'<span class="chno">{s("ch")} {ti + 1}</span></div>'
                            f'<div class="nm">{html.escape(bn if _lang() == "bn" else en)}</div>{chips}</div>',
                            unsafe_allow_html=True)
                can = bool(types) and (kind != "int" or "int" in types)
                st.button(s("start"), key=f"cp_t_{ti}", width="stretch", disabled=not can,
                          help=None if can else (s("only_mcq") if types else s("no_quiz")), on_click=_start_set, args=(board, cls, ti, kind))


def _check(q, answer):
    sset = st.session_state.cp_set
    if q["type"] == "mcq":
        ok = answer == str(q["ans"])
    else:
        ok = answer == q["ans"]
    sset["results"].append({"ok": ok, "yours": answer})
    sset["checked"] = True
    sset["streak"] = sset["streak"] + 1 if ok else 0
    if not ok:
        b, c, ti = st.session_state.cp_board, st.session_state.cp_class, st.session_state.cp_topic
        topic = topics_for(b, c)[ti][0]
        _remember("mistake", f"Class practice mistake. Board {BOARDS[b]['en']}, Class {c}, chapter '{topic}'. "
                             f"Question: {q['en']} The student answered {answer}; the correct answer is {q['ans']}.",
                  board=b, cls=str(c), topic=topic)


def mastery(results):
    """A 0-100 mastery score (like a skill score): right answers raise it - more on a streak - and a wrong answer
    lowers it a little, so a student sees progress build up while practising."""
    score, streak = 0, 0
    for r in results:
        if r["ok"]:
            streak += 1
            score += 10 + min(streak - 1, 3) * 2
        else:
            streak = 0
            score -= 6
        score = max(0, min(100, score))
    return score


def mastery_badge(m):
    return (s("m_master"), "#10b981") if m >= 90 else (s("m_strong"), "#0ea5e9") if m >= 70 else \
        (s("m_learning"), "#f59e0b") if m >= 40 else (s("m_start"), "#8b5cf6")


def ring_svg(pct, colour):
    r, c = 46, 2 * 3.1416 * 46
    return (f'<svg width="120" height="120" viewBox="0 0 120 120"><circle cx="60" cy="60" r="{r}" fill="none" stroke="#eef2ff" '
            f'stroke-width="12"/><circle cx="60" cy="60" r="{r}" fill="none" stroke="{colour}" stroke-width="12" '
            f'stroke-linecap="round" stroke-dasharray="{c * pct / 100:.1f} {c:.1f}" transform="rotate(-90 60 60)"/>'
            f'<text x="60" y="68" text-anchor="middle" font-size="26" font-weight="800" fill="#1e1b4b" '
            f'font-family="Poppins, sans-serif">{pct}%</text></svg>')


def _next():
    sset = st.session_state.cp_set
    sset["i"] += 1
    sset["checked"] = False


def _quiz(board, cls, ti):
    sset = st.session_state.cp_set
    colour = BOARDS[board]["colour"]
    lang = _lang()
    i, qs = sset["i"], sset["qs"]
    q = qs[i]
    en, bn, _ = topics_for(board, cls)[ti]

    # progress strip: green = right, red = wrong, board colour = current question
    bars = []
    for k in range(len(qs)):
        if k < len(sset["results"]):
            bars.append('<span class="ok"></span>' if sset["results"][k]["ok"] else '<span class="bad"></span>')
        elif k == i:
            bars.append('<span class="now"></span>')
        else:
            bars.append("<span></span>")
    st.markdown(f'<div class="qprog" style="--c:{colour}">{"".join(bars)}</div>', unsafe_allow_html=True)

    m = mastery(sset["results"])
    c1, c3 = st.columns([4, 1], vertical_alignment="center")
    c1.markdown(f'<div class="mastery" style="--c:{colour}"><span class="lbl">{s("q_of", i=i + 1, n=len(qs))}</span>'
                f'<span class="lbl">· {s("mastery")}</span><div class="tk"><div class="fl" style="width:{max(m, 2)}%"></div></div>'
                f'<span class="num">{m}</span><span class="st">🔥 {sset["streak"]}</span></div>', unsafe_allow_html=True)
    c3.button(s("quit"), key="cp_quit", on_click=_go, kwargs={"cp_topic": None}, width="stretch")

    if i == 0 and not sset["checked"] and sset.get("recalled") is not None:
        if sset["recalled"]:
            st.info(s("mem_past") + "\n\n" + "\n".join(f"- {html.escape(r)}" for r in sset["recalled"][:3]))
        else:
            st.caption(s("mem_none"))
    tlabel = s("mcq_short") if q["type"] == "mcq" else s("int_short")
    meta = (f'{BOARDS[board]["icon"]} {_board_name(board)} · {_class_name(cls)} · {html.escape(bn if lang == "bn" else en)}'
            f'<span class="qtype {q["type"]}">{tlabel}</span>')
    st.markdown(f'<div class="qcard" style="--c:{colour}"><div class="meta">{meta}</div>'
                f'<div class="q word">{html.escape(q[lang])}</div></div>', unsafe_allow_html=True)

    if not sset["checked"]:
        with st.form(f"cp_form_{i}", clear_on_submit=False):
            if q["type"] == "mcq":
                answer = st.radio(s("pick"), q["options"], index=None, key=f"cp_ans_{i}")
            else:
                answer = st.text_input(s("type_int"), key=f"cp_ans_{i}", placeholder="e.g. 42")
            sent = st.form_submit_button(s("check"), type="primary", width="stretch")
        if sent:
            if q["type"] == "mcq":
                if answer is None:
                    st.warning(s("pick_first"))
                    return
                _check(q, answer)
            else:
                val = _parse_int(answer or "")
                if val is None:
                    st.warning(s("not_int"))
                    return
                _check(q, val)
            st.rerun()
        return

    res = sset["results"][i]
    if res["ok"]:
        st.success(s("right"), icon="✅")
        if sset["streak"] in (3, 5, 10):
            st.balloons()
    else:
        st.error(s("wrong", a=q["ans"]), icon="💡")
    with st.expander("📐 " + s("how"), expanded=not res["ok"]):
        st.markdown(q["how_" + lang])
    last = i + 1 >= len(qs)
    st.button(s("finish") if last else s("next"), key=f"cp_next_{i}", type="primary", width="stretch", on_click=_next)


def _result(board, cls, ti):
    sset = st.session_state.cp_set
    colour = BOARDS[board]["colour"]
    lang = _lang()
    n = len(sset["qs"])
    right = sum(r["ok"] for r in sset["results"])
    pct = round(100 * right / n)
    if not sset.get("saved"):
        sset["saved"] = True
        topic = topics_for(board, cls)[ti][0]
        _remember("score", f"[score] right={right} wrong={n - right} | Class practice set on {BOARDS[board]['en']} "
                           f"Class {cls}, chapter '{topic}': {right} of {n} correct ({pct}%).",
                  board=board, cls=str(cls), topic=topic, right=str(right), wrong=str(n - right))
    st.markdown(f"### 🏁 {s('result')}")
    m = mastery(sset["results"])
    badge, bcol = mastery_badge(m)
    ring_col = "#10b981" if pct >= 80 else "#f59e0b" if pct >= 50 else "#ef4444"
    msg = s("great") if pct >= 80 else s("good") if pct >= 50 else s("keep")
    en, bn, _ = topics_for(board, cls)[ti]
    st.markdown(f'<div class="ringwrap">{ring_svg(pct, ring_col)}<div class="msg"><b>{html.escape(bn if lang == "bn" else en)}</b>'
                f'<p>{msg}</p><span class="mbadge" style="background:{bcol}1f;color:{bcol}">{badge} · {s("mastery")} {m}/100</span>'
                f'<p style="font-size:.82rem">💡 {s("m_tip")}</p></div></div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="cpres">'
        f'<div style="--c:{colour}"><div class="l">{s("score")}</div><div class="v">{right}/{n}</div></div>'
        f'<div style="--c:#10b981"><div class="l">{s("correct")}</div><div class="v">{right}</div></div>'
        f'<div style="--c:#ef4444"><div class="l">{s("wrong_n")}</div><div class="v">{n - right}</div></div>'
        f'<div style="--c:#f59e0b"><div class="l">{s("acc")}</div><div class="v">{pct}%</div></div></div>',
        unsafe_allow_html=True)
    if pct >= 80:
        st.balloons()

    c1, c2 = st.columns(2)
    c1.button(s("again"), type="primary", width="stretch", key="cp_again",
              on_click=_start_set, args=(board, cls, ti, sset["kind"]))
    c2.button(s("other"), width="stretch", key="cp_other", on_click=_go, kwargs={"cp_topic": None})

    with st.expander("📝 " + s("review")):
        for k, (q, r) in enumerate(zip(sset["qs"], sset["results"]), 1):
            mark, c = ("✅", "#10b981") if r["ok"] else ("❌", "#ef4444")
            st.markdown(f'<div class="rv" style="--c:{c}">{mark} <b>{k}.</b> {html.escape(q[lang])}<br>'
                        f'<small>{s("yours")}: <b>{html.escape(str(r["yours"]))}</b> · {s("ans")}: '
                        f'<b>{html.escape(str(q["ans"]))}</b></small></div>', unsafe_allow_html=True)


def render(lang="en", memory_on=False, save=None, recall=None):
    """Draw the whole Practice-by-Class page.
    save(student, kind, text, **labels) and recall(student, topic) connect it to Geniffy memory (from app.py)."""
    st.session_state.lang = lang
    HOOKS.update(memory_on=memory_on, save=save, recall=recall)
    if not st.session_state.get("cp_name") and st.session_state.get("student"):
        st.session_state.cp_name = st.session_state.student
    for k in ("cp_board", "cp_class", "cp_topic", "cp_set"):
        st.session_state.setdefault(k, None)
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="hero blue"><h1>📚 {s("title")}</h1><p>{s("sub")}</p></div>', unsafe_allow_html=True)
    _crumbs()

    b, c, ti, sset = (st.session_state.cp_board, st.session_state.cp_class,
                      st.session_state.cp_topic, st.session_state.cp_set)
    if b is None:
        _pick_board()
    elif c is None:
        _pick_class(b)
    elif ti is None or sset is None:
        _pick_topic(b, c)
    elif sset["i"] >= len(sset["qs"]):
        _result(b, c, ti)
    else:
        _quiz(b, c, ti)
