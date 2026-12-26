"""
MistakeMate - an adaptive maths tutor that remembers each student's mistakes.
4 levels: 1 whole numbers, 2 fractions, 3 mixed fractions (BODMAS), 4 shapes word problems.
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

import base64
import csv
import hmac
import html
import io
import os
import random
import secrets
import sys
import time
import uuid
import re
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from math import lcm

import streamlit as st
from dotenv import load_dotenv
from geniffy import Geniffy

import class_practice          # "Practice by Class" page: Board -> Class -> Topic (class_practice.py)
import teacher_report          # Teacher dashboard for Practice by Class + Excel report (teacher_report.py)
import question_bank


def _fresh_helpers():
    """After a git push, Streamlit Cloud can keep the OLD helper files in memory while app.py is new, which gives a
    TypeError. Reload question_bank, class_practice and teacher_report (in that order) whenever a file on disk is
    newer than the copy in memory, or the copy in memory was loaded by an older app.py."""
    import importlib
    with _HELPER_LOCK:
        mods = (question_bank, class_practice, teacher_report)
        stale = False
        for mod in mods:
            try:
                stale = stale or getattr(mod, "_mm_mtime", None) != os.path.getmtime(mod.__file__)
            except (OSError, TypeError):
                pass
        if stale:
            for mod in mods:
                fresh = importlib.reload(mod)
                fresh._mm_mtime = os.path.getmtime(fresh.__file__)


import threading as _threading
_HELPER_LOCK = _threading.Lock()
try:
    _fresh_helpers()
except Exception as _err:           # never stop the app over this; the log says why
    print(f"[MistakeMate] reloading helper files failed - {type(_err).__name__}: {_err}", file=sys.stderr, flush=True)

load_dotenv()

BATCH_SPACE = "batch_aot_2026"   # shared space for the teacher view
MASTERY_STREAK = 2               # correct answers in a row needed to retire a mistake
SEARCH_LIMIT = 50                # Geniffy returns at most 50 results per search
# Password for the Teacher section. Set TEACHER_PASSWORD in your .env file to change it.
TEACHER_PASSWORD = os.getenv("TEACHER_PASSWORD", "ABCD1234")

# ---------------------------------------------------------------------------
# Topics and levels
# ---------------------------------------------------------------------------
TOPICS = {
    "w_add": {"symbol": "+", "en": "Adding numbers", "bn": "সংখ্যার যোগ"},
    "w_sub": {"symbol": "−", "en": "Subtracting numbers", "bn": "সংখ্যার বিয়োগ"},
    "w_mul": {"symbol": "×", "en": "Multiplying numbers", "bn": "সংখ্যার গুণ"},
    "w_div": {"symbol": "÷", "en": "Dividing numbers", "bn": "সংখ্যার ভাগ"},
    "add": {"symbol": "+", "en": "Adding fractions", "bn": "ভগ্নাংশের যোগ"},
    "sub": {"symbol": "-", "en": "Subtracting fractions", "bn": "ভগ্নাংশের বিয়োগ"},
    "mul": {"symbol": "×", "en": "Multiplying fractions", "bn": "ভগ্নাংশের গুণ"},
    "div": {"symbol": "÷", "en": "Dividing fractions", "bn": "ভগ্নাংশের ভাগ"},
    "mix": {"symbol": "", "en": "Mixed fraction expressions", "bn": "মিশ্র ভগ্নাংশের অঙ্ক"},
    "geo": {"symbol": "", "en": "Shape word problems", "bn": "আকারের কথার অঙ্ক"},
}

LEVELS = {
    1: {"icon": "🔢", "en": "Number Basics", "bn": "সংখ্যার প্রাথমিক", "colour": "#0ea5e9",
        "desc_en": "+ − × ÷ with whole numbers", "desc_bn": "পূর্ণসংখ্যার যোগ, বিয়োগ, গুণ, ভাগ",
        "topics": ["w_add", "w_sub", "w_mul", "w_div"]},
    2: {"icon": "🍕", "en": "Fraction Basics", "bn": "ভগ্নাংশের প্রাথমিক", "colour": "#8b5cf6",
        "desc_en": "Add, subtract, multiply, divide fractions", "desc_bn": "ভগ্নাংশের যোগ, বিয়োগ, গুণ, ভাগ",
        "topics": ["add", "sub", "mul", "div"]},
    3: {"icon": "🧩", "en": "Mixed Fractions", "bn": "মিশ্র ভগ্নাংশ", "colour": "#f59e0b",
        "desc_en": "Two operations, BODMAS and brackets", "desc_bn": "দুটো চিহ্ন, BODMAS আর বন্ধনী",
        "topics": ["mix"]},
    4: {"icon": "📐", "en": "Shapes & Word Problems", "bn": "আকার ও কথার অঙ্ক", "colour": "#10b981",
        "desc_en": "Area, perimeter, volume, circles", "desc_bn": "ক্ষেত্রফল, পরিসীমা, আয়তন, বৃত্ত",
        "topics": ["geo"]},
}
LEVEL_GOAL = 5          # correct answers in one session to complete a level


def level_of_topic(topic):
    return next(n for n, lv in LEVELS.items() if topic in lv["topics"])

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
    # ----- Level 1: whole numbers -----
    "no_carry": {
        "topics": ["w_add"],
        "en": "Forgetting to carry", "bn": "হাতে রাখা (carry) ভুলে যাওয়া",
        "sentence": "Misconception: in whole-number addition the student forgot to carry over to the next column.",
        "keywords": ["forgot to carry", "without carrying", "forgot the carry", "forgetting to carry"],
        "explain_en": "When a column adds up to 10 or more, write only the ones digit and carry the 1 to "
                      "the next column.",
        "explain_bn": "কোনো ঘরের যোগফল ১০ বা তার বেশি হলে শুধু একক অঙ্কটি লেখো আর ১ হাতে রেখে পরের ঘরে যোগ করো।",
    },
    "smaller_from_larger": {
        "topics": ["w_sub"],
        "en": "Not borrowing (smaller from larger)", "bn": "ধার না নিয়ে বড় থেকে ছোট বিয়োগ",
        "sentence": "Misconception: in whole-number subtraction the student subtracted the smaller digit from "
                    "the larger in each column instead of borrowing.",
        "keywords": ["instead of borrowing", "smaller digit from the larger", "did not borrow",
                     "without borrowing"],
        "explain_en": "If the top digit is smaller than the bottom digit, borrow 1 ten from the next column. "
                      "Don't just flip the subtraction around.",
        "explain_bn": "উপরের অঙ্ক নিচের অঙ্কের চেয়ে ছোট হলে পাশের ঘর থেকে ১ ধার নাও। উল্টো করে বিয়োগ কোরো না।",
    },
    "times_table_slip": {
        "topics": ["w_mul", "w_div"],
        "en": "Times-table slip (one group off)", "bn": "নামতায় ভুল (এক গ্রুপ কম/বেশি)",
        "sentence": "Misconception: the student made a times-table slip, with an answer one group too many "
                    "or too few.",
        "keywords": ["times-table slip", "times table slip", "one group too many"],
        "explain_en": "Your answer is one group off. Count the groups carefully - check the times table "
                      "line by line.",
        "explain_bn": "তোমার উত্তর এক গ্রুপ কম বা বেশি। নামতাটা লাইন ধরে ধরে মিলিয়ে দেখো।",
    },
    "wrong_operation": {
        "topics": ["w_add", "w_sub", "w_mul", "w_div"],
        "en": "Using the wrong operation", "bn": "ভুল চিহ্নের অঙ্ক করা",
        "sentence": "Misconception: the student used the wrong operation (for example multiplied when the "
                    "question asked to divide).",
        "keywords": ["wrong operation", "used the wrong operation", "multiplied when the question"],
        "explain_en": "Read the sign carefully before you start: + add, − subtract, × multiply, ÷ divide.",
        "explain_bn": "শুরু করার আগে চিহ্নটা ভালো করে দেখো: + যোগ, − বিয়োগ, × গুণ, ÷ ভাগ।",
    },
    # ----- Level 2: dividing fractions -----
    "div_no_flip": {
        "topics": ["div"],
        "en": "Dividing without flipping", "bn": "উল্টো না করে ভাগ",
        "sentence": "Misconception: when dividing fractions the student multiplied straight across without "
                    "flipping the second fraction.",
        "keywords": ["without flipping", "did not flip", "multiplied straight across"],
        "explain_en": "To divide by a fraction, flip the SECOND fraction (its reciprocal) and then multiply.",
        "explain_bn": "ভগ্নাংশ দিয়ে ভাগ করতে দ্বিতীয় ভগ্নাংশটি উল্টে দাও (অন্যোন্যক), তারপর গুণ করো।",
    },
    "div_flip_first": {
        "topics": ["div"],
        "en": "Flipping the wrong fraction", "bn": "ভুল ভগ্নাংশ উল্টানো",
        "sentence": "Misconception: when dividing fractions the student flipped the first fraction instead "
                    "of the second.",
        "keywords": ["flipped the first fraction", "flipped the wrong fraction"],
        "explain_en": "Keep the first fraction as it is. Only the fraction you divide BY gets flipped.",
        "explain_bn": "প্রথম ভগ্নাংশ যেমন আছে তেমনই রাখো। যেটা দিয়ে ভাগ করছ শুধু সেটাই উল্টাও।",
    },
    # ----- Level 3: two operations -----
    "bodmas_order": {
        "topics": ["mix"],
        "en": "Ignoring BODMAS (order of operations)", "bn": "BODMAS-এর নিয়ম না মানা",
        "sentence": "Misconception: in a mixed expression the student worked strictly left to right and "
                    "ignored the order of operations (BODMAS).",
        "keywords": ["order of operations", "bodmas", "left to right"],
        "explain_en": "Multiplication and division come BEFORE addition and subtraction (BODMAS). "
                      "Do the × or ÷ part first, then the + or −.",
        "explain_bn": "যোগ-বিয়োগের আগে গুণ-ভাগ করতে হয় (BODMAS)। আগে × বা ÷ অংশটা করো, তারপর + বা −।",
    },
    "ignored_brackets": {
        "topics": ["mix"],
        "en": "Ignoring the brackets", "bn": "বন্ধনী উপেক্ষা করা",
        "sentence": "Misconception: the student ignored the brackets and multiplied before working out the "
                    "part inside the brackets.",
        "keywords": ["ignored the brackets", "ignoring the brackets", "inside the brackets"],
        "explain_en": "Brackets come FIRST in BODMAS. Work out the part inside ( ) before anything else.",
        "explain_bn": "BODMAS-এ বন্ধনী সবার আগে। আগে ( )-এর ভেতরের অংশটা করো।",
    },
    # ----- Level 4: shapes -----
    "area_perimeter_mixup": {
        "topics": ["geo"],
        "en": "Mixing up area and perimeter", "bn": "ক্ষেত্রফল আর পরিসীমা গুলিয়ে ফেলা",
        "sentence": "Misconception: in a geometry problem the student mixed up area and perimeter "
                    "(or circumference).",
        "keywords": ["mixed up area and perimeter", "area and perimeter", "area with perimeter"],
        "explain_en": "Perimeter is the distance AROUND a shape (add up the sides). Area is the space INSIDE "
                      "it (square units). Check which one the question asks for.",
        "explain_bn": "পরিসীমা হলো আকারের চারপাশের দূরত্ব (বাহুগুলোর যোগফল)। ক্ষেত্রফল হলো ভেতরের জায়গা "
                      "(বর্গ একক)। প্রশ্নে কোনটা চাওয়া হয়েছে দেখো।",
    },
    "triangle_half": {
        "topics": ["geo"],
        "en": "Forgetting the ½ in triangle area", "bn": "ত্রিভুজের ক্ষেত্রফলে ½ ভুলে যাওয়া",
        "sentence": "Misconception: the student forgot to multiply by one half when finding the area of a "
                    "triangle.",
        "keywords": ["forgot to multiply by one half", "forgot the half", "one half"],
        "explain_en": "Area of a triangle = ½ × base × height. Without the ½ you get the area of a whole "
                      "rectangle!",
        "explain_bn": "ত্রিভুজের ক্ষেত্রফল = ½ × ভূমি × উচ্চতা। ½ বাদ দিলে পুরো আয়তক্ষেত্রের ক্ষেত্রফল হয়ে যায়!",
    },
    "radius_diameter": {
        "topics": ["geo"],
        "en": "Mixing up radius and diameter", "bn": "ব্যাসার্ধ আর ব্যাস গুলিয়ে ফেলা",
        "sentence": "Misconception: in a circle problem the student mixed up the radius and the diameter.",
        "keywords": ["radius and the diameter", "radius and diameter", "used the diameter"],
        "explain_en": "Radius = centre to edge. Diameter = edge to edge = 2 × radius. The formulas use the "
                      "radius r.",
        "explain_bn": "ব্যাসার্ধ = কেন্দ্র থেকে পরিধি। ব্যাস = এক পাশ থেকে অন্য পাশ = ২ × ব্যাসার্ধ। "
                      "সূত্রে ব্যাসার্ধ (r) লাগে।",
    },
    "not_squared": {
        "topics": ["geo"],
        "en": "Forgetting to square or cube", "bn": "বর্গ বা ঘন করতে ভুলে যাওয়া",
        "sentence": "Misconception: the student did not square or cube correctly (for example multiplied "
                    "by 2 or 3 instead of squaring or cubing).",
        "keywords": ["instead of squaring", "instead of cubing", "forgot to square", "forgot to cube",
                     "square or cube"],
        "explain_en": "r² means r × r (not r × 2). a³ means a × a × a (not a × 3).",
        "explain_bn": "r² মানে r × r (r × 2 নয়)। a³ মানে a × a × a (a × 3 নয়)।",
    },
    "half_perimeter": {
        "topics": ["geo"],
        "en": "Adding only two sides for perimeter", "bn": "পরিসীমায় শুধু দুটো বাহু যোগ করা",
        "sentence": "Misconception: for a perimeter the student added only two of the sides instead of "
                    "going all the way around the shape.",
        "keywords": ["only two of the sides", "only two sides", "all the way around"],
        "explain_en": "Perimeter goes ALL the way around. A rectangle has 4 sides: 2 × (length + breadth). "
                      "A square has 4 equal sides: 4 × side.",
        "explain_bn": "পরিসীমা মানে পুরো চারপাশ। আয়তক্ষেত্রের ৪টি বাহু: ২ × (দৈর্ঘ্য + প্রস্থ)। "
                      "বর্গক্ষেত্রের ৪টি সমান বাহু: ৪ × বাহু।",
    },
}


# Badges earned when a misconception is mastered: (icon, English, Bengali)
BADGES = {
    "add_denominators": ("🛡️", "Denominator Defender", "হর-রক্ষক"),
    "keep_one_denominator": ("🔄", "Converter Pro", "রূপান্তর-ওস্তাদ"),
    "no_numerator_scaling": ("⚖️", "Scale Master", "মাপের মাস্টার"),
    "mult_cross": ("🥷", "Multiplication Ninja", "গুণের নিনজা"),
    "mult_keep_denominator": ("🎯", "Bottom-Line Boss", "হরের বস"),
    "no_carry": ("🎒", "Carry Captain", "ক্যারি ক্যাপ্টেন"),
    "smaller_from_larger": ("🏦", "Borrowing Boss", "ধার নেওয়ার ওস্তাদ"),
    "times_table_slip": ("✖️", "Times-Table Titan", "নামতার রাজা"),
    "wrong_operation": ("🔍", "Sign Detective", "চিহ্ন গোয়েন্দা"),
    "div_no_flip": ("🔃", "Flip Master", "উল্টানোর ওস্তাদ"),
    "div_flip_first": ("🪞", "Reciprocal Ranger", "অন্যোন্যক রেঞ্জার"),
    "bodmas_order": ("🧠", "BODMAS Boss", "BODMAS বস"),
    "ignored_brackets": ("🧱", "Bracket Boss", "বন্ধনীর বস"),
    "area_perimeter_mixup": ("📏", "Shape Sense", "আকারের বোধ"),
    "triangle_half": ("🔺", "Triangle Pro", "ত্রিভুজ প্রো"),
    "radius_diameter": ("⭕", "Circle Champion", "বৃত্ত চ্যাম্পিয়ন"),
    "not_squared": ("🟦", "Power Player", "ঘাতের খেলোয়াড়"),
    "half_perimeter": ("🧵", "Perimeter Pro", "পরিসীমা প্রো"),
}


# Short column names for the teacher's table: (English, Bengali)
SHORT = {
    "add_denominators": ("Adds denominators", "হর যোগ করে"),
    "keep_one_denominator": ("Keeps one denominator", "একটা হর রাখে"),
    "no_numerator_scaling": ("Numerators not scaled", "লব গুণ করে না"),
    "mult_cross": ("Cross-multiplies", "আড়াআড়ি গুণ"),
    "mult_keep_denominator": ("Keeps denominator in ×", "গুণে হর রাখে"),
    "no_carry": ("Forgets to carry", "হাতে রাখে না"),
    "smaller_from_larger": ("Doesn't borrow", "ধার নেয় না"),
    "times_table_slip": ("Times-table slip", "নামতায় ভুল"),
    "wrong_operation": ("Wrong operation", "ভুল চিহ্ন"),
    "div_no_flip": ("Divides without flipping", "উল্টায় না"),
    "div_flip_first": ("Flips wrong fraction", "ভুলটা উল্টায়"),
    "bodmas_order": ("Ignores BODMAS", "BODMAS মানে না"),
    "ignored_brackets": ("Ignores brackets", "বন্ধনী মানে না"),
    "area_perimeter_mixup": ("Area ↔ perimeter", "ক্ষেত্রফল ↔ পরিসীমা"),
    "triangle_half": ("Forgets ½ (triangle)", "½ ভুলে যায়"),
    "radius_diameter": ("Radius ↔ diameter", "ব্যাসার্ধ ↔ ব্যাস"),
    "not_squared": ("Forgets to square/cube", "বর্গ/ঘন ভুলে যায়"),
    "half_perimeter": ("Adds only 2 sides", "দুটো বাহু যোগ"),
}

# ---------------------------------------------------------------------------
# Screen text in English and Bengali
# ---------------------------------------------------------------------------
T = {
    "en": {
        "caption": "A maths tutor that remembers your mistakes - and helps you stop making them.",
        "student": "Mistake Coach", "teacher": "Teacher", "view": "View", "classwise": "Practice by Class",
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
        "id_mode": "Sign in", "id_existing": "Existing student", "id_newstu": "New student",
        "id_need_both": "Please type both your name and your student ID.",
        "id_bad_format": "A student ID looks like MM-1234. Please check it.",
        "id_retry": "Try again", "id_done": "Registration complete!",
        "id_why": "We ask for your mobile number and address only so your teacher can contact you. Only your teacher can see them, on the password-protected Teacher page.",
        "reg_name": "Full name", "reg_mobile": "Mobile number", "reg_address": "Address",
        "reg_address_ph": "House, area, town", "reg_err_name": "Please type your full name.",
        "reg_err_mobile": "Please type a valid 10-digit mobile number (it starts with 6, 7, 8 or 9).",
        "reg_err_address": "Please type your address (at least a few words).",
        "id_claim_any": "I practised on MistakeMate before student IDs existed - keep my old history",
        "id_claim_taken": "Someone already kept the old history for {name}, so you get a fresh start.",
        "id_private": "Private: mobile numbers and addresses are shown only here.", "id_search": "Search by name, ID or mobile",
        "id_title": "Student login",
        "id_help": "Each student gets a short ID (like MM-4821), so two students with the same name never mix their memory.",
        "id_continue": "Continue", "id_label": "Your student ID", "id_open": "Open my portal",
        "id_have": "{name} is already registered. Type your student ID to open your own portal.",
        "id_wrong": "The name and student ID do not match. Check both and try again, or ask your teacher for your ID.",
        "id_forgot": "Forgot your ID? Your teacher can see it on the Teacher page (Manage students).",
        "id_new_same": "I'm a different student called {name} - give me a new ID",
        "id_new": "{name} is new here. Register once and you will get your own student ID.",
        "id_claim": "I practised as {name} before student IDs existed - keep my old history with my new ID",
        "id_register": "Register and get my ID", "id_switch": "Switch student",
        "id_down": "Sorry, we could not open the student list just now. Please press Try again in a minute, or practise now without saving.",
        "prob_title": "Recent memory problems",
        "prob_help": "What went wrong when students signed in or registered on this server (names and numbers hidden). Also in Manage app > Logs.",
        "id_offline": "Practise without saving", "id_your": "Your student ID",
        "id_write": "Write this down! You need it every time you sign in (your teacher can also see it).",
        "id_ok": "I've written it down", "id_old": "old account", "id_nosave": "not saved",
        "id_mem_off": "Memory is OFF, so no ID is needed - nothing will be saved.",
        "id_list": "Student IDs", "id_list_none": "No students registered yet.",
        "id_c_name": "Name", "id_c_id": "Student ID", "id_c_key": "Shown in reports as", "id_c_when": "Registered on",
        "progress_hint": "Whose progress do you want to see?", "load_progress": "Show progress",
        "open_label": "Still practising", "mastered_label": "Mastered",
        "first_seen": "First seen", "times": "Times made", "mastered_on": "Mastered on",
        "timeline": "Memory timeline (straight from Geniffy)",
        "no_progress": "No mistakes on record yet - start a session and practise!",
        "col_date": "Date", "col_mistake": "Mistake", "col_status": "Status",
        "col_memory": "What Geniffy remembers", "history": "History (replaced)",
        "m_right": "Right", "m_wrong": "Wrong", "m_open": "Open mistakes", "m_mastered": "Mastered",
        "loading_progress": "Reading the memory timeline...",
        "xp": "XP", "fire": "Streak",
        "toast_saved": "💾 Saved to {name}'s memory: {m}",
        "toast_recalled": "🧠 Geniffy remembered {n} past mistake(s) for {name}",
        "toast_fresh": "🧠 New student - a memory space was created for {name}",
        "toast_mastered": "🏅 Badge earned: {b}! Memory updated with correct()",
        "solution": "See the solution step by step",
        "step_lcm": "**Step 1 · Common denominator:** the LCM of {b} and {d} is **{L}**.",
        "step_convert": "**Step 2 · Convert both fractions:** {a}/{b} = **{x}/{L}** and {c}/{d} = **{y}/{L}**.",
        "step_combine": "**Step 3 · {verb} only the numerators:** {x} {op} {y} = **{z}**, so we get **{z}/{L}**.",
        "verb_add": "Add", "verb_sub": "Subtract",
        "step_simplify": "**Step 4 · Simplify:** {z}/{L} = **{ans}**.",
        "step_mul1": "**Step 1 · Top × top:** {a} × {c} = **{n}**.",
        "step_mul2": "**Step 2 · Bottom × bottom:** {b} × {d} = **{m}**.",
        "step_mul3": "**Step 3 · Simplify:** {n}/{m} = **{ans}**.",
        "bar_answer": "Answer", "bar_yours": "Your answer", "bar_correct": "Correct",
        "badges": "My badges", "no_badges": "Master a mistake to earn your first badge!",
        "feat1_t": "Spots the misconception",
        "feat1_d": "Not just right or wrong - it works out WHY your answer was wrong.",
        "feat2_t": "Remembers with Geniffy",
        "feat2_d": "Every misconception is saved to your own memory space and recalled next time.",
        "feat3_t": "Retires mastered mistakes",
        "feat3_d": "Get it right twice in a row and the mistake is retired - with a badge.",
        "how": "How it works",
        "how1": "Enter your name", "how2": "Practise fractions",
        "how3": "Come back later", "how4": "The tutor targets your old mistakes",
        "mem_on": "🟢 Memory ON · powered by Geniffy", "mem_off": "⚪ Memory OFF",
        "t_logged": "Open mistakes logged", "t_mastered": "Mastered",
        "to_work": "Mistakes to work on:", "from_memory": "🧠 from memory", "new_today": "🆕 today",
        "r_student": "Student", "r_open": "Open", "r_mastered": "Mastered", "r_last": "Last active",
        "r_total": "Mistakes made",
        "t_students": "Students", "t_common": "Most common mistake",
        "t_attention": "Needs attention",
        "t_attention_none": "No student has more than one open mistake. 🎉",
        "t_table": "Class report",
        "t_legend": "❌ ×n = still making this mistake (n times)  ·  ✅ = mastered  ·  — = never made it",
        "t_download": "Download report (CSV, opens in Excel)", "t_ai": "AI summary from Geniffy",
        "t_open_report": "Open a student's full report", "t_pick": "Choose a student",
        "t_empty": "No student data yet - ask your students to practise first!",
        "t_cp_title": "Practice by Class report", "t_cp_empty": "No Practice by Class sets yet (students must type their name and keep memory ON).",
        "t_cp_student": "Student", "t_cp_board": "Board", "t_cp_class": "Class", "t_cp_chapter": "Chapter",
        "t_cp_sets": "Sets done", "t_cp_score": "Correct", "t_cp_acc": "Accuracy", "t_cp_wrong": "Wrong answers",
        "t_cp_last": "Last practised",
        "pill_done": "Mastered",
        "t_refresh_hint": "New practice takes a few seconds to be learned - press the button again to refresh.",
        "t_overview": "Overview (all levels)",
        "t_lock_title": "Teacher login", "t_locked_info": "This section is for teachers only.",
        "t_password": "Teacher password", "t_unlock": "🔓 Unlock",
        "t_wrong_pw": "Wrong password. Please try again.", "t_lock": "🔒 Lock",
        "mot_90": "🌟 Outstanding, {name}! You're a maths star - keep shining!",
        "mot_75": "👏 Great work, {name}! You're doing really well - a little more practice and you'll be perfect.",
        "mot_50": "💪 Good effort, {name}, but you can do better. Read each question carefully and study the solutions.",
        "mot_low": "⚠️ {name}, this needs a lot more work! Too many mistakes - slow down, study the step-by-step "
                   "solutions and practise every day. I know you can do it!",
        "trend_up": "📈 You improved by {d}% since your last session - well done!",
        "trend_down": "📉 Your score dropped by {d}% since last time. Focus, and you'll bounce back!",
        "trend_same": "➡️ About the same as last time - push a little harder to climb higher!",
        "p_sessions": "Sessions", "p_questions": "Questions answered", "p_accuracy": "Accuracy",
        "p_best": "Best session", "p_chart": "Score in each session", "p_overall": "Overall score",
        "p_no_mistakes": "No mistakes on record - brilliant! 🎉", "p_mistakes": "Mistakes and mastery",
        "r_acc": "Accuracy", "right_wrong": "{r} right · {w} wrong",
        "t_remove": "Remove a student", "t_remove_pick": "Choose the student to remove",
        "t_remove_confirm": "I understand this permanently deletes {name}'s memory and report.",
        "t_remove_what": "This deletes ALL of {name}'s saved work: Practice by Class scores and wrong answers, "
                         "Mistake Coach mistakes and badges, and their Geniffy memory. {name} disappears from both reports. "
                         "Only their name, board, class and your reason are kept, in the Removed students list.",
        "t_manage": "Manage students", "t_empty_title": "No report loaded yet",
        "t_empty_hint": "Press the button above to load every student's practice from Geniffy memory.",
        "t_reason": "Reason for removing", "t_reason_ph": "e.g. Left the school / test account / moved to another batch",
        "t_reason_need": "Type the reason first - then you can remove.", "t_removed_list": "Removed students",
        "t_removed_none": "No students removed yet.", "t_r_name": "Student", "t_r_board": "Board", "t_r_class": "Class",
        "t_r_when": "Removed on",
        "t_removed_old": "Students removed before this list was added had no reason saved, so they are not shown here.",
        "t_remove_btn": "🗑️ Remove student", "t_removed": "🗑️ {name} was removed from the class report.",
        "t_remove_help": "Use this for test students or students who have left. It cannot be undone.",
        "tl_open": "Still practising", "tl_done": "Mastered", "tl_hist": "Replaced by correct()",
        "journey": "Mistake journey",
        "footer": "Built for Studio1 Buildathon 2026 · Memory powered by Geniffy",
        "sb_tagline": "Learns from your mistakes", "sb_menu": "Menu", "sb_prefs": "Language & memory",
        "sb_now": "Practising now", "sb_xp": "XP",
        "level": "Level", "choose_level": "Choose your level", "level_done": "Completed",
        "practise_btn": "Practise", "current_btn": "✓ Practising", "to_fix": "{n} to fix",
        "toast_level": "🏆 Level {n} complete! Saved to your memory.",
        "level_complete_msg": "🏆 **Level {n} complete!** +30 XP. Try the next level when you're ready.",
        "switch_hint": "practise in Level {n}",
        "answer_num": "Your answer (numbers only, e.g. 154)",
        "formula": "Formula", "working": "Working", "answer_word": "Answer",
        "ones": "Ones", "tens": "Tens", "hundreds": "Hundreds", "thousands": "Thousands",
        "write": "write", "carry": "carry", "borrow": "borrow 1 ten", "carried": "carried",
        "mul_groups": "**{a} × {b}** means {b} groups of {a}. Look at the times table around it:",
        "div_check": "**{a} ÷ {b} = {c}**, because **{b} × {c} = {a}**. Check with the times table:",
        "step_flip": "**Step 1 · Flip the second fraction:** {c}/{d} becomes **{d}/{c}**.",
        "step_div_mul": "**Step 2 · Multiply:** {a}/{b} × {d}/{c} = **{n}/{m}**.",
        "step_div_simplify": "**Step 3 · Simplify:** {n}/{m} = **{ans}**.",
        "bodmas_card": "Order to follow: **B**rackets → **O**rders → **D**ivision → **M**ultiplication → "
                       "**A**ddition → **S**ubtraction",
        "step_first": "**Step 1 · {what} first:** {expr} = **{val}**",
        "step_next": "**Step 2 · Then:** {expr} = **{val}**",
        "what_mul": "Multiply", "what_div": "Divide", "what_br": "Brackets",
        "levels_col": "Levels done", "levels_stat": "Levels completed",
        "level_strip": "4 levels, from numbers to shapes",
    },
    "bn": {
        "caption": "একটি অঙ্কের টিউটর যে তোমার ভুলগুলো মনে রাখে - আর সেগুলো আর না করতে সাহায্য করে।",
        "student": "ভুল-সংশোধন কোচ", "teacher": "শিক্ষক", "view": "দৃশ্য", "classwise": "শ্রেণি অনুযায়ী অনুশীলন",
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
        "id_mode": "প্রবেশ", "id_existing": "পুরোনো ছাত্র/ছাত্রী", "id_newstu": "নতুন ছাত্র/ছাত্রী",
        "id_need_both": "তোমার নাম আর স্টুডেন্ট আইডি দুটোই লেখো।",
        "id_bad_format": "স্টুডেন্ট আইডি দেখতে এরকম: MM-1234। একবার মিলিয়ে নাও।",
        "id_retry": "আবার চেষ্টা করো", "id_done": "নথিভুক্তি সম্পূর্ণ!",
        "id_why": "শুধু শিক্ষক যাতে যোগাযোগ করতে পারেন, তাই মোবাইল নম্বর আর ঠিকানা নেওয়া হয়। এগুলো শুধু শিক্ষক দেখতে পান, পাসওয়ার্ড-সুরক্ষিত শিক্ষক পাতায়।",
        "reg_name": "পুরো নাম", "reg_mobile": "মোবাইল নম্বর", "reg_address": "ঠিকানা",
        "reg_address_ph": "বাড়ি, পাড়া, শহর", "reg_err_name": "তোমার পুরো নাম লেখো।",
        "reg_err_mobile": "সঠিক ১০ সংখ্যার মোবাইল নম্বর লেখো (৬, ৭, ৮ বা ৯ দিয়ে শুরু)।",
        "reg_err_address": "তোমার ঠিকানা লেখো (অন্তত কয়েকটা শব্দ)।",
        "id_claim_any": "আইডি চালু হওয়ার আগে আমি MistakeMate-এ অনুশীলন করেছি - আমার পুরোনো ইতিহাস রেখে দাও",
        "id_claim_taken": "{name}-এর পুরোনো ইতিহাস আগেই অন্য কেউ রেখেছে, তাই তুমি নতুন করে শুরু করবে।",
        "id_private": "গোপনীয়: মোবাইল নম্বর আর ঠিকানা শুধু এখানেই দেখা যায়।", "id_search": "নাম, আইডি বা মোবাইল দিয়ে খোঁজো",
        "id_title": "ছাত্রছাত্রী লগইন",
        "id_help": "প্রত্যেক ছাত্রছাত্রী একটা ছোট আইডি পায় (যেমন MM-4821), তাই একই নামের দুজনের মেমরি কখনও মিশে যায় না।",
        "id_continue": "এগিয়ে চলো", "id_label": "তোমার স্টুডেন্ট আইডি", "id_open": "আমার পোর্টাল খোলো",
        "id_have": "{name} নামে আগে থেকেই নথিভুক্ত আছে। নিজের পোর্টাল খুলতে তোমার স্টুডেন্ট আইডি লেখো।",
        "id_wrong": "নাম আর স্টুডেন্ট আইডি মিলছে না। দুটোই আবার দেখে লেখো, বা শিক্ষকের কাছ থেকে আইডি জেনে নাও।",
        "id_forgot": "আইডি ভুলে গেছ? শিক্ষক পাতায় (ছাত্রছাত্রী পরিচালনা) শিক্ষক তোমার আইডি দেখতে পান।",
        "id_new_same": "আমি {name} নামের অন্য একজন - আমাকে নতুন আইডি দাও",
        "id_new": "{name} এখানে নতুন। একবার নথিভুক্ত হও, তুমি নিজের স্টুডেন্ট আইডি পাবে।",
        "id_claim": "আইডি চালু হওয়ার আগে আমি {name} নামে অনুশীলন করেছি - আমার পুরোনো ইতিহাস নতুন আইডিতে রেখে দাও",
        "id_register": "নথিভুক্ত হও, আইডি নাও", "id_switch": "অন্য ছাত্র/ছাত্রী",
        "id_down": "দুঃখিত, এই মুহূর্তে ছাত্রছাত্রীদের তালিকা খোলা গেল না। এক মিনিট পরে আবার চেষ্টা করো চাপো, অথবা এখন সংরক্ষণ ছাড়াই অনুশীলন করো।",
        "prob_title": "সাম্প্রতিক মেমরি সমস্যা",
        "prob_help": "এই সার্ভারে ছাত্রছাত্রীদের লগইন বা রেজিস্ট্রেশনের সময় কী ভুল হয়েছে (নাম ও নম্বর লুকানো)। Manage app > Logs-এও আছে।",
        "id_offline": "সংরক্ষণ ছাড়াই অনুশীলন করো", "id_your": "তোমার স্টুডেন্ট আইডি",
        "id_write": "এটা লিখে রাখো! প্রতিবার ঢোকার সময় লাগবে (শিক্ষকও দেখতে পান)।",
        "id_ok": "লিখে রেখেছি", "id_old": "পুরোনো অ্যাকাউন্ট", "id_nosave": "সংরক্ষিত নয়",
        "id_mem_off": "মেমরি বন্ধ, তাই আইডি লাগবে না - কিছুই সংরক্ষিত হবে না।",
        "id_list": "স্টুডেন্ট আইডি", "id_list_none": "এখনও কেউ নথিভুক্ত হয়নি।",
        "id_c_name": "নাম", "id_c_id": "স্টুডেন্ট আইডি", "id_c_key": "রিপোর্টে যেভাবে দেখায়", "id_c_when": "নথিভুক্তির তারিখ",
        "progress_hint": "কার অগ্রগতি দেখতে চাও?", "load_progress": "অগ্রগতি দেখাও",
        "open_label": "অনুশীলন চলছে", "mastered_label": "আয়ত্ত হয়েছে",
        "first_seen": "প্রথম দেখা", "times": "কতবার হয়েছে", "mastered_on": "আয়ত্ত হয়েছে",
        "timeline": "মেমরির টাইমলাইন (সরাসরি Geniffy থেকে)",
        "no_progress": "এখনও কোনো ভুলের রেকর্ড নেই - সেশন শুরু করে অনুশীলন করো!",
        "col_date": "তারিখ", "col_mistake": "ভুল", "col_status": "অবস্থা",
        "col_memory": "Geniffy যা মনে রেখেছে", "history": "পুরোনো (বদলানো হয়েছে)",
        "m_right": "ঠিক", "m_wrong": "ভুল", "m_open": "চলতি ভুল", "m_mastered": "আয়ত্ত",
        "loading_progress": "মেমরির টাইমলাইন পড়া হচ্ছে...",
        "xp": "XP", "fire": "পরপর ঠিক",
        "toast_saved": "💾 {name}-এর মেমরিতে সেভ হলো: {m}",
        "toast_recalled": "🧠 Geniffy {name}-এর {n}টি আগের ভুল মনে রেখেছে",
        "toast_fresh": "🧠 নতুন ছাত্র/ছাত্রী - {name}-এর জন্য মেমরি তৈরি হলো",
        "toast_mastered": "🏅 ব্যাজ পেয়েছ: {b}! correct() দিয়ে মেমরি আপডেট হলো",
        "solution": "ধাপে ধাপে সমাধান দেখো",
        "step_lcm": "**ধাপ ১ · সাধারণ হর:** {b} আর {d}-এর ল.সা.গু. হলো **{L}**।",
        "step_convert": "**ধাপ ২ · দুটো ভগ্নাংশ রূপান্তর:** {a}/{b} = **{x}/{L}** আর {c}/{d} = **{y}/{L}**।",
        "step_combine": "**ধাপ ৩ · শুধু লবগুলো {verb} করো:** {x} {op} {y} = **{z}**, তাই হলো **{z}/{L}**।",
        "verb_add": "যোগ", "verb_sub": "বিয়োগ",
        "step_simplify": "**ধাপ ৪ · সরল করো:** {z}/{L} = **{ans}**।",
        "step_mul1": "**ধাপ ১ · লব × লব:** {a} × {c} = **{n}**।",
        "step_mul2": "**ধাপ ২ · হর × হর:** {b} × {d} = **{m}**।",
        "step_mul3": "**ধাপ ৩ · সরল করো:** {n}/{m} = **{ans}**।",
        "bar_answer": "উত্তর", "bar_yours": "তোমার উত্তর", "bar_correct": "সঠিক",
        "badges": "আমার ব্যাজ", "no_badges": "প্রথম ব্যাজ পেতে একটা ভুল আয়ত্ত করো!",
        "feat1_t": "ভুলের কারণ ধরে",
        "feat1_d": "শুধু ঠিক বা ভুল নয় - তোমার উত্তর কেন ভুল, তা বের করে।",
        "feat2_t": "Geniffy দিয়ে মনে রাখে",
        "feat2_d": "প্রতিটি ভুল তোমার নিজের মেমরিতে সেভ হয়, আর পরের বার মনে পড়ে।",
        "feat3_t": "আয়ত্ত হলে ভুল বিদায়",
        "feat3_d": "পরপর দু'বার ঠিক করলে ভুলটি বিদায় নেয় - সঙ্গে একটা ব্যাজ।",
        "how": "কীভাবে কাজ করে",
        "how1": "নাম লেখো", "how2": "ভগ্নাংশ অনুশীলন করো",
        "how3": "পরে আবার এসো", "how4": "টিউটর তোমার পুরোনো ভুল ধরে অনুশীলন করায়",
        "mem_on": "🟢 মেমরি চালু · Geniffy চালিত", "mem_off": "⚪ মেমরি বন্ধ",
        "t_logged": "চলতি ভুলের রেকর্ড", "t_mastered": "আয়ত্ত",
        "to_work": "যে ভুলগুলো ঠিক করতে হবে:", "from_memory": "🧠 মেমরি থেকে", "new_today": "🆕 আজকের",
        "r_student": "ছাত্র/ছাত্রী", "r_open": "চলতি", "r_mastered": "আয়ত্ত", "r_last": "শেষ অনুশীলন",
        "r_total": "মোট ভুল",
        "t_students": "ছাত্রছাত্রী", "t_common": "সবচেয়ে বেশি হওয়া ভুল",
        "t_attention": "বিশেষ নজর দরকার",
        "t_attention_none": "কারও একাধিক চলতি ভুল নেই। 🎉",
        "t_table": "ক্লাসের রিপোর্ট",
        "t_legend": "❌ ×n = এই ভুল এখনও হচ্ছে (n বার)  ·  ✅ = আয়ত্ত  ·  — = কখনও হয়নি",
        "t_download": "রিপোর্ট ডাউনলোড (CSV, Excel-এ খোলে)", "t_ai": "Geniffy-র AI সারাংশ",
        "t_open_report": "কোনো ছাত্র/ছাত্রীর পুরো রিপোর্ট দেখো", "t_pick": "ছাত্র/ছাত্রী বেছে নাও",
        "t_empty": "এখনও কোনো তথ্য নেই - আগে ছাত্রছাত্রীদের অনুশীলন করতে বলো!",
        "t_cp_title": "শ্রেণি অনুযায়ী অনুশীলনের রিপোর্ট", "t_cp_empty": "এখনও কোনো শ্রেণি-অনুশীলন সেট নেই (ছাত্রছাত্রীদের নাম লিখতে হবে এবং মেমরি চালু রাখতে হবে)।",
        "t_cp_student": "ছাত্র/ছাত্রী", "t_cp_board": "বোর্ড", "t_cp_class": "শ্রেণি", "t_cp_chapter": "অধ্যায়",
        "t_cp_sets": "সেট", "t_cp_score": "ঠিক", "t_cp_acc": "নির্ভুলতা", "t_cp_wrong": "ভুল উত্তর",
        "t_cp_last": "শেষ অনুশীলন",
        "pill_done": "আয়ত্ত",
        "t_refresh_hint": "নতুন অনুশীলন শিখতে কয়েক সেকেন্ড লাগে - রিফ্রেশ করতে বোতামটা আবার চাপো।",
        "t_overview": "সার্বিক (সব লেভেল)",
        "t_lock_title": "শিক্ষক লগইন", "t_locked_info": "এই অংশটি শুধু শিক্ষকদের জন্য।",
        "t_password": "শিক্ষকের পাসওয়ার্ড", "t_unlock": "🔓 খোলো",
        "t_wrong_pw": "ভুল পাসওয়ার্ড। আবার চেষ্টা করো।", "t_lock": "🔒 বন্ধ করো",
        "mot_90": "🌟 অসাধারণ, {name}! তুমি অঙ্কের তারকা - এভাবেই এগিয়ে চলো!",
        "mot_75": "👏 খুব ভালো, {name}! তুমি দারুণ করছ - আর একটু অনুশীলন করলেই একদম নিখুঁত হবে।",
        "mot_50": "💪 ভালো চেষ্টা, {name}, কিন্তু তুমি আরও ভালো পারো। প্রতিটি প্রশ্ন মন দিয়ে পড়ো আর সমাধানগুলো দেখো।",
        "mot_low": "⚠️ {name}, আরও অনেক অনুশীলন দরকার! ভুল খুব বেশি হচ্ছে - ধীরে করো, ধাপে ধাপে সমাধানগুলো "
                   "পড়ো আর রোজ অনুশীলন করো। আমি জানি তুমি পারবে!",
        "trend_up": "📈 আগের সেশনের চেয়ে {d}% উন্নতি করেছ - শাবাশ!",
        "trend_down": "📉 গতবারের চেয়ে {d}% কমে গেছে। মন দাও, আবার উঠে দাঁড়াবে!",
        "trend_same": "➡️ গতবারের মতোই - আরও উপরে উঠতে একটু বেশি চেষ্টা করো!",
        "p_sessions": "সেশন", "p_questions": "উত্তর দেওয়া প্রশ্ন", "p_accuracy": "সঠিকতা",
        "p_best": "সেরা সেশন", "p_chart": "প্রতিটি সেশনের স্কোর", "p_overall": "মোট স্কোর",
        "p_no_mistakes": "কোনো ভুলের রেকর্ড নেই - দারুণ! 🎉", "p_mistakes": "ভুল আর আয়ত্ত",
        "r_acc": "সঠিকতা", "right_wrong": "{r}টি ঠিক · {w}টি ভুল",
        "t_remove": "ছাত্র/ছাত্রী মুছে ফেলো", "t_remove_pick": "কাকে মুছবে বেছে নাও",
        "t_remove_confirm": "আমি বুঝেছি: এতে {name}-এর মেমরি আর রিপোর্ট চিরতরে মুছে যাবে।",
        "t_remove_what": "এতে {name}-এর সব কাজ মুছে যাবে: শ্রেণি অনুযায়ী অনুশীলনের স্কোর ও ভুল উত্তর, ভুল-সংশোধন কোচের ভুল ও ব্যাজ, "
                         "আর Geniffy মেমরি। {name} দুটো রিপোর্ট থেকেই সরে যাবে। শুধু নাম, বোর্ড, শ্রেণি আর তোমার কারণ "
                         "“মুছে ফেলা ছাত্রছাত্রী” তালিকায় থাকবে।",
        "t_manage": "ছাত্রছাত্রী পরিচালনা", "t_empty_title": "এখনও রিপোর্ট লোড হয়নি",
        "t_empty_hint": "উপরের বোতাম টিপে Geniffy মেমরি থেকে সব ছাত্রছাত্রীর অনুশীলন লোড করো।",
        "t_reason": "মুছে ফেলার কারণ", "t_reason_ph": "যেমন: স্কুল ছেড়ে দিয়েছে / টেস্ট অ্যাকাউন্ট / অন্য ব্যাচে গেছে",
        "t_reason_need": "আগে কারণ লেখো - তারপর মুছতে পারবে।", "t_removed_list": "মুছে ফেলা ছাত্রছাত্রী",
        "t_removed_none": "এখনও কাউকে মোছা হয়নি।", "t_r_name": "ছাত্র/ছাত্রী", "t_r_board": "বোর্ড", "t_r_class": "শ্রেণি",
        "t_r_when": "মোছার তারিখ",
        "t_removed_old": "এই তালিকা যোগ হওয়ার আগে যাদের মোছা হয়েছিল, তাদের কারণ সংরক্ষিত নেই, তাই তারা এখানে নেই।",
        "t_remove_btn": "🗑️ মুছে ফেলো", "t_removed": "🗑️ {name}-কে ক্লাস রিপোর্ট থেকে মুছে ফেলা হয়েছে।",
        "t_remove_help": "টেস্ট বা চলে যাওয়া ছাত্রছাত্রীদের জন্য। এটা আর ফেরানো যাবে না।",
        "tl_open": "অনুশীলন চলছে", "tl_done": "আয়ত্ত", "tl_hist": "correct() দিয়ে বদলানো",
        "journey": "ভুলের যাত্রা",
        "footer": "Studio1 Buildathon 2026-এর জন্য তৈরি · মেমরি: Geniffy",
        "sb_tagline": "তোমার ভুল থেকে শেখে", "sb_menu": "মেনু", "sb_prefs": "ভাষা ও মেমরি",
        "sb_now": "এখন অনুশীলন করছে", "sb_xp": "XP",
        "level": "লেভেল", "choose_level": "তোমার লেভেল বেছে নাও", "level_done": "শেষ",
        "practise_btn": "অনুশীলন", "current_btn": "✓ চলছে", "to_fix": "{n}টি ঠিক করতে হবে",
        "toast_level": "🏆 লেভেল {n} শেষ! তোমার মেমরিতে সেভ হলো।",
        "level_complete_msg": "🏆 **লেভেল {n} শেষ!** +30 XP। তৈরি হলে পরের লেভেলে যাও।",
        "switch_hint": "লেভেল {n}-এ অনুশীলন",
        "answer_num": "তোমার উত্তর (শুধু সংখ্যা, যেমন 154)",
        "formula": "সূত্র", "working": "হিসাব", "answer_word": "উত্তর",
        "ones": "একক", "tens": "দশক", "hundreds": "শতক", "thousands": "হাজার",
        "write": "লেখো", "carry": "হাতে", "borrow": "১ দশক ধার নাও", "carried": "হাতের",
        "mul_groups": "**{a} × {b}** মানে {a}-কে {b} বার নেওয়া। আশেপাশের নামতাটা দেখো:",
        "div_check": "**{a} ÷ {b} = {c}**, কারণ **{b} × {c} = {a}**। নামতা দিয়ে মিলিয়ে দেখো:",
        "step_flip": "**ধাপ ১ · দ্বিতীয় ভগ্নাংশটি উল্টাও:** {c}/{d} হয়ে যায় **{d}/{c}**।",
        "step_div_mul": "**ধাপ ২ · গুণ করো:** {a}/{b} × {d}/{c} = **{n}/{m}**।",
        "step_div_simplify": "**ধাপ ৩ · সরল করো:** {n}/{m} = **{ans}**।",
        "bodmas_card": "এই ক্রমে করো: **B** বন্ধনী → **O** ঘাত → **D** ভাগ → **M** গুণ → **A** যোগ → **S** বিয়োগ",
        "step_first": "**ধাপ ১ · আগে {what}:** {expr} = **{val}**",
        "step_next": "**ধাপ ২ · তারপর:** {expr} = **{val}**",
        "what_mul": "গুণ", "what_div": "ভাগ", "what_br": "বন্ধনী",
        "levels_col": "শেষ করা লেভেল", "levels_stat": "শেষ করা লেভেল",
        "level_strip": "৪টি লেভেল, সংখ্যা থেকে আকার পর্যন্ত",
    },
}


def lang():
    return st.session_state.get("lang", "en")


def t(key, **kw):
    return T[lang()][key].format(**kw)


def mname(code):
    return MISCONCEPTIONS[code][lang()]

def short(code):
    return SHORT[code][0 if lang() == "en" else 1]


def badge_text(code):
    icon, en, bn = BADGES[code]
    return f"{icon} {en if lang() == 'en' else bn}"

# ---------------------------------------------------------------------------
# Geniffy helpers
# ---------------------------------------------------------------------------

@st.cache_resource
def get_client():
    return Geniffy()


def space_id_for(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return f"student_{slug or 'anon'}"


def save_memory(mem, text, code=None, external_id=None, **extra_labels):
    """Save one memory. Tries with labels first; falls back to plain text.
    With an external_id, saving again updates the same note instead of adding a new one."""
    kw = {"external_id": external_id} if external_id else {}
    labels = {**({"misconception": code} if code else {}), **extra_labels}
    if labels:
        try:
            return mem.memories.add(text, labels=labels, **kw)
        except Exception:
            pass
    try:
        return mem.memories.add(text, **kw)
    except TypeError:
        return mem.memories.add(text)


def forget_student(name, batch_ids, board="-", cls="-", reason=""):
    """Teacher's "Remove student": erase the student's own memory space and their notes in the
    batch space, and leave a "removed" note so any note that was missed stays hidden."""
    client = get_client()
    space = space_id_for(name)
    erased = False
    for attempt in (lambda: client.forget_space(space),                # documented: forget_space(...)
                    lambda: client.space(space).forget_space(),
                    lambda: client.forget_space(space=space)):
        try:
            attempt()
            erased = True
            break
        except Exception:
            continue
    if not erased:   # fall back to deleting the student's memories one by one
        mem = client.space(space)
        for query in ("maths misconception mistake student answered", "practice session score",
                      "level progress completed level", "mastered",
                      "class practice mistake board class chapter", "class practice set score chapter"):
            for m in mem.search(query, limit=SEARCH_LIMIT):
                try:
                    mem.memories.delete(m.id)
                except Exception:
                    pass
    batch = client.space(BATCH_SPACE)
    for mid in batch_ids:
        try:
            _drop(batch, mid)
        except Exception:
            pass
    save_memory(batch, f"[{name}] [session] [removed] On {date.today().isoformat()}, student {name} was "
                       f"removed by the teacher. || name={name} || board={board} || class={cls} || reason={reason} ||",
                student=name, event="removed", board=board, cls=cls, reason=reason)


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
    results = mem.search("maths misconception mistake student answered", limit=SEARCH_LIMIT)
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
    save_memory(batch, f"[{student}] [{code}] [mastered] On {today}, student {student} MASTERED the "
                       f"fractions misconception: {name_en}.", code, student=student, event="mastered")
    return corrected

IST = timezone(timedelta(hours=5, minutes=30))


def nice_time(ts):
    """'2026-12-14T14:28:23+00:00' -> '14 Dec 2026, 07:58 PM' in India time (the cloud server runs on UTC)."""
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo:
            dt = dt.astimezone(IST)
        return dt.strftime("%d %b %Y, %I:%M %p")
    except (ValueError, TypeError):
        return str(ts)[:10] or "-"


def student_progress(mem):
    """Every memory about a misconception - current AND replaced - for the progress page."""
    rows = []
    for m in mem.search("maths misconception mistake mastered student answered", limit=SEARCH_LIMIT):
        code = code_of(m)
        if not code:
            continue
        text = getattr(m, "text", "") or ""
        ts = str(getattr(m, "said_at", None) or getattr(m, "learned_at", None) or "")
        source = getattr(m, "source", None)
        rows.append({"code": code, "ts": ts, "date": ts[:10], "text": text,
                     "sid": getattr(source, "id", None) or getattr(m, "id", None),
                     "status": getattr(m, "status", "current"),
                     "mastered": "mastered" in text.lower()})
    rows.sort(key=lambda r: r["ts"], reverse=True)
    return rows


SCORE_RE = re.compile(r"right=(\d+) wrong=(\d+)")                  # at the start of every score note
SCORE_RE_OLD = re.compile(r"(\d+) correct(?: answers?)? and (\d+) wrong")


def parse_score(source, text):
    """(right, wrong) from a score note: labels first, then the note's title/text."""
    found = []
    labels = getattr(source, "labels", None) or {}
    if isinstance(labels, dict) and str(labels.get("right", "")).isdigit() and str(labels.get("wrong", "")).isdigit():
        found.append((int(labels["right"]), int(labels["wrong"])))
    for blob in (getattr(source, "title", "") or "", text):
        for rx in (SCORE_RE, SCORE_RE_OLD):
            m = rx.search(blob)
            if m:
                found.append((int(m.group(1)), int(m.group(2))))
    # a session's score only grows, so the biggest total is the newest version of the note
    return max(found, key=sum) if found else None


def session_scores(mem):
    """One entry per practice session (correct, wrong, time), read back from the student's memory."""
    best = {}
    for query in ("practice session score right wrong", "score right= wrong= questions answered"):
        for m in mem.search(query, limit=SEARCH_LIMIT):
            source = getattr(m, "source", None)
            sid = getattr(source, "id", None) or getattr(m, "id", None)
            sc = parse_score(source, getattr(m, "text", "") or "")
            if not sc:
                continue
            right, wrong = sc
            if sid not in best or right + wrong >= best[sid]["right"] + best[sid]["wrong"]:
                best[sid] = {"right": right, "wrong": wrong, "ts": ts_of(m), "sid": sid}
    return sorted(best.values(), key=lambda x: x["ts"])


def parse_ts(ts):
    """ISO time string -> aware datetime (or None)."""
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.astimezone()
    except (ValueError, TypeError):
        return None


def ts_of(m):
    return str(getattr(m, "said_at", None) or getattr(m, "learned_at", None) or "")


# ---------------------------------------------------------------------------
# Student IDs: one short ID per student (MM-1234), so two students with the same name never share memory.
# A registered student's memory key is "Name (MM-1234)"; it names their Geniffy space and tags their batch notes.
# A student from before IDs can claim their old name-only history: their key stays the plain name.
# The registry lives in the batch space as "registered" notes (labels + a "|| key=value ||" text backup).
# ---------------------------------------------------------------------------
@st.cache_resource
def _registry_cache():
    return {}                 # this server's cache: ID -> entry (Geniffy keeps the lasting copy); survives reruns


_REG = _registry_cache()


REG_SPACE = "mm_student_registry"   # private space: IDs + contact details. Never asked by the AI summary.


def norm_id(raw):
    m = re.match(r"^MM-?(\d{4,6})$", re.sub(r"\s+", "", raw or ""), re.I)
    return f"MM-{m.group(1)}" if m else None


def norm_mobile(raw):
    """A 10-digit Indian mobile number (starts with 6-9); +91 / 91 / 0 in front is allowed. None if not valid."""
    d = re.sub(r"[\s\-()]", "", raw or "")
    if d.startswith("+91"):
        d = d[3:]
    elif len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return d if re.fullmatch(r"[6-9]\d{9}", d) else None


def _clean(v):
    return " ".join(str(v or "").replace("|", "/").split())


def _problems():
    return _problem_log()


@st.cache_resource
def _problem_log():
    return []                 # recent Geniffy problems on this server, for the Teacher page (no private details)


def log_problem(where, err, *private):
    """Write the real reason to the app log (Manage app > Logs on Streamlit Cloud) and keep it for the Teacher page.
    Names, mobile numbers and addresses are blanked out first."""
    msg = f"{type(err).__name__}: {err}"
    for p in private:
        if p:
            msg = msg.replace(str(p), "<hidden>")
    msg = re.sub(r"\d{6,}", "<number>", msg)[:300]
    stamp = datetime.now(timezone.utc).isoformat()
    print(f"[MistakeMate] {where} failed - {msg}", file=sys.stderr, flush=True)
    log = _problems()
    log.append({"ts": stamp, "where": where, "msg": msg})
    del log[:-20]


def _fields_from(labels, blob):
    labels = labels if isinstance(labels, dict) else {}

    def part(key, lab):
        v = labels.get(lab)
        if v:
            return str(v).strip()
        hit = re.search(rf"\|\| {key}=(.*?) \|\|", blob or "")
        return hit.group(1).strip() if hit else ""
    return {"id": norm_id(part("id", "sid")), "name": part("name", "reg_name"), "key": part("key", "student"),
            "mobile": part("mobile", "mobile"), "address": part("address", "address")}


def _reg_entry(m):
    """A registration read from a search result (older Geniffy clients without sources)."""
    source = getattr(m, "source", None)
    labels = getattr(source, "labels", None) or {}
    blob = f'{getattr(source, "title", "") or ""} {getattr(m, "text", "") or ""}'
    if (labels.get("event") if isinstance(labels, dict) else None) != "registered" and "[registry]" not in blob:
        return None
    e = _fields_from(labels, blob)
    if not (e["id"] and e["name"] and e["key"]):
        return None
    return dict(e, ts=ts_of(m), mids={getattr(m, "id", None)} - {None}, srcs=set())


def _src_entry(reg, s):
    """A registration read from a saved source: its labels, or its exact saved words if labels are missing."""
    labels = getattr(s, "labels", None) or {}
    e = _fields_from(labels, "")
    if not (e["id"] and e["name"] and e["key"]):
        title = getattr(s, "title", "") or ""
        if labels.get("event") not in (None, "", "registered") or (labels and "[registry]" not in title):
            return None
        try:
            e = _fields_from(labels, reg.sources.text(s.id))
        except Exception as err:
            log_problem("reading a registration", err)
            return None
        if not (e["id"] and e["name"] and e["key"]):
            return None
    return dict(e, ts=str(getattr(s, "added_at", "") or ""), mids=set(), srcs={s.id})


def _add_entries(found):
    for e in found:
        old = _REG.get(e["id"])
        if old:
            old["mids"] = set(old.get("mids", ())) | e["mids"]
            old["srcs"] = set(old.get("srcs", ())) | e["srcs"]
            for k in ("mobile", "address"):
                old[k] = old.get(k) or e[k]
        else:
            _REG[e["id"]] = e


def load_registry(force=False, extra_query=None):
    """Registered students (ID -> entry). Read from Geniffy at most every 30 seconds unless forced.
    Reads the saved notes themselves (sources), so a student who registered a second ago is found and there is
    no 50-result limit. Falls back to search on a Geniffy client without sources."""
    if force or extra_query or time.time() - st.session_state.get("_reg_at", 0) > 30:
        reg = get_client().space(REG_SPACE)
        if hasattr(reg, "sources"):
            cursor = 0
            for _ in range(50):                       # up to 5,000 students
                page = reg.sources.list(limit=100, cursor=cursor)
                known = {s for e in _REG.values() for s in e.get("srcs", ())}
                _add_entries(e for s in page.sources
                             if getattr(s, "id", None) not in known and (e := _src_entry(reg, s)))
                cursor = getattr(page, "next", None)
                if cursor is None:
                    break
        else:
            queries = ["[registry] student registered with a student ID", "student registered name id mobile address"]
            if extra_query:
                queries.insert(0, extra_query)
            for query in queries:
                _add_entries(e for m in reg.search(query, limit=SEARCH_LIMIT) if (e := _reg_entry(m)))
        st.session_state._reg_at = time.time()
    return _REG


def find_student(name, sid):
    """The registered student with this ID, only if the name matches too."""
    e = _REG.get(sid)
    if not e:
        e = load_registry(force=True).get(sid)
    return e if e and e["name"].lower() == name.lower() else None


def register_student(name, mobile, address, claim_old=False):
    """Give a new, unused ID and save it with the contact details in the private registry space."""
    reg_space = get_client().space(REG_SPACE)
    reg = load_registry(force=True)
    for _ in range(40):
        sid = f"MM-{secrets.randbelow(9000) + 1000}"
        if sid not in reg:
            break
    else:
        raise RuntimeError("no free student ID")
    name, address = _clean(name), _clean(address)
    key = name if claim_old else f"{name} ({sid})"
    text = (f"[registry] [{key}] Student registered with a student ID. || name={name} || id={sid} || "
            f"key={key} || mobile={mobile} || address={address} ||")
    labels = {"event": "registered", "student": key, "sid": sid, "reg_name": name, "mobile": mobile, "address": address}
    try:
        src = reg_space.memories.add(text, labels=labels, external_id=f"mm-reg-{sid}")
    except Exception as err:            # labels or external_id refused: the saved words still hold everything
        log_problem("saving a registration with labels", err, name, mobile, address)
        src = reg_space.memories.add(text)
    entry = {"id": sid, "name": name, "key": key, "ts": datetime.now().astimezone().isoformat(),
             "mobile": mobile, "address": address, "mids": set(), "srcs": {getattr(src, "id", None)} - {None}}
    _REG[sid] = entry
    return entry


def _drop(space, ident):
    """Delete a saved note by its source id (text) or one memory by its memory id (number)."""
    if isinstance(ident, int) or str(ident).isdigit():
        space.memories.delete(int(ident))
    elif hasattr(space, "sources"):
        space.sources.delete(str(ident))


def forget_registration(key):
    """Removing a student also deletes their registration (ID, mobile, address)."""
    try:
        reg_space = get_client().space(REG_SPACE)
        load_registry(force=True, extra_query=f"[registry] [{key}]")
        for sid, e in list(_REG.items()):
            if e["key"].lower() == key.lower():
                for ident in set(e.get("srcs", ())) | set(e.get("mids", ())):
                    try:
                        _drop(reg_space, ident)
                    except Exception as err:
                        log_problem("deleting a registration", err, e["name"], e.get("mobile"), e.get("address"))
                if hasattr(reg_space, "sources"):
                    try:
                        reg_space.sources.delete(external_id=f"mm-reg-{sid}")
                    except Exception:
                        pass
                _REG.pop(sid, None)
    except Exception as err:
        log_problem("removing a registration", err, key)


def display_name(key):
    return re.sub(r"\s*\(MM-\d{4,6}\)$", "", key or "")


def signed_in():
    return st.session_state.get("me")


def saving_on():
    """Memory is used only when it is switched on and the student is not in practise-without-saving mode."""
    me = signed_in()
    return bool(memory_on and not (me and me.get("offline")))


def sign_out():
    for k in ("me", "login", "student", "progress_for"):
        st.session_state.pop(k, None)


def _public(e):
    """What the student session keeps: never the mobile number or address."""
    return {k: e[k] for k in ("id", "name", "key") if k in e}


def student_login(prefix):
    """The sign-in portal (New student / Existing student) used by every student page.
    Returns the student's memory key, or None while nobody is signed in."""
    me = signed_in()
    if me:
        tag = me.get("id") or (t("id_nosave") if me.get("offline") else t("id_old"))
        c_who, c_sw = st.columns([4, 1], vertical_alignment="center")
        c_who.markdown(f'<div class="who-chip"><span class="avatar">{html.escape(initials(me["name"]))}</span>'
                       f'<b>{html.escape(me["name"])}</b><span class="sid">{html.escape(tag)}</span></div>',
                       unsafe_allow_html=True)
        c_sw.button(t("id_switch"), key=f"{prefix}_switch", on_click=sign_out, width="stretch")
        if me.get("new"):
            st.markdown(f'<div class="newid"><div class="l">{t("id_done")}</div><div class="l">{t("id_your")}</div>'
                        f'<div class="v">{html.escape(me["id"])}</div><div class="w">{t("id_write")}</div></div>',
                        unsafe_allow_html=True)
            if st.button(t("id_ok"), key=f"{prefix}_idok"):
                me["new"] = False
                st.rerun()
        return me["key"]

    lg = st.session_state.setdefault("login", {})
    with st.container(border=True, key=f"{prefix}_loginbox"):
        st.markdown(f'<div class="login-h">{t("id_title")}</div>', unsafe_allow_html=True)
        if not memory_on:      # nothing is saved, so no ID is needed
            st.caption(t("id_mem_off"))
            c_n, c_b = st.columns([3, 1], vertical_alignment="bottom")
            typed = " ".join(c_n.text_input(t("name"), key=f"{prefix}_off_name", placeholder=t("name_ph")).split())
            if c_b.button(t("id_continue"), type="primary", disabled=not typed, key=f"{prefix}_off_go", width="stretch"):
                st.session_state.me = {"key": typed, "name": typed, "id": None, "offline": True}
                st.rerun()
            return None
        if lg.get("down"):
            st.warning(t("id_down"))
            c_n, c_b = st.columns([3, 1], vertical_alignment="bottom")
            typed = " ".join(c_n.text_input(t("name"), key=f"{prefix}_down_name", placeholder=t("name_ph")).split())
            if c_b.button(t("id_offline"), disabled=not typed, key=f"{prefix}_offline", width="stretch"):
                st.session_state.me = {"key": typed, "name": typed, "id": None, "offline": True}
                st.session_state.login = {}
                st.rerun()
            if st.button(t("id_retry"), key=f"{prefix}_retry"):
                lg.pop("down", None)
                st.rerun()
            return None

        mode = st.segmented_control(t("id_mode"), ["existing", "new"], key=f"{prefix}_loginmode", default="existing",
                                    format_func=lambda m: t("id_existing") if m == "existing" else t("id_newstu"),
                                    label_visibility="collapsed") or "existing"
        if mode == "existing":
            st.caption(t("id_help"))
            with st.form(f"{prefix}_existing_form", border=False):
                c_n, c_i = st.columns(2)
                name = " ".join(c_n.text_input(t("name"), placeholder=t("name_ph")).split())
                raw = c_i.text_input(t("id_label"), placeholder="MM-1234")
                go = st.form_submit_button(t("id_open"), type="primary", width="stretch")
            if go:
                sid = norm_id(raw)
                if not name or not raw.strip():
                    st.error(t("id_need_both"))
                elif not sid:
                    st.error(t("id_bad_format"))
                else:
                    try:
                        e = find_student(name, sid)
                    except Exception as err:
                        log_problem("student sign-in", err, name)
                        lg["down"] = True
                        st.rerun()
                    if e:
                        st.session_state.me = _public(e)
                        st.session_state.login = {}
                        st.rerun()
                    st.error(t("id_wrong"))
            st.caption(t("id_forgot"))
        else:
            st.caption(t("id_why"))
            with st.form(f"{prefix}_new_form", border=False):
                name = " ".join(st.text_input(t("reg_name"), placeholder=t("name_ph"), max_chars=60).split())
                c_m, c_a = st.columns([1, 2])
                mobile_raw = c_m.text_input(t("reg_mobile"), placeholder="98xxxxxxxx", max_chars=16)
                address = c_a.text_input(t("reg_address"), placeholder=t("reg_address_ph"), max_chars=200)
                claim = st.checkbox(t("id_claim_any"))
                sent = st.form_submit_button(t("id_register"), type="primary", width="stretch")
            if sent:
                mobile = norm_mobile(mobile_raw)
                problems = []
                if len(name) < 2:
                    problems.append(t("reg_err_name"))
                if not mobile:
                    problems.append(t("reg_err_mobile"))
                if len(_clean(address)) < 5:
                    problems.append(t("reg_err_address"))
                if problems:
                    for p in problems:
                        st.error(p)
                else:
                    try:
                        load_registry(force=True, extra_query=f"[registry] [{name}]")
                        if claim and any(e["key"].lower() == name.lower() for e in _REG.values()):
                            claim = False          # someone already kept the old history for this name
                            toast(t("id_claim_taken", name=name))
                        e = register_student(name, mobile, address, claim)
                    except Exception as err:
                        log_problem("student registration", err, name, mobile, address, mobile_raw)
                        lg["down"] = True
                        st.rerun()
                    st.session_state.me = dict(_public(e), new=True)
                    st.session_state.login = {}
                    st.rerun()
    return None


def show_registry(reg):
    """Teacher only (password page): every registered student with ID and contact details."""
    st.subheader(f"{t('id_list')} ({len(reg)})")
    st.caption(t("id_private"))
    if not reg:
        st.caption(t("id_list_none"))
        return
    q = st.text_input(t("id_search"), key="reg_search", placeholder="🔍").strip().lower()
    rows = sorted(reg.values(), key=lambda e: (e["name"].lower(), e["id"]))
    rows = [e for e in rows if not q or q in e["name"].lower() or q in e["id"].lower() or q in (e.get("mobile") or "")]
    head = "".join(f"<th>{h}</th>" for h in (t("id_c_name"), t("id_c_id"), t("reg_mobile"), t("reg_address"),
                                              t("id_c_key"), t("id_c_when")))
    body = "".join(f'<tr><td><b>{html.escape(e["name"])}</b></td><td><span class="sidpill">{html.escape(e["id"])}</span></td>'
                   f'<td>{html.escape(e.get("mobile") or "-")}</td><td>{html.escape(e.get("address") or "-")}</td>'
                   f'<td>{html.escape(e["key"])}</td><td class="tr-muted">{html.escape(nice_time(e["ts"]))}</td></tr>'
                   for e in rows)
    st.markdown(f'<div class="tr-wrap"><table class="tr-t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>',
                unsafe_allow_html=True)


def batch_records(batch):
    """Read the batch space into clean records: one per saved note (student, event, mistake, time),
    each with the ids of its memories so a teacher can delete a student's notes."""
    # Several searches, merged, so no student is missed (search returns the best matches per query)
    results = []
    for query in ("student started a practice session", "student answered misconception mistake",
                  "student mastered misconception", "student completed level",
                  "practice session score right wrong", "student removed by the teacher",
                  "class-practice mistake board class chapter question", "class-practice score class practice set",
                  "teacher removed student reason board class"):
        results += batch.search(query, limit=SEARCH_LIMIT)
    groups = {}                                   # one group per saved note (source)
    for m in results:
        source = getattr(m, "source", None)
        sid = getattr(source, "id", None) or getattr(m, "id", None)
        g = groups.setdefault(sid, {"mems": [], "ids": set()})
        if getattr(m, "id", None) is not None and m.id in g["ids"]:
            continue                              # the same memory found by two searches - keep it once
        g["mems"].append(m)
        if getattr(m, "id", None) is not None:
            g["ids"].add(m.id)

    records = []
    for sid, g in groups.items():
        m = g["mems"][0]
        source = getattr(m, "source", None)
        title = getattr(source, "title", "") or ""
        texts = " ".join(getattr(x, "text", "") or "" for x in g["mems"])
        labels = getattr(source, "labels", None) or {}
        labels = labels if isinstance(labels, dict) else {}
        student, code, event = labels.get("student"), labels.get("misconception"), labels.get("event")
        # Practice by Class notes: "[Riya] [class-practice] [mistake|score] ..."
        cp = re.match(r"\[(.+?)\] \[class-practice\] \[(mistake|score)\]", title or texts) or \
            re.search(r"\[(.+?)\] \[class-practice\] \[(mistake|score)\]", texts)
        if cp or event in ("cp_mistake", "cp_score"):
            blob = f"{title} {texts}"
            where = None
            for src in (texts, title):
                where = re.search(r"set on ([^,'\]|]+?) Class (\d+), chapter '([^']+)'", src) or \
                    re.search(r"Board ([^,'\]|]+?), Class (\d+), chapter '([^']+)'", src)
                if where:
                    break
            board = where.group(1) if where else labels.get("board", "-")
            if board in class_practice.BOARDS:          # a label holds the short key ("wb") - show the full name
                board = class_practice.BOARDS[board]["en"]
            rec = {"student": (student or (cp.group(1) if cp else "")).strip(),
                   "event": "cp_" + (cp.group(2) if cp else event[3:]), "code": None, "ts": ts_of(m),
                   "ids": g["ids"], "sid": sid,
                   "board": board,
                   "cls": where.group(2) if where else labels.get("cls", "-"),
                   "topic": where.group(3) if where else labels.get("topic", "-")}
            if not rec["student"]:
                continue
            if rec["event"] == "cp_score":
                sc = parse_score(source, texts)
                if not sc:
                    continue
                rec["right"], rec["wrong"] = sc
            else:
                q = re.search(r"Question: (.+?) The student answered (.+?); the correct answer is (.+?)\.(?:\s|$)", texts) or \
                    re.search(r"Question: (.+?) The student answered (.+?); the correct answer is (.+?)\.(?:\s|$)", title)
                # Geniffy may store a note in its own words - then show that text instead of dropping the mistake
                plain = re.sub(r"\[[^\]]*\]\s*", "", texts or title).strip()
                rec["question"] = f"{q.group(1)} → answered {q.group(2)}, correct {q.group(3)}" if q else plain[:220]
            records.append(rec)
            continue
        if event == "registered" or "[registry]" in f"{title} {texts}":
            continue
        tag = re.match(r"\[(.+?)\] \[(\w+)\] \[(mistake|mastered|level|started|score|removed)\]", title or texts)
        if tag:
            student = student or tag.group(1)
            event = event or tag.group(3)
            if event in ("mistake", "mastered"):
                code = code or tag.group(2)
        if not student:   # older notes: "On <date>, student Riya answered ..."
            old = re.search(r"student (.+?) (answered|MASTERED|started a practice session)", f"{title} {texts}")
            if old:
                student = old.group(1)
                event = event or {"answered": "mistake", "MASTERED": "mastered"}.get(old.group(2), "started")
        if not student or event == "registered":
            continue
        rec = {"student": student.strip(), "event": event, "code": None, "ts": ts_of(m),
               "ids": g["ids"], "sid": sid}
        if event == "level":
            n = re.search(r"\[L(\d)\]|level (\d)", f"{title} {texts}", re.I)
            rec["level"] = int(next(x for x in n.groups() if x)) if n else 0
        elif event == "score":
            sc = parse_score(source, texts)
            if not sc:
                continue
            rec["right"], rec["wrong"] = sc
        elif event == "removed":
            # exact words from the labels; the "|| key=value ||" text is the backup if labels were not kept
            blob = f"{title} {texts}"
            def part(key, lab):
                v = labels.get(lab)
                if v:
                    return str(v)
                hit = re.search(rf"\|\| {key}=(.*?) \|\|", blob)
                return hit.group(1).strip() if hit else ""
            rec["reason"], rec["board"], rec["cls"] = part("reason", "reason"), part("board", "board"), part("class", "cls")
        elif event == "started":
            pass
        else:
            if code not in MISCONCEPTIONS:
                code = code_of(m)
            if not code:
                continue
            rec["code"] = code
            rec["event"] = event or ("mastered" if "mastered" in f"{title} {texts}".lower() else "mistake")
        records.append(rec)
    return records


def class_report(records):
    """Turn records into one row per student with a status for every misconception.
    Notes older than a teacher's "removed" note are ignored, so removed students disappear."""
    removed_at = {}
    for r in records:
        if r["event"] == "removed":
            key = r["student"].lower()
            removed_at[key] = max(removed_at.get(key, ""), r["ts"])
    students = {}
    for r in records:
        key = r["student"].lower()
        if r["event"] == "removed" or r["ts"] <= removed_at.get(key, "") or r["event"].startswith("cp_"):
            continue      # Practice by Class notes have their own report: cp_report()
        st_row = students.setdefault(key, {"name": r["student"], "last": "", "levels": set(), "scores": {},
                                           "ids": set(),
                                           "cells": {c: {"n": 0, "last_mistake": "", "mastered_at": ""}
                                                     for c in MISCONCEPTIONS}})
        st_row["ids"] |= r["ids"]
        st_row["last"] = max(st_row["last"], r["ts"])
        if r["event"] == "level":
            st_row["levels"].add(r["level"])
        elif r["event"] == "score":       # one note per session, updated after every answer
            old = st_row["scores"].get(r["sid"], (0, 0))
            if r["right"] + r["wrong"] >= sum(old):
                st_row["scores"][r["sid"]] = (r["right"], r["wrong"])
        elif r["event"] in ("mistake", "mastered"):
            cell = st_row["cells"][r["code"]]
            if r["event"] == "mastered":
                cell["mastered_at"] = max(cell["mastered_at"], r["ts"])
            else:
                cell["n"] += 1
                cell["last_mistake"] = max(cell["last_mistake"], r["ts"])
        # "started": the student joined - they get a row even with no mistakes
    # every note of a student (also from before a removal) so "Remove" can delete them all
    for r in records:
        key = r["student"].lower()
        if key in students:
            students[key]["ids"] |= r["ids"]
    rows = []
    for st_row in students.values():
        n_open = n_done = total = 0
        for cell in st_row["cells"].values():
            total += cell["n"]
            if cell["mastered_at"] and cell["mastered_at"] >= cell["last_mistake"]:
                cell["status"] = "done"
                n_done += 1
            elif cell["n"]:
                cell["status"] = "open"
                n_open += 1
            else:
                cell["status"] = "none"
        right = sum(a for a, _ in st_row["scores"].values())
        answered = sum(a + b for a, b in st_row["scores"].values())
        acc = round(100 * right / answered) if answered else None
        rows.append({**st_row, "open": n_open, "done": n_done, "total": total, "acc": acc,
                     "answered": answered})
    rows.sort(key=lambda r: (-r["open"], -r["total"], r["name"].lower()))
    return rows


def cp_report(records):
    """Practice by Class for the teacher: one row per student + board + class + chapter."""
    removed_at = {}
    for r in records:
        if r["event"] == "removed":
            key = r["student"].lower()
            removed_at[key] = max(removed_at.get(key, ""), r["ts"])
    rows = {}
    for r in records:
        if not r["event"].startswith("cp_") or r["ts"] <= removed_at.get(r["student"].lower(), ""):
            continue
        key = (r["student"].lower(), r["board"], r["cls"], r["topic"])
        row = rows.setdefault(key, {"name": r["student"], "board": r["board"], "cls": r["cls"], "topic": r["topic"],
                                    "sets": 0, "right": 0, "answered": 0, "wrong_qs": [], "last": "", "ids": set()})
        row["last"] = max(row["last"], r["ts"])
        row["ids"] |= r["ids"]
        if r["event"] == "cp_score":
            row["sets"] += 1
            row["right"] += r["right"]
            row["answered"] += r["right"] + r["wrong"]
        elif r.get("question"):
            row["wrong_qs"].append((r["ts"], r["question"]))
    out = []
    for row in rows.values():
        row["acc"] = round(100 * row["right"] / row["answered"]) if row["answered"] else None
        row["wrong_qs"] = [q for _, q in sorted(row["wrong_qs"], reverse=True)]
        out.append(row)
    out.sort(key=lambda r: (r["name"].lower(), r["board"], int(r["cls"]) if str(r["cls"]).isdigit() else 0, r["topic"]))
    return out


def removed_list(records):
    """Students the teacher removed WITH a reason (newest first). Older removals had no reason, so they are left out."""
    seen, out = set(), []
    for r in sorted((r for r in records if r["event"] == "removed" and r.get("reason")), key=lambda r: r["ts"], reverse=True):
        key = (r["student"].lower(), r["ts"][:16])
        if key not in seen:
            seen.add(key)
            out.append({"name": r["student"], "board": r.get("board") or "-", "cls": r.get("cls") or "-",
                        "reason": r["reason"], "ts": r["ts"]})
    return out


def remove_student(name, reason=""):
    """Delete everything saved for one student (Practice by Class + Mistake Coach) and drop them from the report.
    A removal record (name, board, class, reason) is kept for the Removed students list."""
    data = st.session_state.teacher
    ids = set()
    for r in data.get("rows", []) + data.get("cp_rows", []):
        if r["name"].lower() == name.lower():
            ids |= set(r.get("ids", ()))
    mine = [r for r in data.get("cp_rows", []) if r["name"].lower() == name.lower()]
    board = ", ".join(sorted({class_practice.BOARDS[r["board"]]["en"] if r["board"] in class_practice.BOARDS else r["board"]
                              for r in mine})) or "Mistake Coach"
    cls = ", ".join(sorted({str(r["cls"]) for r in mine}, key=lambda c: int(c) if c.isdigit() else 0)) or "-"
    forget_student(name, ids, board=board, cls=cls, reason=reason)
    forget_registration(name)
    data.get("registry", {}).pop(next((k for k, e in data.get("registry", {}).items() if e["key"].lower() == name.lower()), None), None)
    data.setdefault("removed", []).insert(0, {"name": name, "board": board, "cls": cls, "reason": reason,
                                              "ts": datetime.now().astimezone().isoformat()})
    data["rows"] = [r for r in data.get("rows", []) if r["name"].lower() != name.lower()]
    data["cp_rows"] = [r for r in data.get("cp_rows", []) if r["name"].lower() != name.lower()]


def show_cp_report(cp_rows):
    """Teacher view: the Practice by Class dashboard (teacher_report.py) - class-wise lists, chapters, Excel download."""
    teacher_report.render(cp_rows, lang(), nice_time)


def removal_box(names, prefix):
    """Pick a student, type the reason, tick the warning, press Remove."""
    st.caption(t("t_remove_help"))
    gone = st.selectbox(t("t_remove_pick"), names, index=None, placeholder=t("t_remove_pick"), key=f"{prefix}remove_pick")
    if gone:
        reason = st.text_input(t("t_reason"), key=f"{prefix}reason_{gone}", max_chars=200, placeholder=t("t_reason_ph"))
        st.warning(t("t_remove_what", name=gone))
        sure = st.checkbox(t("t_remove_confirm", name=gone), key=f"{prefix}sure_{gone}")
        if not reason.strip():
            st.caption("✍️ " + t("t_reason_need"))
        if st.button(t("t_remove_btn"), type="primary", disabled=not (sure and reason.strip()), key=f"{prefix}remove_btn"):
            with st.spinner("..."):
                remove_student(gone, reason.strip())
            st.session_state.pop(f"{prefix}remove_pick", None)
            toast(t("t_removed", name=gone))
            st.rerun()


def show_removed(removed):
    """The Removed students list: name, board, class, reason, date."""
    st.subheader(f"{t('t_removed_list')} ({len(removed)})")
    with st.container():
        if not removed:
            st.caption(t("t_removed_none"))
            return
        head = "".join(f"<th>{h}</th>" for h in (t("t_r_name"), t("t_r_board"), t("t_r_class"), t("t_reason"), t("t_r_when")))
        body = "".join(f'<tr><td><b>{html.escape(r["name"])}</b></td><td>{html.escape(r["board"])}</td>'
                       f'<td>{html.escape(r["cls"])}</td><td>{html.escape(r["reason"])}</td>'
                       f'<td class="tr-muted">{html.escape(nice_time(r["ts"]))}</td></tr>' for r in removed)
        st.markdown(f'<div class="tr-wrap"><table class="tr-t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>',
                    unsafe_allow_html=True)
        st.caption(t("t_removed_old"))


def close(x, y, tol):
    """Equal, or within a relative tolerance (used for π questions, so 3.14 is accepted too)."""
    if tol == 0:
        return x == y
    return abs(x - y) <= tol * max(abs(y), 1)


def distinct(correct, wrongs, tol=0):
    """Every misconception must give its own answer, different from the right one."""
    gap = max(tol * 3, 0)
    values = [(code, v) for code, vs in wrongs.items() for v in vs]
    for code, v in values:
        if close(v, correct, gap) or v <= 0:
            return False
        if any(oc != code and close(v, ov, gap) for oc, ov in values):
            return False
    return True


def fmt(x):
    """Fraction -> '5/6', or '154' for whole numbers."""
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def digits(n, width):
    return [int(ch) for ch in str(n).rjust(width, "0")]


# ----- Level 1: whole numbers -----

def no_carry_sum(a, b):
    w = max(len(str(a)), len(str(b)))
    return int("".join(str((x + y) % 10) for x, y in zip(digits(a, w), digits(b, w))))


def no_borrow_diff(a, b):
    w = len(str(a))
    return int("".join(str(abs(x - y)) for x, y in zip(digits(a, w), digits(b, w))))


def whole_question(topic):
    while True:
        if topic == "w_add":
            a, b = random.randint(15, 489), random.randint(15, 389)
            correct = a + b
            if no_carry_sum(a, b) == correct:        # needs at least one carry
                continue
            wrongs = {"no_carry": [no_carry_sum(a, b)], "wrong_operation": [abs(a - b)]}
            expr = f"{a} + {b}"
        elif topic == "w_sub":
            a = random.randint(40, 899)
            b = random.randint(12, a - 5)
            correct = a - b
            if no_borrow_diff(a, b) == correct:      # needs at least one borrow
                continue
            wrongs = {"smaller_from_larger": [no_borrow_diff(a, b)], "wrong_operation": [a + b]}
            expr = f"{a} − {b}"
        elif topic == "w_mul":
            a, b = random.randint(3, 15), random.randint(3, 12)
            correct = a * b
            wrongs = {"times_table_slip": [a * (b - 1), a * (b + 1)], "wrong_operation": [a + b]}
            expr = f"{a} × {b}"
        else:  # w_div
            b, c = random.randint(2, 12), random.randint(3, 12)
            a = b * c
            correct = c
            wrongs = {"times_table_slip": [c - 1, c + 1], "wrong_operation": [a * b, a - b]}
            expr = f"{a} ÷ {b}"
            a_, b_ = a, b
        wrongs = {k: [Fraction(v) for v in vs] for k, vs in wrongs.items()}
        if distinct(Fraction(correct), wrongs):
            data = {"a": a if topic != "w_div" else a_, "b": b if topic != "w_div" else b_}
            return {"kind": "whole", "topic": topic, "expr": expr, "correct": Fraction(correct),
                    "wrongs": wrongs, "tol": 0, "data": data}


# ----- Level 2: fractions -----

def correct_answer(topic, a, b, c, d):
    x, y = Fraction(a, b), Fraction(c, d)
    return {"add": x + y, "sub": x - y, "mul": x * y, "div": x / y}[topic]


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
    if topic == "mul":
        return {
            "mult_cross": [Fraction(a * d, b * c)],
            "mult_keep_denominator": [Fraction(a * c, b), Fraction(a * c, d), Fraction(a * c, L)],
        }
    return {  # div
        "div_no_flip": [Fraction(a * c, b * d)],
        "div_flip_first": [Fraction(b * c, a * d)],
    }


def frac_question(topic):
    while True:
        b, d = random.sample(range(2, 10), 2)
        a, c = random.randint(1, b - 1), random.randint(1, d - 1)
        if topic == "sub" and Fraction(a, b) <= Fraction(c, d):
            continue
        if topic in ("add", "sub") and lcm(b, d) > 24:   # keep the picture readable
            continue
        correct = correct_answer(topic, a, b, c, d)
        wrongs = wrong_answers(topic, a, b, c, d)
        values = [v for vs in wrongs.values() for v in vs]
        if correct in values or any(v <= 0 for v in values):
            continue
        clash = any(v in [ov for oc, ovs in wrongs.items() if oc != code for ov in ovs]
                    for code, vs in wrongs.items() for v in vs)
        if not clash:
            return {"kind": "frac", "topic": topic, "correct": correct, "wrongs": wrongs, "tol": 0,
                    "expr": f"{a}/{b} {TOPICS[topic]['symbol']} {c}/{d}",
                    "data": {"a": a, "b": b, "c": c, "d": d}}


# ----- Level 3: two operations with fractions -----

def small_fraction():
    d = random.randint(2, 6)
    return Fraction(random.randint(1, d - 1), d)


def mix_question():
    while True:
        x, y, z = small_fraction(), small_fraction(), small_fraction()
        form = random.choice(["add_mul", "sub_mul", "add_div", "br_mul", "br_sub_mul"])
        if form == "add_mul":
            expr, correct = f"{fmt(x)} + {fmt(y)} × {fmt(z)}", x + y * z
            wrongs = {"bodmas_order": [(x + y) * z]}
            steps = [("what_mul", f"{fmt(y)} × {fmt(z)}", y * z), (None, f"{fmt(x)} + {fmt(y * z)}", correct)]
        elif form == "sub_mul":
            expr, correct = f"{fmt(x)} − {fmt(y)} × {fmt(z)}", x - y * z
            wrongs = {"bodmas_order": [(x - y) * z]}
            steps = [("what_mul", f"{fmt(y)} × {fmt(z)}", y * z), (None, f"{fmt(x)} − {fmt(y * z)}", correct)]
        elif form == "add_div":
            expr, correct = f"{fmt(x)} + {fmt(y)} ÷ {fmt(z)}", x + y / z
            wrongs = {"bodmas_order": [(x + y) / z]}
            steps = [("what_div", f"{fmt(y)} ÷ {fmt(z)}", y / z), (None, f"{fmt(x)} + {fmt(y / z)}", correct)]
        elif form == "br_mul":
            expr, correct = f"({fmt(x)} + {fmt(y)}) × {fmt(z)}", (x + y) * z
            wrongs = {"ignored_brackets": [x + y * z]}
            steps = [("what_br", f"{fmt(x)} + {fmt(y)}", x + y), (None, f"{fmt(x + y)} × {fmt(z)}", correct)]
        else:
            expr, correct = f"({fmt(x)} − {fmt(y)}) × {fmt(z)}", (x - y) * z
            wrongs = {"ignored_brackets": [x - y * z]}
            steps = [("what_br", f"{fmt(x)} − {fmt(y)}", x - y), (None, f"{fmt(x - y)} × {fmt(z)}", correct)]
        if correct <= 0 or correct.denominator > 60:
            continue
        if distinct(correct, wrongs):
            return {"kind": "mix", "topic": "mix", "expr": expr, "correct": correct, "wrongs": wrongs,
                    "tol": 0, "data": {"steps": steps}}


# ----- Level 4: shapes word problems -----

def geo_question():
    while True:
        kind = random.choice(["sq_area", "sq_perim", "rect_area", "rect_perim", "tri_area", "tri_perim",
                              "circle_area_r", "circle_area_d", "circle_circ", "cube_vol", "cuboid_vol",
                              "cyl_vol"])
        tol = 0
        if kind == "sq_area":
            s = random.randint(5, 20)
            correct, wrongs, unit = s * s, {"area_perimeter_mixup": [4 * s], "not_squared": [2 * s]}, "m²"
            en = f"A square garden has sides of {s} m. Find its area in m²."
            bn = f"একটি বর্গাকার বাগানের প্রতিটি বাহু {s} মিটার। এর ক্ষেত্রফল কত বর্গমিটার?"
            f_en, f_bn = "Area of a square = side × side", "বর্গক্ষেত্রের ক্ষেত্রফল = বাহু × বাহু"
            calc = [f"{s} × {s} = {correct}"]
            dims = {"shape": "square", "s": f"{s} m"}
        elif kind == "sq_perim":
            s = random.randint(5, 25)
            correct, wrongs, unit = 4 * s, {"area_perimeter_mixup": [s * s], "half_perimeter": [2 * s]}, "cm"
            en = f"A square photo frame has sides of {s} cm. Find its perimeter in cm."
            bn = f"একটি বর্গাকার ছবির ফ্রেমের প্রতিটি বাহু {s} সেমি। এর পরিসীমা কত সেমি?"
            f_en, f_bn = "Perimeter of a square = 4 × side", "বর্গক্ষেত্রের পরিসীমা = ৪ × বাহু"
            calc = [f"4 × {s} = {correct}"]
            dims = {"shape": "square", "s": f"{s} cm"}
        elif kind == "rect_area":
            l, b = random.randint(6, 25), random.randint(3, 15)
            correct, unit = l * b, "m²"
            wrongs = {"area_perimeter_mixup": [2 * (l + b)], "half_perimeter": [l + b]}
            en = f"A rectangular classroom floor is {l} m long and {b} m wide. Find its area in m²."
            bn = f"একটি আয়তাকার ক্লাসঘরের মেঝে {l} মিটার লম্বা আর {b} মিটার চওড়া। ক্ষেত্রফল কত বর্গমিটার?"
            f_en, f_bn = "Area of a rectangle = length × breadth", "আয়তক্ষেত্রের ক্ষেত্রফল = দৈর্ঘ্য × প্রস্থ"
            calc = [f"{l} × {b} = {correct}"]
            dims = {"shape": "rect", "l": f"{l} m", "b": f"{b} m"}
        elif kind == "rect_perim":
            l, b = random.randint(8, 40), random.randint(4, 20)
            correct, unit = 2 * (l + b), "m"
            wrongs = {"area_perimeter_mixup": [l * b], "half_perimeter": [l + b]}
            en = (f"A rectangular field is {l} m long and {b} m wide. How many metres of fence are needed "
                  f"to go all the way around it?")
            bn = f"একটি আয়তাকার মাঠ {l} মিটার লম্বা আর {b} মিটার চওড়া। চারদিকে বেড়া দিতে কত মিটার লাগবে?"
            f_en, f_bn = ("Perimeter of a rectangle = 2 × (length + breadth)",
                          "আয়তক্ষেত্রের পরিসীমা = ২ × (দৈর্ঘ্য + প্রস্থ)")
            calc = [f"2 × ({l} + {b}) = 2 × {l + b} = {correct}"]
            dims = {"shape": "rect", "l": f"{l} m", "b": f"{b} m"}
        elif kind == "tri_area":
            b, h = random.randint(4, 24), random.randint(3, 20)
            if (b * h) % 2:
                continue
            correct, unit = b * h // 2, "cm²"
            wrongs = {"triangle_half": [b * h]}
            en = f"A triangular flag has a base of {b} cm and a height of {h} cm. Find its area in cm²."
            bn = f"একটি ত্রিভুজাকার পতাকার ভূমি {b} সেমি আর উচ্চতা {h} সেমি। এর ক্ষেত্রফল কত বর্গসেমি?"
            f_en, f_bn = "Area of a triangle = ½ × base × height", "ত্রিভুজের ক্ষেত্রফল = ½ × ভূমি × উচ্চতা"
            calc = [f"½ × {b} × {h} = {b * h} ÷ 2 = {correct}"]
            dims = {"shape": "triangle", "b": f"{b} cm", "h": f"{h} cm"}
        elif kind == "tri_perim":
            p, q_, r = random.randint(5, 20), random.randint(5, 20), random.randint(5, 20)
            if not (p + q_ > r and p + r > q_ and q_ + r > p):
                continue
            correct, unit, wrongs = p + q_ + r, "m", {"half_perimeter": [p + q_, q_ + r, p + r]}
            en = f"A triangular park has sides of {p} m, {q_} m and {r} m. How long is the path all the way around it?"
            bn = f"একটি ত্রিভুজাকার পার্কের তিনটি বাহু {p} মিটার, {q_} মিটার আর {r} মিটার। চারপাশের রাস্তা কত মিটার?"
            f_en, f_bn = ("Perimeter of a triangle = side 1 + side 2 + side 3",
                          "ত্রিভুজের পরিসীমা = তিনটি বাহুর যোগফল")
            calc = [f"{p} + {q_} + {r} = {correct}"]
            dims = {"shape": "triangle3", "a": f"{p} m", "b": f"{q_} m", "c": f"{r} m"}
        elif kind == "circle_area_r":
            r = random.choice([7, 14, 21])
            correct, unit, tol = PI * r * r, "cm²", 0.01
            wrongs = {"radius_diameter": [PI * 4 * r * r], "area_perimeter_mixup": [2 * PI * r],
                      "not_squared": [PI * r]}
            en = f"A round pizza has a radius of {r} cm. Find its area in cm². (Use π = 22/7)"
            bn = f"একটি গোল পিৎজার ব্যাসার্ধ {r} সেমি। এর ক্ষেত্রফল কত বর্গসেমি? (π = 22/7 ধরো)"
            f_en, f_bn = "Area of a circle = π × r × r", "বৃত্তের ক্ষেত্রফল = π × ব্যাসার্ধ × ব্যাসার্ধ"
            calc = [f"22/7 × {r} × {r} = {fmt(PI * r * r)}"]
            dims = {"shape": "circle", "r": f"r = {r} cm"}
        elif kind == "circle_area_d":
            d = random.choice([14, 28, 42])
            r = d // 2
            correct, unit, tol = PI * r * r, "m²", 0.01
            wrongs = {"radius_diameter": [PI * d * d], "area_perimeter_mixup": [PI * d]}
            en = f"A circular pond has a diameter of {d} m. Find its area in m². (Use π = 22/7)"
            bn = f"একটি গোল পুকুরের ব্যাস {d} মিটার। এর ক্ষেত্রফল কত বর্গমিটার? (π = 22/7 ধরো)"
            f_en, f_bn = ("Area of a circle = π × r × r, and r = diameter ÷ 2",
                          "বৃত্তের ক্ষেত্রফল = π × r × r, আর r = ব্যাস ÷ ২")
            calc = [f"r = {d} ÷ 2 = {r}", f"22/7 × {r} × {r} = {fmt(PI * r * r)}"]
            dims = {"shape": "circle_d", "d": f"d = {d} m"}
        elif kind == "circle_circ":
            r = random.choice([7, 14, 21, 35])
            correct, unit, tol = 2 * PI * r, "cm", 0.01
            wrongs = {"area_perimeter_mixup": [PI * r * r], "radius_diameter": [PI * r, 4 * PI * r]}
            en = (f"A bicycle wheel has a radius of {r} cm. How far does it roll in one full turn "
                  f"(its circumference), in cm? (Use π = 22/7)")
            bn = (f"একটি সাইকেলের চাকার ব্যাসার্ধ {r} সেমি। এক পাক ঘুরলে চাকা কত সেমি এগোয় (পরিধি)? "
                  f"(π = 22/7 ধরো)")
            f_en, f_bn = "Circumference = 2 × π × r", "পরিধি = ২ × π × ব্যাসার্ধ"
            calc = [f"2 × 22/7 × {r} = {fmt(2 * PI * r)}"]
            dims = {"shape": "circle", "r": f"r = {r} cm"}
        elif kind == "cube_vol":
            a = random.randint(3, 12)
            correct, unit, wrongs = a ** 3, "cm³", {"not_squared": [3 * a, a * a]}
            en = f"A cube-shaped box has edges of {a} cm. Find its volume in cm³."
            bn = f"একটি ঘনক আকারের বাক্সের প্রতিটি ধার {a} সেমি। এর আয়তন কত ঘনসেমি?"
            f_en, f_bn = "Volume of a cube = side × side × side", "ঘনকের আয়তন = ধার × ধার × ধার"
            calc = [f"{a} × {a} × {a} = {a * a} × {a} = {correct}"]
            dims = {"shape": "cube", "a": f"{a} cm"}
        elif kind == "cuboid_vol":
            l, b, h = random.randint(5, 20), random.randint(3, 12), random.randint(3, 15)
            correct, unit, wrongs = l * b * h, "cm³", {}
            en = f"A fish tank is {l} cm long, {b} cm wide and {h} cm high. Find its volume in cm³."
            bn = f"একটি মাছের ট্যাঙ্ক {l} সেমি লম্বা, {b} সেমি চওড়া আর {h} সেমি উঁচু। এর আয়তন কত ঘনসেমি?"
            f_en, f_bn = ("Volume of a cuboid = length × breadth × height",
                          "আয়তঘনের আয়তন = দৈর্ঘ্য × প্রস্থ × উচ্চতা")
            calc = [f"{l} × {b} × {h} = {l * b} × {h} = {correct}"]
            dims = {"shape": "cuboid", "l": f"{l} cm", "b": f"{b} cm", "h": f"{h} cm"}
        else:  # cyl_vol
            r, h = random.choice([7, 14]), random.randint(2, 10)
            correct, unit, tol = PI * r * r * h, "m³", 0.01
            wrongs = {"not_squared": [PI * 2 * r * h], "radius_diameter": [PI * 4 * r * r * h]}
            en = (f"A water tank is a cylinder with a radius of {r} m and a height of {h} m. "
                  f"Find its volume in m³. (Use π = 22/7)")
            bn = (f"একটি চোঙাকার জলের ট্যাঙ্কের ব্যাসার্ধ {r} মিটার আর উচ্চতা {h} মিটার। "
                  f"এর আয়তন কত ঘনমিটার? (π = 22/7 ধরো)")
            f_en, f_bn = ("Volume of a cylinder = π × r × r × height",
                          "চোঙের আয়তন = π × ব্যাসার্ধ × ব্যাসার্ধ × উচ্চতা")
            calc = [f"22/7 × {r} × {r} × {h} = {fmt(PI * r * r * h)}"]
            dims = {"shape": "cylinder", "r": f"r = {r} m", "h": f"{h} m"}
        correct = Fraction(correct)
        wrongs = {k: [Fraction(v) for v in vs] for k, vs in wrongs.items()}
        if distinct(correct, wrongs, tol):
            return {"kind": "geo", "topic": "geo", "text_en": en, "text_bn": bn, "correct": correct,
                    "wrongs": wrongs, "tol": tol, "unit": unit,
                    "data": {"sub": kind, "f_en": f_en, "f_bn": f_bn, "calc": calc, "dims": dims}}


def make_question(topic, target=None):
    if topic.startswith("w_"):
        q = whole_question(topic)
    elif topic == "mix":
        q = mix_question()
    elif topic == "geo":
        for _ in range(200):     # when targeting, pick a shape problem where that mistake can show up
            q = geo_question()
            if not target or target in q["wrongs"]:
                break
    else:
        q = frac_question(topic)
    q["level"] = level_of_topic(topic)
    q["target"] = target
    return q


def next_question():
    """Plan the next question: in the chosen level, practise the oldest open mistake first."""
    level = st.session_state.get("level", 1)
    topics = LEVELS[level]["topics"]
    for code in st.session_state.get("open", []):
        options = [tp for tp in MISCONCEPTIONS[code]["topics"] if tp in topics]
        if options:
            return make_question(random.choice(options), code)
    return make_question(random.choice(topics))


def question_text(q):
    if q["kind"] == "geo":
        return q["text_" + lang()]
    return q["expr"]


def question_text_en(q):
    return q["text_en"] if q["kind"] == "geo" else q["expr"]


def parse_answer(text):
    raw = text.strip().replace(" ", "").replace("−", "-").replace(",", "")
    try:
        return Fraction(raw)
    except (ValueError, ZeroDivisionError):
        m = re.search(r"-?\d+(?:\.\d+)?(?:/\d+)?", raw)     # "154cm²" -> 154
        if m:
            try:
                return Fraction(m.group(0))
            except (ValueError, ZeroDivisionError):
                return None
        return None


def is_correct(q, answer):
    return close(answer, q["correct"], q["tol"])


def diagnose(q, answer):
    for code, values in q["wrongs"].items():
        if any(close(answer, v, q["tol"]) for v in values):
            return code
    return None

# ---------------------------------------------------------------------------
# Visual worked solution: coloured fraction bars (SVG) + steps
# ---------------------------------------------------------------------------
INDIGO, PINK, GREEN, AMBER, GREY = "#6366f1", "#ec4899", "#10b981", "#f59e0b", "#e5e7eb"


def bars_image(rows):
    """rows = [(label, numerator, denominator, colour)] -> one <img> with a fraction bar per row.
    Each bar is cut into `denominator` pieces and `numerator` pieces are coloured.
    Values above 1 get extra whole bars."""
    whole_w, gap, label_w, row_h, bar_h = 240, 12, 150, 46, 28
    max_wholes = max(max(1, -(-n // d)) for _, n, d, _ in rows)
    width = label_w + max_wholes * (whole_w + gap)
    height = row_h * len(rows) + 6
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'font-family="Poppins, Segoe UI, sans-serif">']
    for r, (label, n, d, colour) in enumerate(rows):
        y = r * row_h + 8
        parts.append(f'<text x="0" y="{y + 19}" font-size="15" font-weight="600" fill="#1e1b4b">'
                     f'{label}</text>')
        wholes = max(1, -(-n // d))
        piece = whole_w / d
        for k in range(wholes * d):
            x = label_w + (k // d) * (whole_w + gap) + (k % d) * piece
            fill = colour if k < n else GREY
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{piece:.1f}" height="{bar_h}" '
                         f'fill="{fill}" stroke="white" stroke-width="2" rx="3"/>')
    parts.append("</svg>")
    b64 = base64.b64encode("".join(parts).encode("utf-8")).decode()
    return (f'<img src="data:image/svg+xml;base64,{b64}" '
            f'style="width:100%;max-width:{width}px;margin:6px 0 10px 0;">')


def svg_img(svg, max_w=320):
    b64 = base64.b64encode(svg.encode("utf-8")).decode()
    return (f'<img src="data:image/svg+xml;base64,{b64}" '
            f'style="width:100%;max-width:{max_w}px;display:block;margin:4px auto 8px auto;">')


def shape_svg(dims):
    """A labelled drawing of the shape in a Level 4 word problem."""
    F, S = "#d1fae5", "#059669"            # fill and stroke
    lab = 'font-family="Poppins, Segoe UI, sans-serif" font-size="15" font-weight="700" fill="#065f46"'
    sh = dims["shape"]
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200" viewBox="0 0 300 200">']
    if sh == "square":
        p += [f'<rect x="80" y="25" width="140" height="140" rx="4" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<text x="150" y="190" text-anchor="middle" {lab}>{dims["s"]}</text>',
              f'<text x="228" y="100" {lab}>{dims["s"]}</text>']
    elif sh == "rect":
        p += [f'<rect x="40" y="40" width="200" height="110" rx="4" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<text x="140" y="178" text-anchor="middle" {lab}>{dims["l"]}</text>',
              f'<text x="248" y="100" {lab}>{dims["b"]}</text>']
    elif sh == "triangle":
        p += [f'<polygon points="40,165 260,165 150,25" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<line x1="150" y1="25" x2="150" y2="165" stroke="{S}" stroke-width="2" stroke-dasharray="6,5"/>',
              f'<rect x="150" y="153" width="12" height="12" fill="none" stroke="{S}" stroke-width="2"/>',
              f'<text x="150" y="190" text-anchor="middle" {lab}>{dims["b"]}</text>',
              f'<text x="158" y="105" {lab}>{dims["h"]}</text>']
    elif sh == "triangle3":
        p += [f'<polygon points="40,165 260,165 110,35" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<text x="150" y="190" text-anchor="middle" {lab}>{dims["b"]}</text>',
              f'<text x="22" y="98" {lab}>{dims["a"]}</text>',
              f'<text x="196" y="92" {lab}>{dims["c"]}</text>']
    elif sh in ("circle", "circle_d"):
        p += [f'<circle cx="150" cy="100" r="78" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<circle cx="150" cy="100" r="4" fill="{S}"/>']
        if sh == "circle":
            p += [f'<line x1="150" y1="100" x2="228" y2="100" stroke="{S}" stroke-width="3"/>',
                  f'<text x="190" y="90" text-anchor="middle" {lab}>{dims["r"]}</text>']
        else:
            p += [f'<line x1="72" y1="100" x2="228" y2="100" stroke="{S}" stroke-width="3"/>',
                  f'<text x="150" y="90" text-anchor="middle" {lab}>{dims["d"]}</text>']
    elif sh == "cube":
        p += [f'<polygon points="80,70 180,70 180,170 80,170" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<polygon points="80,70 120,35 220,35 180,70" fill="#a7f3d0" stroke="{S}" stroke-width="3"/>',
              f'<polygon points="180,70 220,35 220,135 180,170" fill="#6ee7b7" stroke="{S}" stroke-width="3"/>',
              f'<text x="130" y="192" text-anchor="middle" {lab}>{dims["a"]}</text>']
    elif sh == "cuboid":
        p += [f'<polygon points="40,85 200,85 200,170 40,170" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<polygon points="40,85 85,45 245,45 200,85" fill="#a7f3d0" stroke="{S}" stroke-width="3"/>',
              f'<polygon points="200,85 245,45 245,130 200,170" fill="#6ee7b7" stroke="{S}" stroke-width="3"/>',
              f'<text x="120" y="192" text-anchor="middle" {lab}>{dims["l"]}</text>',
              f'<text x="8" y="132" {lab}>{dims["h"]}</text>',
              f'<text x="236" y="160" {lab}>{dims["b"]}</text>']
    elif sh == "cylinder":
        p += [f'<path d="M80,45 L80,160 A70,18 0 0,0 220,160 L220,45" fill="{F}" stroke="{S}" stroke-width="3"/>',
              f'<ellipse cx="150" cy="45" rx="70" ry="18" fill="#a7f3d0" stroke="{S}" stroke-width="3"/>',
              f'<line x1="150" y1="45" x2="220" y2="45" stroke="{S}" stroke-width="2.5"/>',
              f'<text x="186" y="78" text-anchor="middle" {lab}>{dims["r"]}</text>',
              f'<text x="228" y="108" {lab}>{dims["h"]}</text>']
    p.append("</svg>")
    return svg_img("".join(p))


def column_html(top, bottom, op, result, marks=None):
    """Column layout like in a copybook, with carries/borrows shown in small red digits on top."""
    w = max(len(str(top)), len(str(bottom)), len(str(result))) + 1
    def row(txt):
        return "".join(f"<td>{ch}</td>" for ch in str(txt).rjust(w))
    marks_row = "".join(f"<td class='mk'>{m}</td>" for m in (marks or [""] * w))
    bottom_row = f"<td>{op}</td>" + "".join(f"<td>{ch}</td>" for ch in str(bottom).rjust(w - 1))
    return (f"<table class='colcalc'><tr>{marks_row}</tr><tr>{row(top)}</tr>"
            f"<tr>{bottom_row}</tr><tr class='res'>{row(result)}</tr></table>")


def show_whole_solution(q):
    a, b, ans = q["data"]["a"], q["data"]["b"], int(q["correct"])
    places = [t("ones"), t("tens"), t("hundreds"), t("thousands")]
    if q["topic"] == "w_add":
        w = max(len(str(a)), len(str(b)))
        da, db = digits(a, w)[::-1], digits(b, w)[::-1]
        carry, lines, marks = 0, [], []
        for i in range(w):
            s_ = da[i] + db[i] + carry
            extra = f" + {carry} ({t('carried')})" if carry else ""
            line = f"**{places[i]}:** {da[i]} + {db[i]}{extra} = {s_} → {t('write')} **{s_ % 10}**"
            if s_ >= 10:
                line += f", {t('carry')} **1**"
            lines.append(line)
            marks.append("1" if carry else "")
            carry = s_ // 10
        width = max(len(str(a)), len(str(b)), len(str(ans))) + 1
        mk = [""] * width
        for i, m in enumerate(marks):
            mk[width - 1 - i] = m
        st.markdown(column_html(a, b, "+", ans, mk), unsafe_allow_html=True)
        for line in lines:
            st.markdown(line)
    elif q["topic"] == "w_sub":
        w = len(str(a))
        da, db = digits(a, w)[::-1], digits(b, w)[::-1]
        borrow, lines = 0, []
        for i in range(w):
            top = da[i] - borrow
            if top < db[i]:
                lines.append(f"**{places[i]}:** {top} < {db[i]} → {t('borrow')} → "
                             f"{top + 10} − {db[i]} = **{top + 10 - db[i]}**")
                borrow = 1
            else:
                lines.append(f"**{places[i]}:** {top} − {db[i]} = **{top - db[i]}**")
                borrow = 0
        st.markdown(column_html(a, b, "−", ans), unsafe_allow_html=True)
        for line in lines:
            st.markdown(line)
    elif q["topic"] == "w_mul":
        st.markdown(t("mul_groups", a=a, b=b))
        st.markdown("  \n".join(f"{'**' if k == b else ''}{a} × {k} = {a * k}{'**' if k == b else ''}"
                                for k in range(max(1, b - 2), b + 3)))
    else:
        st.markdown(t("div_check", a=a, b=b, c=ans))
        st.markdown("  \n".join(f"{'**' if k == ans else ''}{b} × {k} = {b * k}{'**' if k == ans else ''}"
                                for k in range(max(1, ans - 2), ans + 3)))


def show_frac_solution(q, yours=None):
    """Step-by-step solution with fraction bars, in the current language."""
    a, b, c, d = (q["data"][k] for k in "abcd")
    ans = q["correct"]
    if q["topic"] in ("add", "sub"):
        L = lcm(b, d)
        x, y = a * L // b, c * L // d
        z = x + y if q["topic"] == "add" else x - y
        op = TOPICS[q["topic"]]["symbol"]
        st.markdown(t("step_lcm", b=b, d=d, L=L))
        st.markdown(t("step_convert", a=a, b=b, c=c, d=d, x=x, y=y, L=L))
        st.markdown(bars_image([(f"{a}/{b}", a, b, INDIGO), (f"= {x}/{L}", x, L, INDIGO),
                                (f"{c}/{d}", c, d, PINK), (f"= {y}/{L}", y, L, PINK)]),
                    unsafe_allow_html=True)
        verb = t("verb_add") if q["topic"] == "add" else t("verb_sub")
        st.markdown(t("step_combine", verb=verb, x=x, op=op, y=y, z=z, L=L))
        if (z, L) != (ans.numerator, ans.denominator):
            st.markdown(t("step_simplify", z=z, L=L, ans=fmt(ans)))
        rows = [(f"{t('bar_answer')} {z}/{L}", z, L, GREEN)]
    elif q["topic"] == "mul":
        n, m = a * c, b * d
        st.markdown(t("step_mul1", a=a, c=c, n=n))
        st.markdown(t("step_mul2", b=b, d=d, m=m))
        st.markdown(t("step_mul3", n=n, m=m, ans=fmt(ans)))
        rows = [(f"{a}/{b}", a, b, INDIGO), (f"{c}/{d}", c, d, PINK),
                (f"{t('bar_answer')} {fmt(ans)}", ans.numerator, ans.denominator, GREEN)]
    else:  # div
        n, m = a * d, b * c
        st.markdown(t("step_flip", c=c, d=d))
        st.markdown(t("step_div_mul", a=a, b=b, c=c, d=d, n=n, m=m))
        if (n, m) != (ans.numerator, ans.denominator):
            st.markdown(t("step_div_simplify", n=n, m=m, ans=fmt(ans)))
        rows = [(f"{a}/{b}", a, b, INDIGO), (f"{t('bar_answer')} {fmt(ans)}", ans.numerator,
                                             ans.denominator, GREEN)] if ans <= 3 and ans.denominator <= 40 else []
    if yours is not None and yours != ans and 0 < yours <= 3 and yours.denominator <= 40:
        rows.append((f"{t('bar_yours')} {fmt(yours)}", yours.numerator, yours.denominator, AMBER))
    if rows:
        st.markdown(bars_image(rows), unsafe_allow_html=True)


def show_mix_solution(q):
    st.info(t("bodmas_card"), icon="🧠")
    (what, e1, v1), (_, e2, v2) = q["data"]["steps"]
    st.markdown(t("step_first", what=t(what), expr=e1, val=fmt(v1)))
    st.markdown(t("step_next", expr=e2, val=fmt(v2)))


def show_geo_solution(q):
    d = q["data"]
    st.markdown(f'<div class="formula">📐 <b>{t("formula")}:</b> {html.escape(d["f_" + lang()])}</div>',
                unsafe_allow_html=True)
    st.markdown(f"**{t('working')}:**  \n" + "  \n".join(d["calc"]))
    st.markdown(f"**{t('answer_word')}: {fmt(q['correct'])} {q['unit']}**")


def show_solution(q, yours=None):
    if q["kind"] == "whole":
        show_whole_solution(q)
    elif q["kind"] == "frac":
        show_frac_solution(q, yours)
    elif q["kind"] == "mix":
        show_mix_solution(q)
    else:
        show_geo_solution(q)


# ---------------------------------------------------------------------------
# Session logic
# ---------------------------------------------------------------------------

def toast(msg):
    st.session_state.setdefault("toasts", []).append(msg)


def show_toasts():
    for msg in st.session_state.pop("toasts", []):
        st.toast(msg)


def completed_levels(mem):
    """Levels this student has completed before, read back from Geniffy."""
    done = set()
    for m in mem.search("level progress completed level", limit=20):
        source = getattr(m, "source", None)
        txt = f"{getattr(source, 'title', '') or ''} {getattr(m, 'text', '') or ''}".lower()
        if "complet" in txt:
            done.update(int(n) for n in re.findall(r"level (\d)", txt) if int(n) in LEVELS)
    return done


def start_session(student, memory_on):
    st.session_state.student = student
    st.session_state.memory_on = memory_on
    st.session_state.feedback = None
    st.session_state.last = None
    st.session_state.streak = {}
    st.session_state.score = {"right": 0, "wrong": 0}
    st.session_state.xp = 0
    st.session_state.fire = 0
    st.session_state.mastered_now = []
    st.session_state.briefing = ""
    st.session_state.open = []
    st.session_state.recalled = []
    st.session_state.level_correct = {n: 0 for n in LEVELS}
    st.session_state.levels_done = set()
    st.session_state.level = 1
    st.session_state.session_id = uuid.uuid4().hex[:10]
    st.session_state.session_started = datetime.now().astimezone().isoformat()
    st.session_state.score_source = None
    if memory_on:
        mem = get_client().space(space_id_for(student))
        with st.spinner(t("reading")):
            st.session_state.briefing = mem.briefing(cue="maths practice: past mistakes, misconceptions and levels")
            st.session_state.open = open_misconceptions(mem)
            st.session_state.levels_done = completed_levels(mem)
        st.session_state.recalled = list(st.session_state.open)
        today = date.today().isoformat()
        save_memory(get_client().space(BATCH_SPACE),
                    f"[{student}] [session] [started] On {today}, student {student} started a practice "
                    f"session in MistakeMate.", student=student, event="started")
        n = len(st.session_state.open)
        toast(t("toast_recalled", n=n, name=student) if n else t("toast_fresh", name=student))
        # Memory picks the starting level: where the oldest open mistake lives, else the next unfinished level
        if st.session_state.open:
            st.session_state.level = level_of_topic(MISCONCEPTIONS[st.session_state.open[0]]["topics"][0])
        else:
            st.session_state.level = next((n for n in LEVELS if n not in st.session_state.levels_done), 1)
    st.session_state.question = next_question()


def set_level(n):
    st.session_state.level = n
    st.session_state.question = next_question()
    st.session_state.feedback = None
    st.session_state.last = None


def level_progress(mem, student):
    """Count correct answers per level; at LEVEL_GOAL the level is completed and saved to memory."""
    level = st.session_state.question["level"]
    st.session_state.level_correct[level] += 1
    if st.session_state.level_correct[level] == LEVEL_GOAL and level not in st.session_state.levels_done:
        st.session_state.levels_done.add(level)
        st.session_state.xp += 30
        toast(t("toast_level", n=level))
        if mem:
            today = date.today().isoformat()
            save_memory(mem, f"Level progress: the student completed Level {level} ({LEVELS[level]['en']}) "
                             f"of MistakeMate on {today} with {LEVEL_GOAL} correct answers.")
            save_memory(get_client().space(BATCH_SPACE),
                        f"[{student}] [L{level}] [level] On {today}, student {student} completed Level {level} "
                        f"({LEVELS[level]['en']}).")
        return True
    return False


def save_score(student):
    """Keep this session's score in memory: one note per session, updated after every answer."""
    s = st.session_state.score
    total = s["right"] + s["wrong"]
    pct = round(100 * s["right"] / total) if total else 0
    when = datetime.now().strftime("%Y-%m-%d %H:%M")
    sentence = (f"Practice session score: on {when} {student} answered {total} questions with "
                f"{s['right']} correct and {s['wrong']} wrong ({pct}% accuracy) and earned "
                f"{st.session_state.xp} XP.")
    sid = st.session_state.session_id
    nums = f"right={s['right']} wrong={s['wrong']}"            # first, so it is always in the note's title
    src = save_memory(get_client().space(space_id_for(student)), f"[score] {nums} | {sentence}",
                      external_id=f"score-{sid}", event="score", right=str(s["right"]), wrong=str(s["wrong"]))
    st.session_state.score_source = getattr(src, "id", None)
    save_memory(get_client().space(BATCH_SPACE), f"[{student}] [session] [score] {nums} | {sentence}",
                external_id=f"score-{space_id_for(student)}-{sid}", student=student, event="score",
                right=str(s["right"]), wrong=str(s["wrong"]))


def handle_answer(raw):
    answer_and_mark(raw)
    if st.session_state.memory_on and st.session_state.feedback and st.session_state.feedback[0] != "warn":
        try:
            save_score(st.session_state.student)
        except Exception:
            pass   # the score note is a bonus; never let it break the practice


def answer_and_mark(raw):
    q = st.session_state.question
    student = st.session_state.student
    answer = parse_answer(raw)
    if answer is None:
        st.session_state.feedback = ("warn", t("type_fraction"))
        return

    st.session_state.last = {"q": q, "yours": answer}
    qtext = question_text(q)
    qtext_en = question_text_en(q)
    target = q.get("target")
    mem = get_client().space(space_id_for(student)) if st.session_state.memory_on else None
    today = date.today().isoformat()
    topic_en = TOPICS[q["topic"]]["en"].lower()
    unit = f" {q['unit']}" if q.get("unit") else ""
    shown_q = q["expr"] if q["kind"] != "geo" else t("answer_word")

    if is_correct(q, answer):
        st.session_state.score["right"] += 1
        st.session_state.xp += 10
        st.session_state.fire += 1
        msg = t("correct", q=shown_q, ans=fmt(q["correct"]) + unit)
        if level_progress(mem, student):
            msg += "  \n" + t("level_complete_msg", n=q["level"])
        if target and target in st.session_state.open:
            st.session_state.streak[target] = st.session_state.streak.get(target, 0) + 1
            n = st.session_state.streak[target]
            if n >= MASTERY_STREAK:
                if mem:
                    with st.spinner(t("updating")):
                        retire_misconception(mem, target, student)
                st.session_state.open.remove(target)
                st.session_state.mastered_now.append(target)
                st.session_state.xp += 50
                toast(t("toast_mastered", b=badge_text(target)))
                st.session_state.feedback = ("mastered", msg + "  \n" + t("retired", name=mname(target))
                                             + "  \n" + badge_text(target) + "  +50 XP")
                return
            msg += "  \n" + t("streak", n=n, m=MASTERY_STREAK)
        st.session_state.feedback = ("ok", msg + "  \n+10 XP")
        return

    # Wrong answer
    st.session_state.score["wrong"] += 1
    st.session_state.xp += 2          # a little XP for trying
    st.session_state.fire = 0
    if target:
        st.session_state.streak[target] = 0
    code = diagnose(q, answer)
    head = t("not_quite", q=shown_q, ans=fmt(q["correct"]) + unit, yours=fmt(answer) + unit)
    if code:
        info = MISCONCEPTIONS[code]
        if mem:
            note = (f"Maths attempt on {today} (Level {q['level']}, {topic_en}): question \"{qtext_en}\", "
                    f"the student answered {fmt(answer)} (correct answer {fmt(q['correct'])}). {info['sentence']}")
            save_memory(mem, note, code)
            batch = get_client().space(BATCH_SPACE)
            save_memory(batch, f"[{student}] [{code}] [mistake] On {today}, student {student} answered "
                               f"\"{qtext_en}\" with {fmt(answer)} (Level {q['level']}, {topic_en}). "
                               f"{info['sentence']}",
                        code, student=student, event="mistake")
            toast(t("toast_saved", name=student, m=mname(code)))
        st.session_state.streak[code] = 0
        if code not in st.session_state.open:
            st.session_state.open.append(code)
        st.session_state.feedback = (
            "wrong", head + "  \n" + t("spotted", name=mname(code)) + " " + info["explain_" + lang()])
    else:
        if mem:
            save_memory(mem, f"Maths attempt on {today} (Level {q['level']}, {topic_en}): question "
                             f"\"{qtext_en}\", the student answered {fmt(answer)} "
                             f"(correct answer {fmt(q['correct'])}). Unclassified slip.")
        st.session_state.feedback = ("wrong", head + " " + t("check_working"))


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

# The teacher's class table needs the full screen width; the other pages look best centred.
_wide = st.session_state.get("view_radio") in (T["en"]["teacher"], T["bn"]["teacher"])
st.set_page_config(page_title="MistakeMate - learns from your mistakes", page_icon="🧠",
                   layout="wide" if _wide else "centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap');
h1, h2, h3, h4, p, li, label, input, textarea, .hero, .card, .qcard {
    font-family: 'Poppins', 'Segoe UI', sans-serif !important;}
#MainMenu, footer, [data-testid="stAppDeployButton"] {visibility: hidden;}
.block-container {padding-top: 2rem;}

.hero {background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%);
       color: white; padding: 26px 30px; border-radius: 22px; margin-bottom: 20px;
       box-shadow: 0 12px 30px rgba(79, 70, 229, .25); position: relative; overflow: hidden;}
.hero:after {content: "½ ⅓ ¾ ⅝"; position: absolute; right: 18px; bottom: -10px;
             font-size: 4.2rem; opacity: .14; font-weight: 800; letter-spacing: 6px;}
.hero h1 {color: white !important; margin: 0; font-size: 2.2rem; font-weight: 800; padding: 0;}
.hero p {margin: 6px 0 0 0; opacity: .93; font-size: 1.02rem;}

.cards {display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 8px 0 18px 0;}
.card {background: white; border: 1px solid #e0e7ff; border-radius: 18px; padding: 18px;
       box-shadow: 0 4px 14px rgba(30, 27, 75, .06); transition: transform .15s ease;}
.card:hover {transform: translateY(-4px); box-shadow: 0 10px 24px rgba(79, 70, 229, .15);}
.card .ic {font-size: 1.9rem;}
.card b {display: block; margin: 6px 0 4px 0; color: #1e1b4b;}
.card span {font-size: .86rem; color: #4b5563;}
.steps {display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 4px 0 10px 0;}
.step {background: #eef2ff; color: #3730a3; padding: 7px 14px; border-radius: 999px;
       font-size: .86rem; font-weight: 600;}
.arrow {color: #a5b4fc; font-weight: 800;}
@media (max-width: 700px) {.cards {grid-template-columns: 1fr;}}

.qcard {background: linear-gradient(180deg, #ffffff 0%, #eef2ff 100%); border: 2px solid #c7d2fe;
        color: #1e1b4b; padding: 28px; border-radius: 22px; text-align: center; margin: 10px 0 14px 0;
        box-shadow: 0 8px 24px rgba(79, 70, 229, .12);}
.qcard .meta {font-size: .88rem; color: #4338ca; font-weight: 600; margin-bottom: 10px;}
.qcard .q {font-size: 2.6rem; font-weight: 800; letter-spacing: 2px;}
.target {display: inline-block; background: #fef3c7; color: #92400e; border-radius: 999px;
         padding: 3px 12px; margin-left: 6px; font-size: .8rem;}

.avatar {display: inline-flex; width: 44px; height: 44px; border-radius: 50%;
         background: linear-gradient(135deg, #6366f1, #db2777); color: white; font-weight: 800;
         align-items: center; justify-content: center; font-size: 1.1rem; margin-right: 10px;
         vertical-align: middle; font-family: 'Poppins', sans-serif;}
.who {font-size: 1.25rem; font-weight: 700; vertical-align: middle; color: #1e1b4b;
      font-family: 'Poppins', sans-serif;}

.badge {display: inline-block; padding: 3px 12px; border-radius: 999px;
        font-size: .8rem; font-weight: 700; margin-left: 6px;}
.b-open {background: #fee2e2; color: #991b1b;}
.b-done {background: #dcfce7; color: #166534;}
.medal {display: inline-block; background: linear-gradient(135deg, #fde68a, #f59e0b); color: #78350f;
        border-radius: 14px; padding: 8px 14px; margin: 4px 6px 4px 0; font-weight: 700;
        box-shadow: 0 4px 10px rgba(245, 158, 11, .3); font-family: 'Poppins', sans-serif;}
.memchip {display: inline-block; background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0;
          border-radius: 999px; padding: 4px 12px; font-size: .82rem; font-weight: 600;}
.memchip.off {background: #f3f4f6; color: #4b5563; border-color: #d1d5db;}

/* ---------- Sidebar: dark, professional theme ---------- */
[data-testid="stSidebar"] {background: linear-gradient(180deg, #161334 0%, #1e1b4b 55%, #2a1650 100%) !important;
                           border-right: 1px solid rgba(255, 255, 255, .06);}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span {color: #e0e7ff;}
.sb-brand, .sb-label, .sb-user, .sb-foot {font-family: 'Poppins', 'Segoe UI', sans-serif !important;}
[data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg, [data-testid="stSidebar"] [data-testid="stTooltipHoverTarget"] svg
    {stroke: #a5b4fc; color: #a5b4fc;}
[data-testid="stSidebarHeader"] {padding-bottom: 0; height: 2.6rem; min-height: 0;}
[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarCollapseButton"] span {color: #a5b4fc !important;}
[data-testid="stSidebarUserContent"] {padding-top: 0;}
[data-testid="stSidebar"] hr {border-color: rgba(255, 255, 255, .08) !important; margin: 12px 0;}

.sb-brand {display: flex; align-items: center; gap: 12px; padding: 4px 4px 18px 4px; margin-bottom: 6px;
           border-bottom: 1px solid rgba(255, 255, 255, .08);}
.sb-brand img {width: 46px; height: 46px; border-radius: 13px; box-shadow: 0 6px 18px rgba(139, 92, 246, .45);}
.sb-name {font-size: 1.32rem; font-weight: 800; color: #ffffff; letter-spacing: -.2px; line-height: 1.15;}
.sb-name span {background: linear-gradient(90deg, #f472b6, #fbbf24); -webkit-background-clip: text;
               background-clip: text; color: transparent !important;}
.sb-tag {font-size: .74rem; color: #a5b4fc !important; font-weight: 500; margin-top: 2px;}
.sb-label {font-size: .68rem; font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase;
           color: #818cf8 !important; margin: 16px 0 6px 6px;}

/* Menu: radio buttons turned into navigation rows */
.st-key-view_radio, .st-key-view_radio [data-testid="stRadio"], .st-key-view_radio [role="radiogroup"],
.st-key-view_radio [role="radiogroup"] > div {width: 100% !important;}
.st-key-view_radio [role="radiogroup"] {gap: 4px;}
.st-key-view_radio [data-testid="stWidgetLabel"] {display: none;}
.st-key-view_radio [role="radiogroup"] label {width: 100%; padding: 10px 14px; margin: 0 !important; border-radius: 12px;
    cursor: pointer; border-left: 3px solid transparent; transition: background .15s ease;}
.st-key-view_radio [role="radiogroup"] label:hover {background: rgba(255, 255, 255, .06);}
.st-key-view_radio [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg, rgba(99, 102, 241, .45), rgba(139, 92, 246, .18));
    border-left-color: #a78bfa; box-shadow: 0 4px 14px rgba(0, 0, 0, .25);}
.st-key-view_radio [role="radiogroup"] label p {font-size: .98rem; font-weight: 500; color: #c7d2fe !important;}
.st-key-view_radio [role="radiogroup"] label:has(input:checked) p {color: #ffffff !important; font-weight: 700;}
/* hide the round radio dots (new and older Streamlit versions) */
.st-key-view_radio [data-testid="stRadioOption"] > div > div:first-child,
.st-key-view_radio label[data-baseweb="radio"] > div:first-child {display: none !important;}

/* Language: a two-button segmented switch */
.st-key-lang_radio, .st-key-lang_radio [data-testid="stRadio"] {width: 100% !important;}
.st-key-lang_radio [data-testid="stWidgetLabel"] p {font-size: .8rem; color: #a5b4fc !important;}
.st-key-lang_radio [role="radiogroup"] {display: flex; flex-wrap: nowrap; gap: 4px; width: 100%; padding: 4px;
    background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .08); border-radius: 12px;}
.st-key-lang_radio [role="radiogroup"] > div {flex: 1;}
.st-key-lang_radio [role="radiogroup"] label {flex: 1; width: 100%; justify-content: center; margin: 0 !important;
    padding: 6px 8px; border-radius: 9px; cursor: pointer;}
.st-key-lang_radio [role="radiogroup"] label > div {justify-content: center; width: 100%;}
.st-key-lang_radio [role="radiogroup"] label:has(input:checked) {background: linear-gradient(135deg, #6366f1, #8b5cf6);
    box-shadow: 0 3px 10px rgba(99, 102, 241, .45);}
.st-key-lang_radio [role="radiogroup"] label p {font-weight: 600; font-size: .88rem; color: #c7d2fe !important;}
.st-key-lang_radio [role="radiogroup"] label:has(input:checked) p {color: #ffffff !important;}
.st-key-lang_radio [data-testid="stRadioOption"] > div > div:first-child,
.st-key-lang_radio label[data-baseweb="radio"] > div:first-child {display: none !important;}

/* Memory switch card */
.st-key-sb_memory {background: rgba(255, 255, 255, .05); border: 1px solid rgba(255, 255, 255, .09);
                   border-radius: 14px; padding: 12px 12px 10px 12px; gap: 8px;}
.st-key-sb_memory [data-testid="stWidgetLabel"] p, .st-key-sb_memory label p {color: #ffffff !important; font-weight: 600;}
.st-key-sb_memory svg, .st-key-sb_memory .stTooltipIcon button {color: #a5b4fc;}
.st-key-sb_memory label:not(:has(input:checked)) > span + div {background: rgba(255, 255, 255, .28) !important;}
[data-testid="stSidebar"] .memchip {background: rgba(16, 185, 129, .14); color: #6ee7b7 !important;
                                    border-color: rgba(52, 211, 153, .35);}
[data-testid="stSidebar"] .memchip.off {background: rgba(255, 255, 255, .06); color: #cbd5e1 !important;
                                        border-color: rgba(255, 255, 255, .15);}

/* "Practising now" student card */
.sb-user {display: flex; align-items: center; gap: 10px; background: rgba(255, 255, 255, .05);
          border: 1px solid rgba(255, 255, 255, .09); border-radius: 14px; padding: 10px 12px; margin-top: 6px;}
.sb-user .avatar {width: 38px; height: 38px; font-size: .95rem; margin: 0;}
.sb-user .nm {color: #ffffff !important; font-weight: 700; font-size: .95rem; line-height: 1.2;}
.sb-user .sub {color: #a5b4fc !important; font-size: .74rem;}

.sb-foot {font-size: .72rem; color: #8b8fc7 !important; line-height: 1.5; padding: 4px 6px 0 6px;}
.sb-foot b {color: #c7d2fe !important; font-weight: 600;}
.hero.teal {background: linear-gradient(135deg, #0f766e 0%, #059669 55%, #65a30d 100%);
            box-shadow: 0 12px 30px rgba(5, 150, 105, .25);}
.hero.amber {background: linear-gradient(135deg, #c2410c 0%, #ea580c 50%, #db2777 100%);
             box-shadow: 0 12px 30px rgba(234, 88, 12, .25);}
.b-hist {background: #f3f4f6; color: #4b5563;}

.stats {display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 6px 0 18px 0;}
.stat {background: white; border-radius: 16px; padding: 14px 16px; border-top: 4px solid var(--c);
       box-shadow: 0 4px 14px rgba(30, 27, 75, .07); font-family: 'Poppins', sans-serif;}
.stat .l {font-size: .74rem; color: #6b7280; font-weight: 600; text-transform: uppercase; letter-spacing: .4px;}
.stat .v {font-size: 1.8rem; font-weight: 800; color: #1e1b4b; line-height: 1.25;}
.stat .v.small {font-size: 1rem; padding-top: 8px;}

.rwrap {overflow-x: auto; border-radius: 18px; background: white; border: 1px solid #fed7aa;
        box-shadow: 0 8px 24px rgba(30, 27, 75, .08); margin: 6px 0 8px 0;}
table.rtable {border-collapse: collapse; width: 100%; font-family: 'Poppins', sans-serif; font-size: .84rem;}
.rtable th {background: var(--hc, linear-gradient(135deg, #ea580c, #db2777)); color: white; padding: 10px 8px;
            text-align: center; font-weight: 600; white-space: normal; line-height: 1.25;
            min-width: 78px; max-width: 120px; font-size: .8rem;}
.rtable th:first-child, .rtable td:first-child {text-align: left; padding-left: 16px;}
.rtable td {padding: 9px 6px; text-align: center; border-bottom: 1px solid #ffedd5; white-space: nowrap;}
.rtable td:first-child {font-weight: 600; color: #1e1b4b;}
.rtable tr:nth-child(even) td {background: #fffaf5;}
.rtable tr:hover td {background: #ffedd5;}
.mini-av {display: inline-flex; width: 30px; height: 30px; border-radius: 50%; color: white;
          background: linear-gradient(135deg, #f97316, #db2777); font-weight: 700; font-size: .78rem;
          align-items: center; justify-content: center; margin-right: 8px; vertical-align: middle;}
.pill {display: inline-block; padding: 3px 10px; border-radius: 999px; font-weight: 700; font-size: .76rem;}
.p-open {background: #fee2e2; color: #b91c1c;}
.p-done {background: #dcfce7; color: #15803d;}
.p-none {color: #cbd5e1; font-weight: 700;}
.num {font-weight: 800; font-size: 1rem;}
.num.red {color: #dc2626;} .num.green {color: #16a34a;}
.legend {font-size: .8rem; color: #6b7280; margin: 4px 0 14px 0;}
.chip-warn {display: inline-block; background: #fff7ed; border: 1px solid #fdba74; color: #9a3412;
            border-radius: 999px; padding: 5px 12px; margin: 3px 6px 3px 0; font-weight: 600; font-size: .85rem;}

.jgrid {display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 6px 0 18px 0;}
.jcard {background: white; border-radius: 16px; padding: 14px 16px; border-left: 5px solid var(--c);
        box-shadow: 0 4px 14px rgba(30, 27, 75, .07); font-family: 'Poppins', sans-serif; color: #1e1b4b;}
.jcard .meta {font-size: .8rem; color: #6b7280; margin-top: 6px;}

.tl {position: relative; margin: 10px 0 10px 10px; padding-left: 28px; border-left: 3px solid #a7f3d0;}
.tl-item {position: relative; margin-bottom: 14px;}
.tl-dot {position: absolute; left: -39px; top: 16px; width: 18px; height: 18px; border-radius: 50%;
         background: var(--c); border: 3px solid white; box-shadow: 0 0 0 2px var(--c);}
.tl-card {background: white; border-radius: 14px; padding: 12px 16px; font-family: 'Poppins', sans-serif;
          box-shadow: 0 4px 14px rgba(30, 27, 75, .07); color: #1e1b4b; border-left: 4px solid var(--c);}
.tl-head {display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
          margin-bottom: 4px;}
.tl-date {font-size: .8rem; color: #6b7280; font-weight: 600;}
.tl-card ul {margin: 6px 0 0 0; padding-left: 18px;}
.tl-card li {font-size: .85rem; color: #374151;}
.tl-item.hist .tl-card {opacity: .7;}
.blist {background: white; border-radius: 18px; padding: 16px 20px; margin: 6px 0 18px 0;
        box-shadow: 0 4px 14px rgba(30, 27, 75, .07); font-family: 'Poppins', sans-serif;}
.brow {display: grid; grid-template-columns: 300px 1fr 40px; gap: 14px; align-items: center; margin: 9px 0;}
.bname {font-size: .86rem; font-weight: 600; color: #1e1b4b;}
.btrack {background: #ffedd5; border-radius: 999px; height: 14px; overflow: hidden;}
.bfill {background: linear-gradient(90deg, #f97316, #db2777); height: 100%; border-radius: 999px;}
.bnum {font-weight: 800; color: #c2410c; text-align: right;}
@media (max-width: 700px) {.brow {grid-template-columns: 1fr 60px 30px;}}
.lvl {background: white; border-radius: 18px; padding: 14px 14px 10px 14px; min-height: 182px;
      border: 2px solid #ede9fe; border-top: 6px solid var(--c); font-family: 'Poppins', sans-serif;
      box-shadow: 0 4px 14px rgba(30, 27, 75, .06); transition: transform .15s ease; color: #1e1b4b;
      margin-bottom: 8px;}
.lvl:hover {transform: translateY(-3px);}
.lvl.sel {border-color: var(--c); box-shadow: 0 10px 26px rgba(30, 27, 75, .16);}
.lvtop {display: flex; justify-content: space-between; align-items: center;}
.lvicon {font-size: 1.7rem;}
.lvnum {font-size: .72rem; font-weight: 800; color: var(--c); text-transform: uppercase; letter-spacing: .6px;}
.lvl b {display: block; margin-top: 4px; font-size: .98rem; line-height: 1.25;}
.lvdesc {font-size: .76rem; color: #6b7280; margin: 2px 0 6px 0; min-height: 34px;}
.stars {color: #f59e0b; font-size: 1rem; letter-spacing: 2px;}
.fix {display: inline-block; background: #fee2e2; color: #b91c1c; border-radius: 999px; padding: 2px 9px;
      font-size: .72rem; font-weight: 700; margin-top: 4px;}
.lvdone {display: inline-block; background: #fef3c7; color: #92400e; border-radius: 999px; padding: 2px 9px;
         font-size: .72rem; font-weight: 700; margin: 4px 4px 0 0;}
.qcard {border-top: 6px solid var(--c, #6366f1) !important;}
.qcard .q.word {font-size: 1.15rem; font-weight: 600; letter-spacing: 0; line-height: 1.55; margin-bottom: 6px;}
.formula {background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; border-radius: 12px;
          padding: 10px 14px; margin: 4px 0 10px 0; font-family: 'Poppins', sans-serif;}
table.colcalc {border-collapse: collapse; margin: 4px 0 12px 0; font-family: 'Courier New', monospace;
               font-size: 1.5rem; font-weight: 700; color: #1e1b4b; background: white; border-radius: 12px;}
table.colcalc td {width: 30px; text-align: center; padding: 0 2px; border: none;}
table.colcalc td.mk {font-size: .85rem; color: #dc2626; height: 16px;}
table.colcalc tr.res td {border-top: 3px solid #1e1b4b; color: #059669;}
.trophy {display: inline-block; background: #fef3c7; color: #92400e; border-radius: 999px; padding: 1px 7px;
         font-size: .74rem; font-weight: 700; margin: 0 2px;}
.rtable th .lv {font-size: .66rem; font-weight: 500; opacity: .85; margin-top: 2px;}
.rtable th.lvh {background: var(--c); min-width: 120px; max-width: 200px;}
.rtable td.lvcell {white-space: normal; text-align: left; min-width: 120px; max-width: 200px; vertical-align: top;}
.rtable td.lvcell .pill, .rtable td.lvcell .trophy {margin: 2px 4px 2px 0; white-space: normal; line-height: 1.3;}
.rtable td.lvcell .pill {font-size: .72rem; padding: 2px 8px;}
.sbars {background: white; border-radius: 18px; padding: 14px 18px; margin: 6px 0 18px 0;
        box-shadow: 0 4px 14px rgba(30, 27, 75, .07); font-family: 'Poppins', sans-serif;}
.srow {display: grid; grid-template-columns: 70px 1fr 52px 150px; gap: 12px; align-items: center; margin: 8px 0;}
.sdate {font-size: .82rem; font-weight: 600; color: #6b7280;}
.strack {display: flex; height: 16px; border-radius: 999px; overflow: hidden; background: #f3f4f6;}
.sright {background: linear-gradient(90deg, #34d399, #10b981);}
.swrong {background: linear-gradient(90deg, #fca5a5, #ef4444);}
.spct {font-weight: 800; text-align: right;}
.snum {font-size: .78rem; color: #6b7280;}
@media (max-width: 700px) {.srow {grid-template-columns: 52px 1fr 44px;} .snum {display: none;}}
.accpill {display: inline-block; background: var(--c); color: white; border-radius: 999px; padding: 2px 10px;
          font-weight: 800; font-size: .8rem;}
.accsub {font-size: .68rem; color: #9ca3af; margin-top: 2px;}
@media (max-width: 700px) {.stats {grid-template-columns: repeat(2, 1fr);} .jgrid {grid-template-columns: 1fr;}}
</style>
""", unsafe_allow_html=True)


HERO_ICON = {"amber": "users", "teal": "trend", "": "target"}


def hero(title, subtitle, cls=""):
    """Page header: one style for every page, a line icon instead of an emoji."""
    title = re.sub(r"^[^\w(]+", "", re.sub(r"\s*[^\w\s()'-]+$", "", title)).strip()
    title = f'<span class="hico">{class_practice.icon(HERO_ICON.get(cls, "target"), 30, "white", 2)}</span>{title}'
    st.markdown(f'<div class="hero {cls}"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def initials(name):
    name = re.sub(r"\s*\(MM-\d{4,6}\)$", "", name or "")
    return "".join(w[0] for w in name.split()[:2]).upper() or "?"


PAGE_BG = {   # one calm background everywhere (design system)
    "student": "#f6f7fb", "progress": "#f6f7fb", "teacher": "#f6f7fb", "classwise": "#f6f7fb",
}



DESIGN_CSS = """<style>
/* ===== MistakeMate design system: one purple, meaning colours, one font, same corners / spacing / shadows ===== */
:root {--mm-brand: #4f46e5; --mm-brand-2: #6d28d9; --mm-ink: #101828; --mm-muted: #475467; --mm-line: #e6e8f2;
       --mm-radius: 16px; --mm-shadow: 0 1px 2px rgba(16,24,40,.04), 0 4px 12px rgba(16,24,40,.05);}
.stMain h1, .stMain h2, .stMain h3 {color: var(--mm-ink); letter-spacing: -.01em;}
.stMain h3 {font-size: 1.25rem !important; font-weight: 700 !important;}
.hero, .hero.blue, .hero.teal, .hero.amber {background: linear-gradient(120deg, #312e81 0%, #4f46e5 55%, #6d28d9 100%) !important;
       border-radius: 20px !important; box-shadow: 0 10px 30px rgba(79, 70, 229, .18) !important; padding: 26px 30px !important;}
.hero:after, .hero.blue:after {opacity: .10 !important;}
.hero h1 {font-size: 1.9rem !important; display: flex !important; align-items: center; gap: 14px;}
.hero .hico {margin-right: 14px;}
.stMain button[kind="primary"]:disabled {background: #c7d2fe !important; border-color: #c7d2fe !important; color: white !important;}
.stMain button[kind="primary"]:disabled p {color: white !important;}
.hero .hico {display: inline-flex; width: 48px; height: 48px; border-radius: 14px; background: rgba(255,255,255,.16);
             align-items: center; justify-content: center; flex: 0 0 48px;}
.stMain button[kind="primary"] {background: var(--mm-brand) !important; border-color: var(--mm-brand) !important;
       border-radius: 10px !important; box-shadow: 0 1px 2px rgba(16,24,40,.08);}
.stMain button[kind="primary"]:hover {background: #4338ca !important; border-color: #4338ca !important;}
.stMain button[kind="secondary"] {border-radius: 10px !important;}
.stMain [data-testid="stExpander"] details, .stMain [data-testid="stVerticalBlockBorderWrapper"] {border-radius: var(--mm-radius) !important;}
.stMain [role="tablist"] {gap: 6px; border-bottom: 1px solid var(--mm-line);}
.stMain [role="tab"] {padding: 10px 14px !important; border-radius: 10px 10px 0 0;}
.stMain [role="tab"][aria-selected="true"] p {color: var(--mm-brand) !important; font-weight: 700;}
.stMain [data-baseweb="tab-highlight"] {background: var(--mm-brand) !important;}
.stat, .card, .tr-kpi {border-radius: var(--mm-radius) !important; box-shadow: var(--mm-shadow) !important;}
.empty {display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; background: white;
        border: 1px dashed #c7d2fe; border-radius: var(--mm-radius); padding: 28px 16px; color: var(--mm-muted); margin: 8px 0 16px 0;}
.empty b {color: var(--mm-ink); font-size: 1.05rem;}
.who-chip {display: flex; align-items: center; gap: 10px; background: white; border: 1px solid var(--mm-line);
        border-radius: 14px; padding: 8px 14px; box-shadow: var(--mm-shadow);}
.who-chip .avatar {width: 32px; height: 32px; font-size: .8rem;}
.who-chip .sid, .sidpill {background: #eef2ff; color: #4338ca; border-radius: 999px; padding: 2px 10px; font-weight: 700;
        font-size: .8rem; font-family: ui-monospace, Menlo, Consolas, monospace;}
.newid {background: linear-gradient(120deg, #312e81, #4f46e5); color: white; border-radius: 16px; padding: 16px 20px; margin: 8px 0;}
.newid .l {font-size: .8rem; opacity: .85; text-transform: uppercase; letter-spacing: 1px;}
.newid .v {font-size: 2.2rem; font-weight: 800; letter-spacing: 2px; font-family: ui-monospace, Menlo, Consolas, monospace;}
.newid .w {font-size: .9rem; opacity: .95;}
.login-h {font-weight: 700; font-size: 1.05rem; color: var(--mm-ink);}
[class*="_loginbox"] [data-testid="stForm"] input[type="text"] {font-size: 1rem !important; text-align: left !important;
        font-weight: 500 !important;}
/* sidebar menu: line icons */
.st-key-view_radio [role="radiogroup"] label p::before {content: ""; display: inline-block; width: 18px; height: 18px;
       margin-right: 10px; vertical-align: -3px; background-color: currentColor; -webkit-mask-size: contain; mask-size: contain;
       -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;}
.st-key-view_radio [role="radiogroup"] > div:nth-child(1) label p::before {-webkit-mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M2%203h6a4%204%200%200%201%204%204v14a3%203%200%200%200-3-3H2z%22/%3E%3Cpath%20d%3D%22M22%203h-6a4%204%200%200%200-4%204v14a3%203%200%200%201%203-3h7z%22/%3E%3C/svg%3E"); mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M2%203h6a4%204%200%200%201%204%204v14a3%203%200%200%200-3-3H2z%22/%3E%3Cpath%20d%3D%22M22%203h-6a4%204%200%200%200-4%204v14a3%203%200%200%201%203-3h7z%22/%3E%3C/svg%3E");}
.st-key-view_radio [role="radiogroup"] > div:nth-child(2) label p::before {-webkit-mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%2212%22%20r%3D%2210%22/%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%2212%22%20r%3D%226%22/%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%2212%22%20r%3D%222%22/%3E%3C/svg%3E"); mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%2212%22%20r%3D%2210%22/%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%2212%22%20r%3D%226%22/%3E%3Ccircle%20cx%3D%2212%22%20cy%3D%2212%22%20r%3D%222%22/%3E%3C/svg%3E");}
.st-key-view_radio [role="radiogroup"] > div:nth-child(3) label p::before {-webkit-mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpolyline%20points%3D%2222%207%2013.5%2015.5%208.5%2010.5%202%2017%22/%3E%3Cpolyline%20points%3D%2216%207%2022%207%2022%2013%22/%3E%3C/svg%3E"); mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpolyline%20points%3D%2222%207%2013.5%2015.5%208.5%2010.5%202%2017%22/%3E%3Cpolyline%20points%3D%2216%207%2022%207%2022%2013%22/%3E%3C/svg%3E");}
.st-key-view_radio [role="radiogroup"] > div:nth-child(4) label p::before {-webkit-mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M16%2021v-2a4%204%200%200%200-4-4H6a4%204%200%200%200-4%204v2%22/%3E%3Ccircle%20cx%3D%229%22%20cy%3D%227%22%20r%3D%224%22/%3E%3Cpath%20d%3D%22M22%2021v-2a4%204%200%200%200-3-3.87%22/%3E%3Cpath%20d%3D%22M16%203.13a4%204%200%200%201%200%207.75%22/%3E%3C/svg%3E"); mask-image: url("data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22black%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M16%2021v-2a4%204%200%200%200-4-4H6a4%204%200%200%200-4%204v2%22/%3E%3Ccircle%20cx%3D%229%22%20cy%3D%227%22%20r%3D%224%22/%3E%3Cpath%20d%3D%22M22%2021v-2a4%204%200%200%200-3-3.87%22/%3E%3Cpath%20d%3D%22M16%203.13a4%204%200%200%201%200%207.75%22/%3E%3C/svg%3E");}
/* phone */
@media (max-width: 640px) {
  .block-container {padding-left: 1rem !important; padding-right: 1rem !important; padding-top: 3rem !important;}
  .hero {padding: 20px !important;} .hero h1 {font-size: 1.4rem !important;} .hero p {font-size: .9rem !important;}
  .hero .hico {width: 38px; height: 38px; flex-basis: 38px;}
}
</style>"""


def page_theme(section):
    """A different background for each section of the app."""
    st.markdown(f"""<style>
.stApp, [data-testid="stAppViewContainer"] {{background: {PAGE_BG[section]} !important;}}
[data-testid="stHeader"] {{background: transparent;}}
.block-container {{max-width: {1280 if section == "teacher" else 1080}px; padding-left: 2rem; padding-right: 2rem;}}
</style>""", unsafe_allow_html=True)
    st.markdown(DESIGN_CSS, unsafe_allow_html=True)


def stats_html(items):
    """items = [(label, value, colour)] -> a row of stat cards."""
    cards = "".join(
        f'<div class="stat" style="--c:{c}"><div class="l">{html.escape(str(label))}</div>'
        f'<div class="v{" small" if len(str(v)) > 6 else ""}">{html.escape(str(v))}</div></div>'
        for label, v, c in items)
    return f'<div class="stats">{cards}</div>'


def motivation(name, pct):
    """Praise or a firm push, depending on the score. Returns (style, message)."""
    if pct >= 90:
        return "success", t("mot_90", name=name)
    if pct >= 75:
        return "success", t("mot_75", name=name)
    if pct >= 50:
        return "warning", t("mot_50", name=name)
    return "error", t("mot_low", name=name)


def show_message(style, msg):
    {"success": st.success, "warning": st.warning, "error": st.error, "info": st.info}[style](msg)


def pct_colour(pct):
    return "#10b981" if pct >= 75 else "#f59e0b" if pct >= 50 else "#ef4444"


def ring_svg(pct, label):
    """A donut chart showing a percentage."""
    r, c = 52, 2 * 3.14159 * 52
    col = pct_colour(pct)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="150" height="150" viewBox="0 0 150 150">'
           f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="#e5e7eb" stroke-width="16"/>'
           f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="{col}" stroke-width="16" stroke-linecap="round"'
           f' stroke-dasharray="{c * pct / 100:.1f} {c:.1f}" transform="rotate(-90 75 75)"/>'
           f'<text x="75" y="80" text-anchor="middle" font-family="Poppins, Segoe UI, sans-serif" font-size="28"'
           f' font-weight="800" fill="#1e1b4b">{pct}%</text>'
           f'<text x="75" y="100" text-anchor="middle" font-family="Poppins, Segoe UI, sans-serif" font-size="9.5"'
           f' font-weight="600" fill="#6b7280">{html.escape(label)}</text></svg>')
    return svg_img(svg, 170)


def session_bars_html(scores):
    rows = []
    for sc in scores[-10:]:                      # the last 10 sessions
        total = sc["right"] + sc["wrong"]
        if not total:
            continue
        pct = round(100 * sc["right"] / total)
        rows.append(
            f'<div class="srow"><div class="sdate">{html.escape(nice_time(sc["ts"]).split(",")[0][:6])}</div>'
            f'<div class="strack"><div class="sright" style="width:{100 * sc["right"] / total:.0f}%"></div>'
            f'<div class="swrong" style="width:{100 * sc["wrong"] / total:.0f}%"></div></div>'
            f'<div class="spct" style="color:{pct_colour(pct)}">{pct}%</div>'
            f'<div class="snum">{html.escape(t("right_wrong", r=sc["right"], w=sc["wrong"]))}</div></div>')
    return f'<div class="sbars">{"".join(rows)}</div>'


def render_progress(name):
    """The full progress report of one student: stats, badges, mistake journey and memory timeline."""
    mem = get_client().space(space_id_for(name))
    with st.spinner(t("loading_progress")):
        rows = student_progress(mem)
        scores = session_scores(mem)
    # The session happening right now always counts, even before Geniffy has finished learning it
    live = st.session_state.get("score", {})
    if (st.session_state.get("student", "").lower() == name.lower() and st.session_state.get("memory_on")
            and live.get("right", 0) + live.get("wrong", 0)):
        mine = st.session_state.get("score_source")
        started = parse_ts(st.session_state.get("session_started", ""))
        # drop Geniffy's (possibly older) copy of this same session, so it is not counted twice
        scores = [sc for sc in scores if not ((mine and sc.get("sid") == mine)
                                              or (started and parse_ts(sc["ts"]) and parse_ts(sc["ts"]) >= started))]
        scores.append({"right": live["right"], "wrong": live["wrong"],
                       "ts": datetime.now().astimezone().isoformat(), "sid": mine})
    scores = [sc for sc in scores if sc["right"] + sc["wrong"]]
    with st.spinner(t("loading_progress")):
        levels = completed_levels(mem)
    st.markdown(f'<span class="avatar">{html.escape(initials(name))}</span>'
                f'<span class="who">{html.escape(t("progress_title", name=name))}</span>',
                unsafe_allow_html=True)
    st.write("")
    if not rows and not scores:
        st.info(t("no_progress"))
        return

    # ----- Scores: ring, stats, message, chart (shown even with zero mistakes) -----
    if scores:
        right = sum(sc["right"] for sc in scores)
        answered = sum(sc["right"] + sc["wrong"] for sc in scores)
        pct = round(100 * right / answered)
        pcts = [round(100 * sc["right"] / (sc["right"] + sc["wrong"])) for sc in scores]
        c_ring, c_stats = st.columns([1, 3], vertical_alignment="center")
        with c_ring:
            st.markdown(ring_svg(pct, t("p_overall")), unsafe_allow_html=True)
        with c_stats:
            st.markdown(stats_html([
                (t("p_sessions"), len(scores), "#6366f1"),
                (t("p_questions"), answered, "#0ea5e9"),
                (t("p_best"), f"{max(pcts)}%", "#10b981"),
                (t("levels_stat"), len(levels), "#f59e0b"),
            ]), unsafe_allow_html=True)
        show_message(*motivation(name, pct))
        if len(pcts) >= 2:
            d = pcts[-1] - pcts[-2]
            st.info(t("trend_up", d=d) if d >= 5 else t("trend_down", d=-d) if d <= -5 else t("trend_same"))
        st.subheader(t("p_chart"))
        st.markdown(session_bars_html(scores), unsafe_allow_html=True)

    if not rows:
        st.success(t("p_no_mistakes"))
        return
    st.subheader(t("p_mistakes"))

    # Summarise each misconception from its memories
    summary = {}
    for r in rows:
        s = summary.setdefault(r["code"], {"open": False, "mastered": False, "times": 0,
                                           "first": "", "done_on": ""})
        if r["mastered"]:
            s["done_on"] = max(s["done_on"], r["ts"])
        else:
            s["times"] += 1
            s["first"] = min(s["first"] or r["ts"], r["ts"])
        if r["status"] == "current":
            s["mastered" if r["mastered"] else "open"] = True
    done_codes = [c for c, s in summary.items() if s["mastered"] and not s["open"]]

    st.markdown(stats_html([
        (t("m_open"), sum(1 for s in summary.values() if s["open"]), "#ef4444"),
        (t("m_mastered"), len(done_codes), "#10b981"),
        (t("levels_stat"), len(levels), "#f59e0b"),
        (t("r_total"), sum(s["times"] for s in summary.values()), "#6366f1"),
    ]), unsafe_allow_html=True)

    st.subheader(t("badges"))
    if done_codes:
        st.markdown("".join(f'<span class="medal">{badge_text(c)}</span>' for c in done_codes),
                    unsafe_allow_html=True)
    else:
        st.caption(t("no_badges"))

    # Mistake journey cards
    st.subheader(t("journey"))
    cards = []
    for code, s in summary.items():
        is_open = s["open"]
        pill = (f'<span class="badge b-open">{t("open_label")}</span>' if is_open
                else f'<span class="badge b-done">{t("mastered_label")}</span>')
        meta = f"{t('first_seen')}: {nice_time(s['first']).split(',')[0] if s['first'] else '-'}" \
               f" · {t('times')}: {s['times']}"
        if s["done_on"] and not is_open:
            meta += f" · {t('mastered_on')}: {nice_time(s['done_on']).split(',')[0]}"
        icon = "🎯" if is_open else BADGES[code][0]
        cards.append(f'<div class="jcard" style="--c:{"#ef4444" if is_open else "#10b981"}">'
                     f'{icon} <b>{html.escape(mname(code))}</b> {pill}'
                     f'<div class="meta">{html.escape(meta)}</div></div>')
    st.markdown(f'<div class="jgrid">{"".join(cards)}</div>', unsafe_allow_html=True)

    # Memory timeline: one card per saved note, newest first
    st.subheader(t("timeline"))
    groups = {}
    for r in rows:
        g = groups.setdefault(r["sid"], {"ts": r["ts"], "code": r["code"], "texts": [], "st": []})
        g["ts"] = max(g["ts"], r["ts"])
        if r["text"] not in g["texts"]:
            g["texts"].append(r["text"])
        g["st"].append((r["status"], r["mastered"]))
    items = []
    for g in sorted(groups.values(), key=lambda g: g["ts"], reverse=True):
        if any(stt == "current" and m for stt, m in g["st"]):
            cls, colour, label, pcls = "done", "#10b981", t("tl_done"), "b-done"
        elif any(stt == "current" for stt, _ in g["st"]):
            cls, colour, label, pcls = "open", "#ef4444", t("tl_open"), "b-open"
        else:
            cls, colour, label, pcls = "hist", "#9ca3af", t("tl_hist"), "b-hist"
        lis = "".join(f"<li>{html.escape(x)}</li>" for x in g["texts"])
        items.append(f'<div class="tl-item {cls}" style="--c:{colour}"><div class="tl-dot"></div>'
                     f'<div class="tl-card"><div class="tl-head"><span class="tl-date">🗓️ '
                     f'{html.escape(nice_time(g["ts"]))}</span><span class="badge {pcls}">{label}</span></div>'
                     f'<b>{html.escape(mname(g["code"]))}</b><ul>{lis}</ul></div></div>')
    st.markdown(f'<div class="tl">{"".join(items)}</div>', unsafe_allow_html=True)


def codes_of_level(n):
    """Every misconception that belongs to level n, in a fixed order."""
    return [c for c in MISCONCEPTIONS if level_of_topic(MISCONCEPTIONS[c]["topics"][0]) == n]


def used_codes(rows):
    """Only the misconceptions that at least one student has made, in level order."""
    return [c for c in MISCONCEPTIONS if any(r["cells"][c]["status"] != "none" for r in rows)]


def status_cell(cell):
    if cell["status"] == "open":
        return f'<td><span class="pill p-open">❌ ×{cell["n"]}</span></td>'
    if cell["status"] == "done":
        return f'<td><span class="pill p-done">✅ {t("pill_done")}</span></td>'
    return '<td><span class="p-none">—</span></td>'


def name_cell(r):
    return (f'<td><span class="mini-av">{html.escape(initials(r["name"]))}</span>'
            f'{html.escape(r["name"])}</td>')


def table_html(head_cells, body_rows, colour=None):
    head = "".join(head_cells)
    style = f' style="--hc:{colour}"' if colour else ""
    return (f'<div class="rwrap"><table class="rtable"{style}><thead><tr><th>{t("r_student")}</th>{head}</tr>'
            f'</thead><tbody>{"".join(body_rows)}</tbody></table></div>')


def report_overview_html(rows):
    """One column per level (all 4 levels always shown); each cell lists that student's mistakes."""
    head = [f'<th class="lvh" style="--c:{lv["colour"]}">{lv["icon"]} {t("level")} {n}'
            f'<div class="lv">{html.escape(lv[lang()])}</div></th>' for n, lv in LEVELS.items()]
    head += [f"<th>{t('r_acc')}</th>", f"<th>{t('r_open')}</th>", f"<th>{t('r_mastered')}</th>"]
    body = []
    for r in rows:
        cells = []
        for n in LEVELS:
            pills = []
            if n in r["levels"]:
                pills.append(f'<span class="trophy">🏆 {t("level_done")}</span>')
            for c in codes_of_level(n):
                cell = r["cells"][c]
                if cell["status"] == "open":
                    pills.append(f'<span class="pill p-open">❌ {html.escape(short(c))} ×{cell["n"]}</span>')
                elif cell["status"] == "done":
                    pills.append(f'<span class="pill p-done">✅ {html.escape(short(c))}</span>')
            cells.append(f'<td class="lvcell">{"".join(pills) or "<span class=p-none>—</span>"}</td>')
        acc = (f'<span class="accpill" style="--c:{pct_colour(r["acc"])}">{r["acc"]}%</span>'
               f'<div class="accsub">{r["answered"]} Q</div>' if r["acc"] is not None else "—")
        body.append(f"<tr>{name_cell(r)}{''.join(cells)}<td>{acc}</td>"
                    f'<td><span class="num red">{r["open"]}</span></td>'
                    f'<td><span class="num green">{r["done"]}</span></td></tr>')
    return table_html(head, body)


def report_level_html(rows, n):
    """Detailed table for one level: a column for EVERY misconception in that level."""
    codes = codes_of_level(n)
    head = [f"<th>{html.escape(short(c))}</th>" for c in codes]
    head += [f"<th>{t('r_open')}</th>", f"<th>{t('levels_col')}</th>"]
    body = []
    for r in rows:
        n_open = sum(1 for c in codes if r["cells"][c]["status"] == "open")
        done = f'<span class="trophy">🏆 {t("level_done")}</span>' if n in r["levels"] else "—"
        body.append(f"<tr>{name_cell(r)}{''.join(status_cell(r['cells'][c]) for c in codes)}"
                    f'<td><span class="num red">{n_open}</span></td><td>{done}</td></tr>')
    return table_html(head, body, LEVELS[n]["colour"])


def report_csv(rows):
    out = io.StringIO()
    w = csv.writer(out)
    codes = [c for n in LEVELS for c in codes_of_level(n)]
    w.writerow(["Student"] + [f"L{level_of_topic(MISCONCEPTIONS[c]['topics'][0])}: {SHORT[c][0]}" for c in codes]
               + ["Accuracy %", "Questions answered", "Open", "Mastered", "Levels done", "Last active"])
    for r in rows:
        status = []
        for c in codes:
            cell = r["cells"][c]
            status.append(f"still making it (x{cell['n']})" if cell["status"] == "open"
                          else "mastered" if cell["status"] == "done" else "")
        w.writerow([r["name"]] + status + ["" if r["acc"] is None else r["acc"], r["answered"],
                                           r["open"], r["done"], " ".join(f"L{n}" for n in sorted(r["levels"])),
                                           r["last"][:10]])
    return out.getvalue().encode("utf-8-sig")   # utf-8-sig so Excel shows Bengali names correctly


# The MistakeMate logo: an "M" on a purple tile with a gold tick (a mistake turned into a right answer)
LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#6366f1"/><stop offset=".55" stop-color="#8b5cf6"/><stop offset="1" stop-color="#ec4899"/>
</linearGradient></defs>
<rect width="48" height="48" rx="13" fill="url(#g)"/>
<path d="M12 33V15l12 12 12-12v18" fill="none" stroke="#fff" stroke-width="4.5"
      stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="38" cy="38" r="8.5" fill="#fbbf24" stroke="#1e1b4b" stroke-width="2.5"/>
<path d="M34.2 38.2l2.6 2.6 4.6-5" fill="none" stroke="#1e1b4b" stroke-width="2.4"
      stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""
LOGO_URI = "data:image/svg+xml;base64," + base64.b64encode(LOGO_SVG.encode("utf-8")).decode()

def sidebar_user():
    """The small 'Practising now' card in the sidebar: name, level and XP of the current student."""
    if st.session_state.get("student") and st.session_state.get("question"):
        who = st.session_state.student
        sb_user_slot.markdown(
            f'<div class="sb-user"><span class="avatar">{html.escape(initials(who))}</span>'
            f'<div><div class="nm">{html.escape(who)}</div>'
            f'<div class="sub">{t("sb_now")} · {t("level")} {st.session_state.get("level", 1)} · '
            f'{st.session_state.get("xp", 0)} {t("sb_xp")}</div></div></div>', unsafe_allow_html=True)


# The language switch sits lower in the sidebar, so read its value first: every label above it is translated
st.session_state.lang = "bn" if st.session_state.get("lang_radio") == "বাংলা" else "en"

with st.sidebar:
    # Brand: logo + app name + tagline
    st.markdown(f'<div class="sb-brand"><img src="{LOGO_URI}" alt="MistakeMate logo">'
                f'<div><div class="sb-name">Mistake<span>Mate</span></div>'
                f'<div class="sb-tag">{t("sb_tagline")}</div></div></div>', unsafe_allow_html=True)

    # Menu
    st.markdown(f'<div class="sb-label">{t("sb_menu")}</div>', unsafe_allow_html=True)
    # Practice by Class (Board -> Class -> Chapter) is the main page; the 4-level Mistake Coach comes next
    views = {t("classwise"): "classwise", t("student"): "student", t("progress"): "progress", t("teacher"): "teacher"}
    icons = {"student": "🎯  ", "classwise": "📚  ", "progress": "📈  ", "teacher": "👩‍🏫  "}
    view_label = st.radio(t("view"), list(views),
                          key="view_radio", label_visibility="collapsed")
    view = views[view_label]

    # Who is practising right now (filled in by sidebar_user() once a session has started)
    sb_user_slot = st.empty()

    # Settings: language + memory switch
    st.markdown(f'<div class="sb-label">{t("sb_prefs")}</div>', unsafe_allow_html=True)
    choice = st.radio("Language / ভাষা", ["English", "বাংলা"], horizontal=True, key="lang_radio",
                      label_visibility="collapsed")
    st.session_state.lang = "bn" if choice == "বাংলা" else "en"
    sidebar_user()
    with st.container(key="sb_memory"):
        memory_on = st.toggle(t("memory_toggle"), value=True, help=t("memory_help"))
        chip = f'<span class="memchip">{t("mem_on")}</span>' if memory_on else \
            f'<span class="memchip off">{t("mem_off")}</span>'
        st.markdown(chip, unsafe_allow_html=True)
    st.divider()
    st.markdown(f'<div class="sb-foot">{t("footer")}</div>', unsafe_allow_html=True)

page_theme(view)

# ----- Practice by Class view (Board -> Class -> Topic, MCQ + integer questions) -----
def cp_save(student, kind, text, **labels):
    """Practice by Class -> Geniffy: keep the student's mistakes and set scores in their memory space
    (score notes use the same "[score] right= wrong=" format, so they show up on My progress)."""
    mem = get_client().space(space_id_for(student))
    if kind == "score":
        save_memory(mem, text, event="score", source_page="class_practice", **labels)
    else:
        save_memory(mem, f"[class-practice] {text}", event="cp_mistake", **labels)
    save_memory(get_client().space(BATCH_SPACE), f"[{student}] [class-practice] [{kind}] {text}",
                student=student, event=f"cp_{kind}", **labels)


def cp_recall(student, topic):
    """Geniffy -> Practice by Class: the student's past mistakes in this chapter (newest first)."""
    mem = get_client().space(space_id_for(student))
    found = []
    for m in mem.search(f"class practice mistake chapter {topic}", limit=20):
        text = getattr(m, "text", "") or ""
        if f"'{topic}'" in text and "Question:" in text:
            found.append(text.split("Question:", 1)[1].strip())
    return found


if view == "classwise":
    class_practice.render(lang(), memory_on=saving_on(), save=cp_save, recall=cp_recall,
                          login=lambda: student_login("cp"), who=lambda: (signed_in() or {}).get("key", ""))
    st.stop()

# ----- Teacher view -----
if view == "teacher":
    hero("👩‍🏫 " + t("teacher"), t("teacher_title"), "amber")

    # Password gate: students can't open the teacher's reports
    if not st.session_state.get("teacher_ok"):
        _, c_login, _ = st.columns([1, 2, 1])
        with c_login:
            with st.form("teacher_login"):
                st.markdown(f"### 🔒 {t('t_lock_title')}")
                st.caption(t("t_locked_info"))
                pw = st.text_input(t("t_password"), type="password")
                ok = st.form_submit_button(t("t_unlock"), type="primary", width="stretch")
            if ok:
                if hmac.compare_digest(pw.encode("utf-8"), TEACHER_PASSWORD.encode("utf-8")):
                    st.session_state.teacher_ok = True
                    st.rerun()
                else:
                    st.error(t("t_wrong_pw"))
        st.stop()

    c_cap, c_lock = st.columns([4, 1], vertical_alignment="center")
    c_cap.caption(t("teacher_caption", space=BATCH_SPACE) + "  " + t("t_refresh_hint"))
    if c_lock.button(t("t_lock"), width="stretch"):
        st.session_state.teacher_ok = False
        st.session_state.pop("teacher", None)
        st.rerun()
    if st.button(t("load_batch"), type="primary"):
        batch = get_client().space(BATCH_SPACE)
        with st.spinner(t("asking")):
            records = batch_records(batch)
            rows = class_report(records)
            cp_rows = cp_report(records)
            question = ("Which fractions misconceptions are most common across students, "
                        "which students made each one, and which have been mastered?")
            if lang() == "bn":
                question += " Answer in Bengali."
            try:
                res = batch.ask(question)
                ai = getattr(res, "answer", None) or f"{t('no_answer')} {getattr(res, 'reason', '')}"
            except Exception as e:
                ai = f"{t('no_answer')} {e}"
        try:
            reg = dict(load_registry(force=True))
        except Exception:
            reg = dict(_REG)
        st.session_state.teacher = {"rows": rows, "ai": ai, "cp_rows": cp_rows, "removed": removed_list(records),
                                    "registry": reg}

    data = st.session_state.get("teacher")
    if not data:
        st.markdown(f'<div class="empty">{class_practice.icon("users", 34, "#4f46e5", 1.6)}<b>{t("t_empty_title")}</b>'
                    f'<span>{t("t_empty_hint")}</span></div>', unsafe_allow_html=True)
    if data:
        rows = data["rows"]
        n_cp = len({r["name"].lower() for r in data.get("cp_rows", [])})
        tab_cp, tab_mc, tab_manage = st.tabs([f'{t("classwise")} ({n_cp})', f'{t("student")} ({len(rows)})',
                                              f'{t("t_manage")} ({len(data.get("removed", []))})'])
        with tab_cp:
            show_cp_report(data.get("cp_rows", []))
        with tab_mc:
            if not rows:
                st.info(t("t_empty"))
            else:

                per_code = {c: sum(r["cells"][c]["n"] for r in rows) for c in MISCONCEPTIONS}
                common = max(per_code, key=per_code.get)
                st.markdown(stats_html([
                    (t("t_students"), len(rows), "#4f46e5"),
                    (t("t_logged"), sum(r["open"] for r in rows), "#ef4444"),
                    (t("t_mastered"), sum(r["done"] for r in rows), "#10b981"),
                    (t("t_common"), short(common) if per_code[common] else "-", "#f59e0b"),
                ]), unsafe_allow_html=True)

                attention = [r for r in rows if r["open"] >= 2]
                st.subheader(t("t_attention"))
                if attention:
                    st.markdown("".join(f'<span class="chip-warn">{html.escape(r["name"])} · {r["open"]} '
                                        f'{t("r_open").lower()}</span>' for r in attention), unsafe_allow_html=True)
                else:
                    st.caption(t("t_attention_none"))

                st.subheader(t("t_table"))
                tabs = st.tabs(["📊 " + t("t_overview")] +
                               [f"{lv['icon']} {t('level')} {n}" for n, lv in LEVELS.items()])
                with tabs[0]:
                    st.markdown(report_overview_html(rows), unsafe_allow_html=True)
                for n in LEVELS:
                    with tabs[n]:
                        st.caption(f"{LEVELS[n]['icon']} {LEVELS[n][lang()]} · {LEVELS[n]['desc_' + lang()]}")
                        st.markdown(report_level_html(rows, n), unsafe_allow_html=True)
                st.markdown(f'<div class="legend">{t("t_legend")}</div>', unsafe_allow_html=True)
                st.download_button("⬇️ " + t("t_download"), report_csv(rows),
                                   file_name=f"mistakemate_class_report_{date.today().isoformat()}.csv",
                                   mime="text/csv")

                st.subheader(t("count_open"))
                counts = {c: sum(1 for r in rows if r["cells"][c]["status"] == "open") for c in used_codes(rows)}
                top = max(counts.values(), default=0) or 1
                bars = "".join(
                    f'<div class="brow"><div class="bname">{html.escape(mname(c))}</div>'
                    f'<div class="btrack"><div class="bfill" style="width:{n / top * 100:.0f}%"></div></div>'
                    f'<div class="bnum">{n}</div></div>'
                    for c, n in sorted(counts.items(), key=lambda kv: -kv[1]))
                st.markdown(f'<div class="blist">{bars}</div>', unsafe_allow_html=True)

                with st.expander("🤖 " + t("t_ai")):
                    st.write(data["ai"])

                st.subheader(t("t_open_report"))
                pick = st.selectbox(t("t_pick"), [r["name"] for r in rows], index=None,
                                    placeholder=t("t_pick"))
                if pick:
                    with st.container(border=True):
                        render_progress(pick)

        with tab_manage:
            names = sorted({r["name"] for r in rows} | {r["name"] for r in data.get("cp_rows", [])}
                           | {e["key"] for e in data.get("registry", {}).values()}, key=str.lower)
            st.subheader(t("t_remove"))
            if names:
                with st.container(border=True):
                    removal_box(names, "all_")
            else:
                st.caption(t("t_empty"))
            show_removed(data.get("removed", []))
            show_registry(data.get("registry", {}))
            probs = list(_problems())
            if probs:
                st.subheader(t("prob_title"))
                st.caption(t("prob_help"))
                st.markdown("".join(f'<div class="tr-muted">{html.escape(nice_time(p["ts"]))} - <b>{html.escape(p["where"])}</b>: '
                                    f'{html.escape(p["msg"])}</div>' for p in reversed(probs)), unsafe_allow_html=True)
    show_toasts()
    st.stop()

# ----- Progress view -----
if view == "progress":
    hero("📈 " + t("progress"), t("timeline"), "teal")
    key = student_login("pg")
    if key:
        if saving_on():
            render_progress(key)
        else:
            st.info(t("memory_off"))
    st.stop()

# ----- Student view -----
hero("MistakeMate 🧠", t("caption"))

me_key = student_login("mc")
if me_key and (st.session_state.get("student") != me_key or "level_correct" not in st.session_state):
    start_session(me_key, saving_on())
    sidebar_user()
if not me_key:
    st.session_state.pop("student", None)
show_toasts()

if "student" in st.session_state and "level_correct" not in st.session_state:
    del st.session_state["student"]          # a session from an older version of the app: start fresh

if "student" not in st.session_state:
    # Landing page
    level_chips = "".join(f'<span class="step" style="background:{lv["colour"]}1a;color:{lv["colour"]}">'
                          f'{lv["icon"]} {t("level")} {n} · {lv[lang()]}</span>' for n, lv in LEVELS.items())
    st.markdown(f"""
<div class="cards">
  <div class="card"><div class="ic">🔍</div><b>{t('feat1_t')}</b><span>{t('feat1_d')}</span></div>
  <div class="card"><div class="ic">🧠</div><b>{t('feat2_t')}</b><span>{t('feat2_d')}</span></div>
  <div class="card"><div class="ic">🏅</div><b>{t('feat3_t')}</b><span>{t('feat3_d')}</span></div>
</div>
<h4>{t('level_strip')}</h4>
<div class="steps">{level_chips}</div>
<h4>{t('how')}</h4>
<div class="steps">
  <span class="step">1 · {t('how1')}</span><span class="arrow">→</span>
  <span class="step">2 · {t('how2')}</span><span class="arrow">→</span>
  <span class="step">3 · {t('how3')}</span><span class="arrow">→</span>
  <span class="step">4 · {t('how4')}</span>
</div>
""", unsafe_allow_html=True)
    st.info(t("enter_name"))
    st.stop()

if not st.session_state.memory_on:
    st.warning(t("memory_off"))

# Student header + score bar
st.markdown(f'<span class="avatar">{html.escape(initials(st.session_state.student))}</span>'
            f'<span class="who">{html.escape(st.session_state.student)}</span>', unsafe_allow_html=True)
st.write("")
s = st.session_state.score
c1, c2, c3, c4 = st.columns(4)
c1.metric("⭐ " + t("xp"), st.session_state.xp)
c2.metric("🔥 " + t("fire"), st.session_state.fire)
c3.metric("✅ " + t("m_right"), s["right"])
c4.metric("🏆 " + t("levels_stat"), len(st.session_state.levels_done))
answered_now = s["right"] + s["wrong"]
if answered_now >= 3:          # praise or push, once there's enough to judge
    show_message(*motivation(st.session_state.student, round(100 * s["right"] / answered_now)))

# Level picker - the "to fix" counts come from the student's memory
st.markdown(f"#### 🗺️ {t('choose_level')}")
open_by_level = {n: [c for c in st.session_state.open
                     if any(tp in LEVELS[n]["topics"] for tp in MISCONCEPTIONS[c]["topics"])] for n in LEVELS}
cols = st.columns(4)
for n, lv in LEVELS.items():
    sel = st.session_state.level == n
    k = min(st.session_state.level_correct[n], LEVEL_GOAL)
    stars = "★" * k + "☆" * (LEVEL_GOAL - k)
    fix = (f'<span class="fix">🎯 {t("to_fix", n=len(open_by_level[n]))}</span>'
           if open_by_level[n] else "")
    trophy = f'<span class="lvdone">🏆 {t("level_done")}</span>' if n in st.session_state.levels_done else ""
    with cols[n - 1]:
        st.markdown(f"""<div class="lvl {'sel' if sel else ''}" style="--c:{lv['colour']}">
<div class="lvtop"><span class="lvicon">{lv['icon']}</span><span class="lvnum">{t('level')} {n}</span></div>
<b>{lv[lang()]}</b><div class="lvdesc">{lv['desc_' + lang()]}</div>
<div class="stars">{stars}</div>{trophy}{fix}</div>""", unsafe_allow_html=True)
        st.button(t("current_btn") if sel else t("practise_btn"), key=f"lvl{n}", width="stretch",
                  type="primary" if sel else "secondary", on_click=set_level, args=(n,))

# Session plan, built from memory
with st.container(border=True):
    st.subheader(t("plan_for", name=st.session_state.student))
    if st.session_state.open:
        recalled = st.session_state.get("recalled", [])
        st.write(t("struggled") if any(c in recalled for c in st.session_state.open) else t("to_work"))
        for code in st.session_state.open:
            n = st.session_state.streak.get(code, 0)
            lvl = level_of_topic(MISCONCEPTIONS[code]["topics"][0])
            tag = t("from_memory") if code in recalled else t("new_today")
            hint = "" if lvl == st.session_state.level else f" · ➡️ {t('switch_hint', n=lvl)}"
            st.markdown(f"🎯 **{mname(code)}** · {LEVELS[lvl]['icon']} {t('level')} {lvl}  `{tag}`{hint}")
            st.progress(n / MASTERY_STREAK, text=f"{n}/{MASTERY_STREAK}")
        st.caption(t("practise"))
    elif st.session_state.mastered_now:
        st.success(t("all_mastered"))
    else:
        st.write(t("no_past"))

    if st.session_state.mastered_now:
        st.markdown("".join(f'<span class="medal">{badge_text(c)}</span>'
                            for c in st.session_state.mastered_now), unsafe_allow_html=True)

    if st.session_state.memory_on and st.session_state.briefing:
        with st.expander("🧠 " + t("remembers")):
            st.text(st.session_state.briefing)

# Question card
q = st.session_state.question
lv = LEVELS[q["level"]]
meta = f'{lv["icon"]} {t("level")} {q["level"]} · {TOPICS[q["topic"]][lang()]}'
if q.get("target"):
    meta += f'<span class="target">{t("targeting", name=mname(q["target"]))}</span>'
if q["kind"] == "geo":
    body = (f'<div class="q word">{html.escape(question_text(q))}</div>'
            f'{shape_svg(q["data"]["dims"])}')
else:
    body = f'<div class="q">{html.escape(question_text(q))} = ?</div>'
st.markdown(f'<div class="qcard" style="--c:{lv["colour"]}"><div class="meta">{meta}</div>{body}</div>',
            unsafe_allow_html=True)

answered = st.session_state.feedback is not None and st.session_state.feedback[0] != "warn"
if not answered:
    label = t("your_answer") if q["kind"] in ("frac", "mix") else t("answer_num")
    if q.get("unit"):
        label += f"  ·  {q['unit']}"
    with st.form("answer_form", clear_on_submit=True):
        raw = st.text_input(label)
        submitted = st.form_submit_button(t("check"), type="primary", width="stretch")
    if submitted and raw.strip():
        handle_answer(raw)
        st.rerun()

fb = st.session_state.feedback
if fb:
    kind, msg = fb
    if kind == "ok":
        st.success(msg, icon="✅")
    elif kind == "mastered":
        st.success(msg, icon="🏅")
        st.balloons()
    elif kind == "wrong":
        st.error(msg, icon="💡")
    else:
        st.warning(msg)

    last = st.session_state.get("last")
    if kind != "warn" and last:
        with st.expander("📐 " + t("solution"), expanded=(kind == "wrong")):
            show_solution(last["q"], last["yours"])

    if kind != "warn" and st.button(t("next"), type="primary", width="stretch"):
        st.session_state.question = next_question()
        st.session_state.feedback = None
        st.session_state.last = None
        st.rerun()