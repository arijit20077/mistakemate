"""
MistakeMate - an adaptive fractions tutor that remembers each student's mistakes.
Studio1 Buildathon 2026 - PS-03: Adaptive Tutoring from Past Mistakes.

How Geniffy is used (the "memory moment"):
  1. Each student gets their own memory space:      client.space("student_<name>")
  2. Every wrong answer is saved with the misconception behind it:   memories.add(...)
  3. At the start of a session the tutor reads a recap:              briefing(...)
     and finds the student's open mistakes:                          search(...)
     -> it plans the session around those mistakes (it even picks the topic).
  4. After 2 correct answers in a row, the mistake is retired:        memories.correct(...)
     (the earlier note stays in Geniffy's history)
  5. A shared "batch" space collects mistakes from all students for the teacher view.

Run with:   streamlit run app.py
"""

import random
import re
from datetime import date
from fractions import Fraction
from math import lcm

import streamlit as st
from dotenv import load_dotenv
from geniffy import Geniffy

load_dotenv()

BATCH_SPACE = "batch_aot_2026"   # shared space for the teacher view
MASTERY_STREAK = 2               # correct answers in a row needed to retire a mistake

# ---------------------------------------------------------------------------
# Topics
# ---------------------------------------------------------------------------
TOPICS = {
    "add": {"symbol": "+", "en": "Adding fractions", "bn": "ভগ্নাংশের যোগ"},
    "sub": {"symbol": "-", "en": "Subtracting fractions", "bn": "ভগ্নাংশের বিয়োগ"},
    "mul": {"symbol": "×", "en": "Multiplying fractions", "bn": "ভগ্নাংশের গুণ"},
}

# ---------------------------------------------------------------------------
# The misconceptions the tutor knows how to spot.
#   sentence  -> saved to Geniffy (always English, so it can be recognised again)
#   keywords  -> used to recognise the misconception in Geniffy's memories
#   topics    -> which topics the tutor uses to practise this mistake
# ---------------------------------------------------------------------------
MISCONCEPTIONS = {
    "add_denominators": {
        "topics": ["add", "sub"],
        "en": "Adding/subtracting the denominators",
        "bn": "হরগুলো যোগ/বিয়োগ করে ফেলা",
        "sentence": "Misconception: the student added or subtracted the denominators "
                    "(combined the bottom numbers) instead of finding a common denominator.",
        "keywords": ["added the denominators", "adding the denominators", "add the denominators",
                     "adds the denominators", "subtracted the denominators",
                     "combined the denominators", "combined the bottom numbers"],
        "explain_en": "You combined the bottom numbers. Denominators tell you the SIZE of the pieces - "
                      "you can't add or subtract sizes. First make the pieces the same size "
                      "(common denominator), then work only with the top numbers.",
        "explain_bn": "তুমি নিচের সংখ্যাগুলো (হর) যোগ বা বিয়োগ করেছ। হর বলে টুকরোগুলো কত বড় - "
                      "আকার যোগ-বিয়োগ করা যায় না। আগে দুটো ভগ্নাংশের হর সমান করো (সাধারণ হর), "
                      "তারপর শুধু উপরের সংখ্যাগুলো (লব) যোগ বা বিয়োগ করো।",
    },
    "keep_one_denominator": {
        "topics": ["add", "sub"],
        "en": "Keeping one denominator without converting",
        "bn": "রূপান্তর না করে একটা হর রেখে দেওয়া",
        "sentence": "Misconception: the student added or subtracted the numerators but kept one of "
                    "the original denominators without converting the fractions first.",
        "keywords": ["kept one of the original denominators", "kept one denominator",
                     "without converting", "keeping one denominator"],
        "explain_en": "You combined the tops but kept one of the bottoms as it was. Both fractions must "
                      "be converted to the SAME denominator before you add or subtract the numerators.",
        "explain_bn": "তুমি লবগুলো মিলিয়েছ কিন্তু একটা হর যেমন ছিল তেমনই রেখেছ। লব যোগ বা বিয়োগ "
                      "করার আগে দুটো ভগ্নাংশকেই একই হরে রূপান্তর করতে হবে।",
    },
    "no_numerator_scaling": {
        "topics": ["add", "sub"],
        "en": "Common denominator, but numerators not scaled",
        "bn": "সাধারণ হর ঠিক, কিন্তু লব গুণ করা হয়নি",
        "sentence": "Misconception: the student found a common denominator but did not scale the "
                    "numerators, combining the original numerators over the new denominator.",
        "keywords": ["did not scale the numerators", "not scale the numerators",
                     "didn't scale the numerators", "numerators were not scaled",
                     "without scaling the numerators"],
        "explain_en": "Good - you found a common denominator! But when the bottom is multiplied, the top "
                      "must be multiplied by the same number. Example: 1/2 = 3/6, not 1/6.",
        "explain_bn": "সাধারণ হর বের করেছ - দারুণ! কিন্তু হরকে যে সংখ্যা দিয়ে গুণ করবে, লবকেও সেই "
                      "সংখ্যা দিয়ে গুণ করতে হবে। যেমন 1/2 = 3/6, 1/6 নয়।",
    },
    "mult_cross": {
        "topics": ["mul"],
        "en": "Cross-multiplying (mixing up × with ÷)",
        "bn": "আড়াআড়ি গুণ করা (গুণ আর ভাগ গুলিয়ে ফেলা)",
        "sentence": "Misconception: when multiplying fractions the student cross-multiplied "
                    "(numerator of one times denominator of the other), confusing multiplication "
                    "with division.",
        "keywords": ["cross-multiplied", "cross multiplied", "cross-multiplying",
                     "confusing multiplication with division"],
        "explain_en": "You multiplied across (top of one with bottom of the other). That's a step for "
                      "DIVIDING fractions. To multiply, just do top × top and bottom × bottom.",
        "explain_bn": "তুমি আড়াআড়ি গুণ করেছ (একটার লব আরেকটার হর দিয়ে)। এটা ভগ্নাংশের ভাগের নিয়ম। "
                      "গুণ করতে শুধু লব × লব আর হর × হর করো।",
    },
    "mult_keep_denominator": {
        "topics": ["mul"],
        "en": "Keeping the denominator when multiplying",
        "bn": "গুণের সময় হর অপরিবর্তিত রাখা",
        "sentence": "Misconception: when multiplying fractions the student multiplied the numerators "
                    "but kept a denominator unchanged, as if it were addition.",
        "keywords": ["kept a denominator unchanged", "kept the denominator unchanged",
                     "multiplied the numerators but kept", "as if it were addition"],
        "explain_en": "You multiplied the tops but kept a bottom unchanged, like in addition. "
                      "Multiplication doesn't need a common denominator - multiply the bottoms too.",
        "explain_bn": "তুমি লবগুলো গুণ করেছ কিন্তু যোগের মতো হর একই রেখেছ। গুণে সাধারণ হর লাগে না - "
                      "হরগুলোও গুণ করো।",
    },
}

# ---------------------------------------------------------------------------
# Screen text in English and Bengali
# ---------------------------------------------------------------------------
T = {
    "en": {
        "caption": "A fractions tutor that remembers your mistakes - and helps you stop making them.",
        "student": "Student", "teacher": "Teacher", "view": "View",
        "memory_toggle": "Geniffy memory ON",
        "memory_help": "Turn off to show what the tutor is like without memory.",
        "topics": "Topics",
        "name": "Your name", "name_ph": "e.g. Riya", "start": "Start session",
        "enter_name": "Type your name and press **Start session**.",
        "memory_off": "Memory is OFF - the tutor doesn't know anything about your past sessions.",
        "reading": "Reading what the tutor remembers about you...",
        "updating": "Updating your memory...",
        "plan_for": "Today's plan for {name}",
        "struggled": "Last time you struggled with:",
        "practise": "We'll practise exactly this until you get it right twice in a row.",
        "all_mastered": "All your target mistakes are mastered this session! Keep practising.",
        "no_past": "No past mistakes on record - let's see how you do.",
        "remembers": "What the tutor remembers (Geniffy briefing)",
        "targeting": "🎯 Targeting: {name}",
        "your_answer": "Your answer (e.g. 5/6)", "check": "Check", "next": "Next question ➜",
        "correct": "Correct! {q} = {ans}",
        "streak": "Streak on your target mistake: {n}/{m}",
        "retired": "Mistake retired: **{name}** - mastered!",
        "not_quite": "Not quite. {q} = {ans}, you wrote {yours}.",
        "spotted": "**Mistake spotted: {name}.**",
        "check_working": "Check your working step by step.",
        "type_fraction": "Please type a fraction like 5/6 or a whole number.",
        "score": "This session: {r} right, {w} wrong",
        "teacher_title": "Teacher view - common mistakes in the batch",
        "teacher_caption": "Read from the shared Geniffy space `{space}`.",
        "load_batch": "Load batch summary", "asking": "Asking Geniffy about the batch...",
        "summary": "Summary", "no_answer": "No answer yet:", "count_open": "Mistake count (open)",
        "progress": "My progress", "progress_title": "{name}'s progress",
        "progress_hint": "Whose progress do you want to see?", "load_progress": "Show progress",
        "open_label": "Still practising", "mastered_label": "Mastered",
        "first_seen": "First seen", "times": "Times made", "mastered_on": "Mastered on",
        "timeline": "Memory timeline (straight from Geniffy)",
        "no_progress": "No mistakes on record yet - start a session and practise!",
        "col_date": "Date", "col_mistake": "Mistake", "col_status": "Status",
        "col_memory": "What Geniffy remembers", "history": "History (replaced)",
        "m_right": "Right", "m_wrong": "Wrong", "m_open": "Open mistakes", "m_mastered": "Mastered",
        "loading_progress": "Reading the memory timeline...",
    },
    "bn": {
        "caption": "একটি ভগ্নাংশ টিউটর যে তোমার ভুলগুলো মনে রাখে - আর সেগুলো আর না করতে সাহায্য করে।",
        "student": "ছাত্র/ছাত্রী", "teacher": "শিক্ষক", "view": "দৃশ্য",
        "memory_toggle": "Geniffy মেমরি চালু",
        "memory_help": "মেমরি ছাড়া টিউটর কেমন, দেখাতে বন্ধ করো।",
        "topics": "বিষয়",
        "name": "তোমার নাম", "name_ph": "যেমন রিয়া", "start": "সেশন শুরু করো",
        "enter_name": "তোমার নাম লিখে **সেশন শুরু করো** চাপো।",
        "memory_off": "মেমরি বন্ধ - টিউটর তোমার আগের সেশনগুলোর কিছুই জানে না।",
        "reading": "টিউটর তোমার সম্পর্কে যা মনে রেখেছে, তা পড়ছে...",
        "updating": "তোমার মেমরি আপডেট হচ্ছে...",
        "plan_for": "{name}-এর আজকের পরিকল্পনা",
        "struggled": "আগের বার তোমার এগুলোতে অসুবিধা হয়েছিল:",
        "practise": "পরপর দু'বার ঠিক না হওয়া পর্যন্ত আমরা ঠিক এটাই অনুশীলন করব।",
        "all_mastered": "এই সেশনে তোমার সব লক্ষ্য-ভুল আয়ত্ত হয়েছে! অনুশীলন চালিয়ে যাও।",
        "no_past": "আগের কোনো ভুলের রেকর্ড নেই - চলো দেখি তুমি কেমন করো।",
        "remembers": "টিউটর যা মনে রেখেছে (Geniffy ব্রিফিং)",
        "targeting": "🎯 লক্ষ্য: {name}",
        "your_answer": "তোমার উত্তর (যেমন 5/6)", "check": "যাচাই করো", "next": "পরের প্রশ্ন ➜",
        "correct": "ঠিক! {q} = {ans}",
        "streak": "তোমার লক্ষ্য-ভুলে পরপর ঠিক: {n}/{m}",
        "retired": "ভুলটি বিদায়: **{name}** - আয়ত্ত হয়েছে!",
        "not_quite": "হয়নি। {q} = {ans}, তুমি লিখেছ {yours}।",
        "spotted": "**ভুল ধরা পড়েছে: {name}।**",
        "check_working": "ধাপে ধাপে তোমার কাজটা মিলিয়ে দেখো।",
        "type_fraction": "5/6-এর মতো একটি ভগ্নাংশ বা একটি পূর্ণসংখ্যা লেখো।",
        "score": "এই সেশনে: {r}টি ঠিক, {w}টি ভুল",
        "teacher_title": "শিক্ষকের দৃশ্য - ব্যাচের সাধারণ ভুল",
        "teacher_caption": "শেয়ার করা Geniffy স্পেস `{space}` থেকে পড়া।",
        "load_batch": "ব্যাচের সারাংশ দেখাও", "asking": "ব্যাচ সম্পর্কে Geniffy-কে জিজ্ঞেস করা হচ্ছে...",
        "summary": "সারাংশ", "no_answer": "এখনও উত্তর নেই:", "count_open": "ভুলের সংখ্যা (এখনও চলছে)",
        "progress": "আমার অগ্রগতি", "progress_title": "{name}-এর অগ্রগতি",
        "progress_hint": "কার অগ্রগতি দেখতে চাও?", "load_progress": "অগ্রগতি দেখাও",
        "open_label": "অনুশীলন চলছে", "mastered_label": "আয়ত্ত হয়েছে",
        "first_seen": "প্রথম দেখা", "times": "কতবার হয়েছে", "mastered_on": "আয়ত্ত হয়েছে",
        "timeline": "মেমরির টাইমলাইন (সরাসরি Geniffy থেকে)",
        "no_progress": "এখনও কোনো ভুলের রেকর্ড নেই - সেশন শুরু করে অনুশীলন করো!",
        "col_date": "তারিখ", "col_mistake": "ভুল", "col_status": "অবস্থা",
        "col_memory": "Geniffy যা মনে রেখেছে", "history": "পুরোনো (বদলানো হয়েছে)",
        "m_right": "ঠিক", "m_wrong": "ভুল", "m_open": "চলতি ভুল", "m_mastered": "আয়ত্ত",
        "loading_progress": "মেমরির টাইমলাইন পড়া হচ্ছে...",
    },
}


def lang():
    return st.session_state.get("lang", "en")


def t(key, **kw):
    return T[lang()][key].format(**kw)


def mname(code):
    return MISCONCEPTIONS[code][lang()]

# ---------------------------------------------------------------------------
# Geniffy helpers
# ---------------------------------------------------------------------------

@st.cache_resource
def get_client():
    return Geniffy()


def space_id_for(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return f"student_{slug or 'anon'}"


def save_memory(mem, text, code=None):
    """Save one memory. Tries with a label first; falls back to plain text."""
    if code:
        try:
            return mem.memories.add(text, labels={"misconception": code})
        except Exception:
            pass
    return mem.memories.add(text)


def code_of(memory):
    """Work out which misconception a Geniffy memory is about (label first, then keywords)."""
    source = getattr(memory, "source", None)
    labels = getattr(source, "labels", None) or {}
    if isinstance(labels, dict) and labels.get("misconception") in MISCONCEPTIONS:
        return labels["misconception"]
    text = (getattr(memory, "text", "") or "").lower()
    for code, info in MISCONCEPTIONS.items():
        if any(k in text for k in info["keywords"]):
            return code
    return None


def misconception_memories(mem):
    """Return (code, memory) pairs for every current memory about a misconception."""
    results = mem.search("fractions misconception denominators numerators multiplying mistake", limit=30)
    pairs = []
    for m in results:
        if getattr(m, "status", "current") != "current":
            continue
        code = code_of(m)
        if code:
            pairs.append((code, m))
    return pairs


def open_misconceptions(mem):
    """Mistakes the student still makes = misconception memories not marked MASTERED."""
    open_codes = []
    for code, m in misconception_memories(mem):
        if "mastered" in (m.text or "").lower():
            continue
        if code not in open_codes:
            open_codes.append(code)
    return open_codes


def retire_misconception(mem, code, student):
    """Mark a misconception as mastered with memories.correct() - history is kept by Geniffy."""
    today = date.today().isoformat()
    name_en = MISCONCEPTIONS[code]["en"]
    new_text = (f"MASTERED on {today}: the student now handles this correctly "
                f"({MASTERY_STREAK} correct answers in a row). "
                f"Earlier misconception, now retired: {name_en}.")
    corrected = 0
    for c, m in misconception_memories(mem):
        if c == code and "mastered" not in (m.text or "").lower():
            mem.memories.correct(m.id, new_text)
            corrected += 1
    if corrected == 0:
        # The original note may still be learning - record the mastery as a new memory.
        save_memory(mem, new_text, code)
    batch = get_client().space(BATCH_SPACE)
    save_memory(batch, f"On {today}, student {student} MASTERED the fractions misconception: "
                       f"{name_en}.", code)
    return corrected

def student_progress(mem):
    """Every memory about a misconception - current AND replaced - for the progress page."""
    rows = []
    for m in mem.search("fractions misconception denominators numerators multiplying mistake mastered",
                        limit=50):
        code = code_of(m)
        if not code:
            continue
        text = getattr(m, "text", "") or ""
        when = str(getattr(m, "said_at", None) or getattr(m, "learned_at", None) or "")[:10]
        rows.append({"code": code, "date": when, "text": text,
                     "status": getattr(m, "status", "current"),
                     "mastered": "mastered" in text.lower()})
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows

# ---------------------------------------------------------------------------
# Question generator + misconception detector (plain Python, no AI needed)
# ---------------------------------------------------------------------------

def correct_answer(topic, a, b, c, d):
    x, y = Fraction(a, b), Fraction(c, d)
    return {"add": x + y, "sub": x - y, "mul": x * y}[topic]


def wrong_answers(topic, a, b, c, d):
    """The answer each misconception would produce for this question."""
    L = lcm(b, d)
    if topic == "add":
        return {
            "add_denominators": [Fraction(a + c, b + d)],
            "keep_one_denominator": [Fraction(a + c, b), Fraction(a + c, d)],
            "no_numerator_scaling": [Fraction(a + c, b * d), Fraction(a + c, L)],
        }
    if topic == "sub":
        return {
            "add_denominators": [Fraction(a - c, b - d)],
            "keep_one_denominator": [Fraction(a - c, b), Fraction(a - c, d)],
            "no_numerator_scaling": [Fraction(a - c, b * d), Fraction(a - c, L)],
        }
    return {  # mul
        "mult_cross": [Fraction(a * d, b * c)],
        "mult_keep_denominator": [Fraction(a * c, b), Fraction(a * c, d), Fraction(a * c, L)],
    }


def make_question(topic, target=None):
    """Random a/b (op) c/d where every misconception gives a distinct, recognisable answer."""
    while True:
        b, d = random.sample(range(2, 10), 2)
        a, c = random.randint(1, b - 1), random.randint(1, d - 1)
        if topic == "sub" and Fraction(a, b) <= Fraction(c, d):
            continue
        correct = correct_answer(topic, a, b, c, d)
        wrongs = wrong_answers(topic, a, b, c, d)
        values = [v for vs in wrongs.values() for v in vs]
        if correct in values:
            continue
        clash = False
        for code, vs in wrongs.items():
            others = [v for oc, ovs in wrongs.items() if oc != code for v in ovs]
            if any(v in others for v in vs):
                clash = True
        if not clash:
            return {"topic": topic, "a": a, "b": b, "c": c, "d": d,
                    "correct": correct, "target": target}


def next_question():
    """Plan the next question: practise the oldest open mistake first, else a random topic."""
    chosen = st.session_state.get("topics") or list(TOPICS)
    open_codes = st.session_state.get("open", [])
    if open_codes:
        target = open_codes[0]
        options = [tp for tp in MISCONCEPTIONS[target]["topics"] if tp in chosen] \
            or MISCONCEPTIONS[target]["topics"]
        return make_question(random.choice(options), target)
    return make_question(random.choice(chosen))


def question_text(q):
    return f"{q['a']}/{q['b']} {TOPICS[q['topic']]['symbol']} {q['c']}/{q['d']}"


def parse_answer(text):
    try:
        return Fraction(text.replace(" ", "").replace("−", "-"))
    except (ValueError, ZeroDivisionError):
        return None


def diagnose(q, answer):
    for code, values in wrong_answers(q["topic"], q["a"], q["b"], q["c"], q["d"]).items():
        if answer in values:
            return code
    return None

# ---------------------------------------------------------------------------
# Session logic
# ---------------------------------------------------------------------------

def start_session(student, memory_on):
    st.session_state.student = student
    st.session_state.memory_on = memory_on
    st.session_state.feedback = None
    st.session_state.streak = {}
    st.session_state.score = {"right": 0, "wrong": 0}
    st.session_state.mastered_now = []
    st.session_state.briefing = ""
    st.session_state.open = []
    if memory_on:
        mem = get_client().space(space_id_for(student))
        with st.spinner(t("reading")):
            st.session_state.briefing = mem.briefing(cue="fractions practice: past mistakes and misconceptions")
            st.session_state.open = open_misconceptions(mem)
    st.session_state.question = next_question()


def handle_answer(raw):
    q = st.session_state.question
    student = st.session_state.student
    answer = parse_answer(raw)
    if answer is None:
        st.session_state.feedback = ("warn", t("type_fraction"))
        return

    qtext = question_text(q)
    target = q.get("target")
    mem = get_client().space(space_id_for(student)) if st.session_state.memory_on else None
    today = date.today().isoformat()
    topic_en = TOPICS[q["topic"]]["en"].lower()

    if answer == q["correct"]:
        st.session_state.score["right"] += 1
        msg = t("correct", q=qtext, ans=q["correct"])
        if target and target in st.session_state.open:
            st.session_state.streak[target] = st.session_state.streak.get(target, 0) + 1
            n = st.session_state.streak[target]
            if n >= MASTERY_STREAK:
                if mem:
                    with st.spinner(t("updating")):
                        retire_misconception(mem, target, student)
                st.session_state.open.remove(target)
                st.session_state.mastered_now.append(target)
                st.session_state.feedback = ("mastered", msg + "  \n" + t("retired", name=mname(target)))
                return
            msg += "  \n" + t("streak", n=n, m=MASTERY_STREAK)
        st.session_state.feedback = ("ok", msg)
        return

    # Wrong answer
    st.session_state.score["wrong"] += 1
    if target:
        st.session_state.streak[target] = 0
    code = diagnose(q, answer)
    head = t("not_quite", q=qtext, ans=q["correct"], yours=answer)
    if code:
        info = MISCONCEPTIONS[code]
        if mem:
            note = (f"Fractions attempt on {today} ({topic_en}): question {qtext}, the student answered "
                    f"{answer} (correct answer {q['correct']}). {info['sentence']}")
            save_memory(mem, note, code)
            batch = get_client().space(BATCH_SPACE)
            save_memory(batch, f"On {today}, student {student} answered {qtext} = {answer} "
                               f"({topic_en}). {info['sentence']}", code)
        st.session_state.streak[code] = 0
        if code not in st.session_state.open:
            st.session_state.open.append(code)
        st.session_state.feedback = (
            "wrong", head + "  \n" + t("spotted", name=mname(code)) + " " + info["explain_" + lang()])
    else:
        if mem:
            save_memory(mem, f"Fractions attempt on {today} ({topic_en}): question {qtext}, the student "
                             f"answered {answer} (correct answer {q['correct']}). Unclassified slip.")
        st.session_state.feedback = ("wrong", head + " " + t("check_working"))

# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

st.set_page_config(page_title="MistakeMate", page_icon="🧠", layout="centered")

st.markdown("""
<style>
.hero {background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 60%, #db2777 100%);
       color: white; padding: 22px 26px; border-radius: 18px; margin-bottom: 18px;}
.hero h1 {color: white; margin: 0; font-size: 2.1rem;}
.hero p {margin: 6px 0 0 0; opacity: .92;}
.qcard {background: #eef2ff; border: 2px solid #c7d2fe; color: #1e1b4b; padding: 26px;
        border-radius: 18px; text-align: center; margin: 6px 0 14px 0;}
.qcard .meta {font-size: .9rem; color: #4338ca; font-weight: 600; margin-bottom: 8px;}
.qcard .q {font-size: 2.4rem; font-weight: 800; letter-spacing: 1px;}
.badge {display: inline-block; padding: 3px 12px; border-radius: 999px;
        font-size: .8rem; font-weight: 700; margin-left: 6px;}
.b-open {background: #fee2e2; color: #991b1b;}
.b-done {background: #dcfce7; color: #166534;}
</style>
""", unsafe_allow_html=True)


def hero(subtitle):
    st.markdown(f'<div class="hero"><h1>MistakeMate 🧠</h1><p>{subtitle}</p></div>',
                unsafe_allow_html=True)


with st.sidebar:
    st.header("MistakeMate 🧠")
    choice = st.radio("Language / ভাষা", ["English", "বাংলা"], horizontal=True)
    st.session_state.lang = "bn" if choice == "বাংলা" else "en"
    views = [t("student"), t("progress"), t("teacher")]
    view = st.radio(t("view"), views)
    memory_on = st.toggle(t("memory_toggle"), value=True, help=t("memory_help"))
    st.session_state.topics = st.multiselect(
        t("topics"), list(TOPICS), default=list(TOPICS),
        format_func=lambda tp: TOPICS[tp][lang()])

# ----- Teacher view -----
if view == t("teacher"):
    hero(t("teacher_title"))
    st.caption(t("teacher_caption", space=BATCH_SPACE))
    if st.button(t("load_batch"), type="primary"):
        batch = get_client().space(BATCH_SPACE)
        with st.spinner(t("asking")):
            question = ("Which fractions misconceptions are most common across students, "
                        "which students made each one, and which have been mastered?")
            if lang() == "bn":
                question += " Answer in Bengali."
            res = batch.ask(question)
            answer = getattr(res, "answer", None)
            st.subheader(t("summary"))
            st.write(answer if answer else f"{t('no_answer')} {getattr(res, 'reason', res)}")

            counts = {code: 0 for code in MISCONCEPTIONS}
            for m in batch.search("student misconception fractions denominators multiplying", limit=50):
                code = code_of(m)
                if code and "mastered" not in (m.text or "").lower():
                    counts[code] += 1
            st.subheader(t("count_open"))
            st.bar_chart({mname(c): n for c, n in counts.items()})
    st.stop()

# ----- Progress view -----
if view == t("progress"):
    hero(t("timeline"))
    who = st.text_input(t("progress_hint"), value=st.session_state.get("student", ""),
                        placeholder=t("name_ph"))
    if st.button(t("load_progress"), type="primary", disabled=not who.strip()):
        mem = get_client().space(space_id_for(who.strip()))
        with st.spinner(t("loading_progress")):
            rows = student_progress(mem)
        st.subheader(t("progress_title", name=who.strip()))
        if not rows:
            st.info(t("no_progress"))
            st.stop()

        # One card per misconception
        current = [r for r in rows if r["status"] == "current"]
        summary = {}
        for r in rows:
            s = summary.setdefault(r["code"], {"open": False, "mastered": False, "times": 0,
                                               "first": "", "done_on": ""})
            if r["mastered"]:
                s["done_on"] = max(s["done_on"], r["date"])
            else:
                s["times"] += 1
                s["first"] = min(s["first"] or r["date"], r["date"])
        for r in current:
            if r["mastered"]:
                summary[r["code"]]["mastered"] = True
            else:
                summary[r["code"]]["open"] = True

        n_open = sum(1 for s in summary.values() if s["open"])
        n_done = sum(1 for s in summary.values() if s["mastered"] and not s["open"])
        c1, c2 = st.columns(2)
        c1.metric(t("m_open"), n_open)
        c2.metric(t("m_mastered"), n_done)

        for code, s in summary.items():
            with st.container(border=True):
                if s["open"]:
                    badge = f'<span class="badge b-open">{t("open_label")}</span>'
                else:
                    badge = f'<span class="badge b-done">{t("mastered_label")}</span>'
                st.markdown(f"**{mname(code)}** {badge}", unsafe_allow_html=True)
                line = f"{t('first_seen')}: {s['first'] or '-'} · {t('times')}: {s['times']}"
                if s["done_on"] and not s["open"]:
                    line += f" · {t('mastered_on')}: {s['done_on']}"
                st.caption(line)

        st.subheader(t("timeline"))
        st.dataframe(
            [{t("col_date"): r["date"],
              t("col_mistake"): mname(r["code"]),
              t("col_status"): (t("history") if r["status"] != "current"
                                else t("mastered_label") if r["mastered"] else t("open_label")),
              t("col_memory"): r["text"]} for r in rows],
            width="stretch", hide_index=True)
    st.stop()

# ----- Student view -----
hero(t("caption"))

c_name, c_btn = st.columns([3, 1], vertical_alignment="bottom")
name = c_name.text_input(t("name"), value=st.session_state.get("student", ""), placeholder=t("name_ph"))
if c_btn.button(t("start"), type="primary", disabled=not name.strip(), width="stretch"):
    start_session(name.strip(), memory_on)

if "student" not in st.session_state:
    st.info(t("enter_name"))
    st.stop()

if not st.session_state.memory_on:
    st.warning(t("memory_off"))

# Score bar
s = st.session_state.score
c1, c2, c3 = st.columns(3)
c1.metric(t("m_right"), s["right"])
c2.metric(t("m_wrong"), s["wrong"])
c3.metric(t("m_open"), len(st.session_state.open))

# Session plan, built from memory
with st.container(border=True):
    st.subheader(t("plan_for", name=st.session_state.student))
    if st.session_state.open:
        st.write(t("struggled"))
        for code in st.session_state.open:
            n = st.session_state.streak.get(code, 0)
            topics = ", ".join(TOPICS[tp][lang()] for tp in MISCONCEPTIONS[code]["topics"])
            st.markdown(f"🎯 **{mname(code)}**  ·  {topics}")
            st.progress(n / MASTERY_STREAK, text=f"{n}/{MASTERY_STREAK}")
        st.caption(t("practise"))
    elif st.session_state.mastered_now:
        st.success(t("all_mastered"))
    else:
        st.write(t("no_past"))

    if st.session_state.memory_on and st.session_state.briefing:
        with st.expander(t("remembers")):
            st.text(st.session_state.briefing)

# Question card
q = st.session_state.question
meta = TOPICS[q["topic"]][lang()]
if q.get("target"):
    meta += " · " + t("targeting", name=mname(q["target"]))
st.markdown(f'<div class="qcard"><div class="meta">{meta}</div>'
            f'<div class="q">{question_text(q)} = ?</div></div>', unsafe_allow_html=True)

answered = st.session_state.feedback is not None and st.session_state.feedback[0] != "warn"
if not answered:
    with st.form("answer_form", clear_on_submit=True):
        raw = st.text_input(t("your_answer"))
        submitted = st.form_submit_button(t("check"), type="primary", width="stretch")
    if submitted and raw.strip():
        handle_answer(raw)
        st.rerun()

fb = st.session_state.feedback
if fb:
    kind, msg = fb
    if kind == "ok":
        st.success(msg)
    elif kind == "mastered":
        st.success(msg)
        st.balloons()
    elif kind == "wrong":
        st.error(msg)
    else:
        st.warning(msg)
    if kind != "warn" and st.button(t("next"), type="primary", width="stretch"):
        st.session_state.question = next_question()
        st.session_state.feedback = None
        st.rerun()