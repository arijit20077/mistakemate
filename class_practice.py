"""
MistakeMate - "Practice by Class" page.

Flow:   Board  ->  Class (1 to 10)  ->  Topic  ->  a set of 10 questions (MCQ and/or integer type)

app.py only calls   render(lang)   from here. All questions come from question_bank.py.
"""

import base64
import html
import os

import streamlit as st

from question_bank import BOOKS, BOARDS, CLASSES, CURRICULUM, make_question, topic_icon, topic_types, topics_for

SET_SIZE = 10           # questions in one practice set
BRAND = "#4f46e5"       # the one main colour; green / amber / red are used only for meaning (good / okay / needs help)
BOARD_TAG = {"wb": "WB", "cbse": "CBSE", "icse": "ICSE"}

# ---- Controlled colour. Set COLOURFUL = False to go back to the all-purple look. ----
COLOURFUL = True
BOARD_COL = {"wb": "#ea580c", "cbse": "#2563eb", "icse": "#0d9488"}      # West Bengal orange, CBSE blue, ICSE teal
AREA_COL = {"arith": "#f59e0b", "algebra": "#8b5cf6", "geometry": "#0ea5e9", "data": "#ec4899", "other": "#64748b"}
AREA_WORDS = {   # chapter name keywords -> maths area (first match wins)
    "data": ("data", "statistic", "probability", "chart", "graph", "mean", "median", "mode", "handling", "pictograph", "tally"),
    "algebra": ("algebra", "equation", "polynomial", "factor", "indice", "exponent", "power", "identit", "expression",
                "variable", "linear", "quadratic", "progression", "matri", "logarithm", "inequation", "surd", "root"),
    "arith": ("number", "fraction", "decimal", "interest", "percent", "profit", "loss", "ratio", "proportion", "addition",
              "subtraction", "multiplication", "division", "money", "time", "measure", "integer", "rational", "real",
              "hcf", "lcm", "gst", "tax", "banking", "share", "unitary", "average", "count", "place value", "weight", "length",
              "capacity", "calendar", "simplification", "estimation", "bill", "partnership", "speed"),
    "geometry": ("triangle", "circle", "angle", "line", "quadrilateral", "parallelogram", "polygon", "shape", "geometr",
                 "construct", "symmetr", "area", "perimeter", "volume", "surface", "mensuration", "coordinate", "theorem",
                 "similar", "congruen", "solid", "cube", "cylinder", "cone", "sphere", "pythagor", "rectangle", "square",
                 "locus", "tangent", "chord", "height", "distance", "trigonometr", "space", "pattern", "map", "clock", "rhombus"),}
AREA_NAME = {"en": {"arith": "Arithmetic", "algebra": "Algebra", "geometry": "Geometry", "data": "Data", "other": "Maths"},
             "bn": {"arith": "পাটিগণিত", "algebra": "বীজগণিত", "geometry": "জ্যামিতি", "data": "রাশিবিজ্ঞান", "other": "গণিত"}}
LOGO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logos")


def bcol(board):
    """The board's own colour (follows the student through class, chapter and quiz pages), or the brand purple."""
    return BOARD_COL.get(board, BRAND) if COLOURFUL and board else BRAND


AREA_FIRST = (("geometry", ("rectilinear", "reflection", "mid-point", "parallelopiped", "cylinder", "sphere", "cone")),
              ("arith", ("arithmetic expression",)), ("algebra", ("expansion", "inequalit", "index", "variation")))


def area_of(chapter_en):
    name = chapter_en.lower()
    for area, words in AREA_FIRST + tuple(AREA_WORDS.items()):
        if any(w in name for w in words):
            return area
    return "other"


def board_logo(board):
    """<img> from logos/<board>.png (or .svg / .jpg / .webp) if the file is there; otherwise the WB / CBSE / ICSE badge."""
    for ext, mime in (("png", "image/png"), ("svg", "image/svg+xml"), ("jpg", "image/jpeg"), ("webp", "image/webp")):
        path = os.path.join(LOGO_DIR, f"{board}.{ext}")
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            return f'<img class="blogo" src="data:{mime};base64,{data}" alt="{BOARD_TAG.get(board, board)} logo">'
    return BOARD_TAG.get(board, board.upper())

# Clean line icons (Lucide style, 24x24, stroke). icon("book") -> inline <svg>; app.py and teacher_report.py use them too.
ICONS = {
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
             '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "cap": '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    "check": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>'
            '<line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "alert": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
             '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "school": '<line x1="3" y1="22" x2="21" y2="22"/><line x1="6" y1="18" x2="6" y2="11"/><line x1="10" y1="18" x2="10" y2="11"/>'
              '<line x1="14" y1="18" x2="14" y2="11"/><line x1="18" y1="18" x2="18" y2="11"/><polygon points="12 2 20 7 4 7"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "trophy": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/>'
              '<path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/>'
              '<path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    "x": '<circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>',
    "brain": '<path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 '
             '2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-2.04Z"/><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96.44 '
             '2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-2.04Z"/>',
    "list": '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/>'
            '<line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/>'
             '<path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
}


def icon(name, size=20, colour="currentColor", width=2):
    return (f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{colour}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-0.18em">'
            f'{ICONS[name]}</svg>')

S = {
    "en": {
        "title": "Practice by Class", "sub": "Pick your board, your class and a chapter from your textbook - then solve MCQ and integer-type questions.",
        "home": "Boards", "w1": "Pick your board and class", "w2": "Choose a chapter from your textbook",
        "w3": "Solve 10 MCQ / integer questions",
        "indep": "MistakeMate is an independent learning project. It is not affiliated with or endorsed by WBBPE, WBBSE, CBSE or CISCE; board names and logos belong to their owners.", "w4": "MistakeMate remembers your mistakes", "step_board": "Step 1 · Choose your board", "step_class": "Step 2 · Choose your class",
        "step_topic": "Step 3 · Choose a chapter", "class": "Class", "topics": "chapters", "choose": "Choose",
        "back": "← Back", "mode": "Question type", "mixed": "Mixed", "mcq": "MCQ", "int": "Integer",
        "mcq_short": "MCQ", "int_short": "Integer", "start": "Start practice  →", "need_login": "Please sign in above first - then pick a chapter to start.", "q_of": "Question {i} of {n}",
        "pick": "Choose one answer:", "type_int": "Type your answer (a whole number):", "check": "Check answer",
        "next": "Next question ➜", "finish": "See my result  →", "quit": "✖ Stop this set",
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
        "home": "বোর্ড", "w1": "বোর্ড আর শ্রেণি বেছে নাও", "w2": "পাঠ্যবইয়ের অধ্যায় বেছে নাও",
        "w3": "১০টি MCQ / পূর্ণসংখ্যার প্রশ্ন করো",
        "indep": "MistakeMate একটি স্বাধীন শিক্ষা প্রকল্প। এটি WBBPE, WBBSE, CBSE বা CISCE-এর সঙ্গে যুক্ত বা তাদের অনুমোদিত নয়; বোর্ডের নাম ও লোগো তাদের নিজস্ব।", "w4": "MistakeMate তোমার ভুল মনে রাখে", "step_board": "ধাপ 1 · তোমার বোর্ড বেছে নাও", "step_class": "ধাপ 2 · তোমার শ্রেণি বেছে নাও",
        "step_topic": "ধাপ 3 · একটি অধ্যায় বেছে নাও", "class": "শ্রেণি", "topics": "টি অধ্যায়", "choose": "বেছে নাও",
        "back": "← ফিরে যাও", "mode": "প্রশ্নের ধরন", "mixed": "মিশ্র", "mcq": "MCQ", "int": "পূর্ণসংখ্যা",
        "mcq_short": "MCQ", "int_short": "পূর্ণসংখ্যা", "start": "অনুশীলন শুরু করো  →", "need_login": "আগে উপরে লগইন করো - তারপর একটি অধ্যায় বেছে শুরু করো।", "q_of": "প্রশ্ন {i} / {n}",
        "pick": "একটি উত্তর বেছে নাও:", "type_int": "তোমার উত্তর লেখো (পূর্ণসংখ্যা):", "check": "উত্তর মিলিয়ে দেখো",
        "next": "পরের প্রশ্ন ➜", "finish": "আমার ফল দেখো  →", "quit": "✖ এই সেট বন্ধ করো",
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
/* ===== design system: one card = one container (text + its button) ===== */
[class*="st-key-cpcard_"] {background: white; border: 1px solid #e6e8f2; border-radius: 16px; padding: 0 0 12px 0 !important;
    box-shadow: 0 1px 2px rgba(16, 24, 40, .04), 0 4px 12px rgba(16, 24, 40, .05); gap: 6px !important;
    transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease; overflow: hidden;}
[class*="st-key-cpcard_"]:hover {transform: translateY(-3px); border-color: #c7d2fe;
    box-shadow: 0 10px 24px rgba(79, 70, 229, .12);}
[class*="st-key-cpcard_"] .bcard, [class*="st-key-cpcard_"] .ccard, [class*="st-key-cpcard_"] .tcard {
    box-shadow: none !important; border: 0 !important; background: transparent !important; transform: none !important;
    min-height: 0;}
[class*="st-key-cpcard_"] [data-testid="stButton"], [class*="st-key-cpcard_"] .stButton {padding: 0 12px;}
[class*="st-key-cpcard_"] button {border-radius: 10px !important;}
[class*="st-key-cpcard_"] button[kind="secondary"] {background: #f5f5ff; border: 1px solid #e0e7ff; color: #4338ca;}
[class*="st-key-cpcard_"] button[kind="secondary"]:hover {background: #4f46e5; color: white; border-color: #4f46e5;}
[class*="st-key-cpcard_"] button[kind="secondary"] p {font-weight: 600;}
.bcard {padding: 22px 18px 12px 18px; border-top: 0;}
.bcard .ic {width: 84px; height: 84px; border-radius: 20px; background: color-mix(in srgb, var(--c) 12%, white); color: var(--c); font-size: 1.05rem;
            font-weight: 800; letter-spacing: .5px;}
.bcard .pill {background: color-mix(in srgb, var(--c) 12%, white); color: var(--c);}
.bcard {border-top: 5px solid var(--c) !important; border-radius: 16px 16px 0 0;}
.bcard .blogo {width: 66px; height: 66px; object-fit: contain; border-radius: 50%; background: white;}
.ccard .n {color: var(--c) !important;}
.tcard .area {float: right; font-size: .7rem; font-weight: 700; border-radius: 999px; padding: 3px 9px; margin-top: 6px;
              background: color-mix(in srgb, var(--c) 13%, white); color: color-mix(in srgb, var(--c) 80%, black);}
.tcard {box-shadow: inset 4px 0 0 var(--c) !important;}
.ccard {padding: 16px 8px 8px 8px; border-top: 0;}
.ccard .n {color: #1e1b4b;}
.tcard {padding: 14px 16px 12px 16px; border-left: 0; min-height: 0;}
.tcard .num {display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px; border-radius: 10px;
             background: color-mix(in srgb, var(--c) 13%, white) !important; color: color-mix(in srgb, var(--c) 80%, black) !important;
             background: #eef2ff; color: #4338ca; font-weight: 800; font-size: .9rem;}
.tcard .ic {font-size: 1rem;}
.bookline {font-size: .9rem; color: #475467; margin: -2px 0 8px 0;}
.welcome {display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 0 0 16px 0;}
.welcome .ws {display: flex; align-items: center; gap: 10px; background: white; border: 1px solid #e6e8f2; border-radius: 14px;
              padding: 10px 12px; font-size: .86rem; font-weight: 600; color: #1e1b4b;}
.welcome .wi {flex: 0 0 34px; height: 34px; border-radius: 10px; background: #eef2ff; display: flex; align-items: center;
              justify-content: center;}
.crumb.on {background: var(--c, #4f46e5);}
.qcard {border-color: color-mix(in srgb, var(--c) 40%, white) !important;
        background: linear-gradient(180deg, #ffffff 0%, color-mix(in srgb, var(--c) 7%, white) 100%) !important;}
.qcard .meta {color: var(--c) !important;}
@media (max-width: 900px) {.welcome {grid-template-columns: 1fr 1fr;}}
@media (max-width: 520px) {.welcome {grid-template-columns: 1fr 1fr; gap: 8px;} .welcome .ws {font-size: .78rem; padding: 8px;}
  .welcome .wi {flex-basis: 28px; height: 28px;}}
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
    """The signed-in student's memory key (app.py's sign-in), or the typed name in the old setup."""
    if HOOKS.get("who"):
        return (HOOKS["who"]() or "").strip()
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
    col = bcol(b)
    items = [(s("home"), b is None)]
    if b:
        items.append((_board_name(b), c is None))
    if c:
        items.append((_class_name(c), ti is None))
    if ti is not None:
        en, bn, _ = topics_for(b, c)[ti]
        items.append((bn if _lang() == 'bn' else en, True))
    parts = [f'<span class="crumb{" on" if on else ""}">{html.escape(txt)}</span>' for txt, on in items]
    st.markdown(f'<div class="crumbs" style="--c:{col}">' + '<span class="sep">›</span>'.join(parts) + "</div>",
                unsafe_allow_html=True)


def _pick_board():
    steps = [("school", s("w1")), ("layers", s("w2")), ("check", s("w3")), ("brain", s("w4"))]
    st.markdown('<div class="welcome">' + "".join(
        f'<div class="ws"><span class="wi">{icon(ic, 18, BRAND)}</span><span>{html.escape(txt)}</span></div>' for ic, txt in steps)
        + '</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="steph">{s("step_board")}</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for col, (k, b) in zip(cols, BOARDS.items()):
        n_topics = sum(len(CURRICULUM[k][c]) for c in CLASSES)          # chapters across Class 1-10
        with col, st.container(key=f"cpcard_b_{k}"):
            st.markdown(f'<div class="bcard" style="--c:{bcol(k)}"><div class="ic">{board_logo(k)}</div>'
                        f'<div class="nm">{b[_lang()]}</div><div class="fl">{b["full_" + _lang()]}</div>'
                        f'<span class="pill">{s("board_classes")} · {n_topics} {s("topics")}</span></div>',
                        unsafe_allow_html=True)
            st.button(f"{s('choose')} {b[_lang()]}  →", key=f"cp_b_{k}", type="primary", width="stretch",
                      on_click=_go, kwargs={"cp_board": k, "cp_class": None})
    st.caption(s("note"))
    st.caption(s("indep"))


def _pick_class(board):
    col = bcol(board)
    c_back, c_h = st.columns([1, 5], vertical_alignment="center")
    c_back.button(s("back"), key="cp_back_b", on_click=_go, kwargs={"cp_board": None}, width="stretch")
    c_h.markdown(f'<div class="steph" style="margin:0">{s("step_class")}</div>', unsafe_allow_html=True)
    for row in (CLASSES[:5], CLASSES[5:]):
        cols = st.columns(5)
        for c, n in zip(cols, row):
            with c, st.container(key=f"cpcard_c_{n}"):
                st.markdown(f'<div class="ccard" style="--c:{col}"><div class="l">{s("class")}</div>'
                            f'<div class="n">{n}</div><div class="t">{len(CURRICULUM[board][n])} {s("topics")}</div></div>',
                            unsafe_allow_html=True)
                st.button(_class_name(n), key=f"cp_c_{n}", width="stretch", on_click=_go, kwargs={"cp_class": n})


def _pick_topic(board, cls):
    colour = bcol(board)
    c_back, c_h = st.columns([1, 5], vertical_alignment="center")
    c_back.button(s("back"), key="cp_back_c", on_click=_go, kwargs={"cp_class": None}, width="stretch")
    c_h.markdown(f'<div class="steph" style="margin:0">{s("step_topic")}</div>', unsafe_allow_html=True)

    st.markdown(f'<div class="bookline">{icon("book", 16, colour)} {s("book")}: <b>{html.escape(BOOKS[board][cls])}</b></div>',
                unsafe_allow_html=True)
    if HOOKS.get("login"):
        signed = bool(HOOKS["login"]())   # one sign-in with a student ID (from app.py)
        c_mode = st.container()
        if not signed:
            st.info(s("need_login"))
    else:
        signed = True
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
            area = area_of(en) if COLOURFUL else "other"
            acol = AREA_COL[area] if COLOURFUL else colour
            with col, st.container(key=f"cpcard_t_{ti}"):
                st.markdown(f'<div class="tcard" style="--c:{acol}"><div class="ic"><span class="num">{ti + 1:02d}</span>'
                            + (f'<span class="area">{AREA_NAME[_lang()][area]}</span>' if COLOURFUL else "") +
                            f'</div>'
                            f'<div class="nm">{html.escape(bn if _lang() == "bn" else en)}</div>{chips}</div>',
                            unsafe_allow_html=True)
                can = bool(types) and (kind != "int" or "int" in types)
                tip = None if can else (s("only_mcq") if types else s("no_quiz"))
                if can and not signed:
                    can, tip = False, s("need_login")
                st.button(s("start"), key=f"cp_t_{ti}", width="stretch", disabled=not can,
                          help=tip, on_click=_start_set, args=(board, cls, ti, kind))


def _check(q, answer):
    sset = st.session_state.cp_set
    if sset["checked"] or len(sset["results"]) > sset["i"]:
        return                      # a double click: this question is already answered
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


def _next(i):
    """Go to the next question. A second quick click on the same button is ignored."""
    sset = st.session_state.get("cp_set")
    if not sset or sset["i"] != i or not sset["checked"]:
        return
    sset["i"] += 1
    sset["checked"] = False


def _quiz(board, cls, ti):
    sset = st.session_state.cp_set
    colour = bcol(board)
    lang = _lang()
    done = len(sset["results"])      # safety: keep the question number and the answers in step
    want = done - 1 if sset["checked"] and done else done
    if sset["i"] != want:
        sset["i"] = min(want, len(sset["qs"]) - 1)
        sset["checked"] = sset["i"] < done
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
    meta = (f'{_board_name(board)} · {_class_name(cls)} · {html.escape(bn if lang == "bn" else en)}'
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
    st.button(s("finish") if last else s("next"), key=f"cp_next_{i}", type="primary", width="stretch", on_click=_next, args=(i,))


def _result(board, cls, ti):
    sset = st.session_state.cp_set
    colour = bcol(board)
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
    st.markdown(f"### {s('result')}")
    m = mastery(sset["results"])
    badge, badge_col = mastery_badge(m)
    ring_col = "#10b981" if pct >= 80 else "#f59e0b" if pct >= 50 else "#ef4444"
    msg = s("great") if pct >= 80 else s("good") if pct >= 50 else s("keep")
    en, bn, _ = topics_for(board, cls)[ti]
    st.markdown(f'<div class="ringwrap">{ring_svg(pct, ring_col)}<div class="msg"><b>{html.escape(bn if lang == "bn" else en)}</b>'
                f'<p>{msg}</p><span class="mbadge" style="background:{badge_col}1f;color:{badge_col}">{badge} · {s("mastery")} {m}/100</span>'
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

    with st.expander(s("review")):
        for k, (q, r) in enumerate(zip(sset["qs"], sset["results"]), 1):
            mark, c = ("✅", "#10b981") if r["ok"] else ("❌", "#ef4444")
            st.markdown(f'<div class="rv" style="--c:{c}">{mark} <b>{k}.</b> {html.escape(q[lang])}<br>'
                        f'<small>{s("yours")}: <b>{html.escape(str(r["yours"]))}</b> · {s("ans")}: '
                        f'<b>{html.escape(str(q["ans"]))}</b></small></div>', unsafe_allow_html=True)


def render(lang="en", memory_on=False, save=None, recall=None, login=None, who=None):
    """Draw the whole Practice-by-Class page.
    save(student, kind, text, **labels) and recall(student, topic) connect it to Geniffy memory (from app.py)."""
    st.session_state.lang = lang
    HOOKS.update(memory_on=memory_on, save=save, recall=recall, login=login, who=who)
    if not who and not st.session_state.get("cp_name") and st.session_state.get("student"):
        st.session_state.cp_name = st.session_state.student
    for k in ("cp_board", "cp_class", "cp_topic", "cp_set"):
        st.session_state.setdefault(k, None)
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="hero blue"><h1><span class="hico">{icon("book", 30, "white")}</span>{s("title")}</h1><p>{s("sub")}</p></div>', unsafe_allow_html=True)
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
