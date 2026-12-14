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

import base64
import csv
import html
import io
import random
import re
from datetime import date, datetime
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


# Badges earned when a misconception is mastered: (icon, English, Bengali)
BADGES = {
    "add_denominators": ("🛡️", "Denominator Defender", "হর-রক্ষক"),
    "keep_one_denominator": ("🔄", "Converter Pro", "রূপান্তর-ওস্তাদ"),
    "no_numerator_scaling": ("⚖️", "Scale Master", "মাপের মাস্টার"),
    "mult_cross": ("🥷", "Multiplication Ninja", "গুণের নিনজা"),
    "mult_keep_denominator": ("🎯", "Bottom-Line Boss", "হরের বস"),
}


# Short column names for the teacher's table: (English, Bengali)
SHORT = {
    "add_denominators": ("Adds denominators", "হর যোগ করে"),
    "keep_one_denominator": ("Keeps one denominator", "একটা হর রাখে"),
    "no_numerator_scaling": ("Numerators not scaled", "লব গুণ করে না"),
    "mult_cross": ("Cross-multiplies", "আড়াআড়ি গুণ"),
    "mult_keep_denominator": ("Keeps denominator in ×", "গুণে হর রাখে"),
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
        "pill_done": "Mastered",
        "tl_open": "Still practising", "tl_done": "Mastered", "tl_hist": "Replaced by correct()",
        "journey": "Mistake journey",
        "footer": "Built for Studio1 Buildathon 2026 · Memory powered by Geniffy",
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
        "pill_done": "আয়ত্ত",
        "tl_open": "অনুশীলন চলছে", "tl_done": "আয়ত্ত", "tl_hist": "correct() দিয়ে বদলানো",
        "journey": "ভুলের যাত্রা",
        "footer": "Studio1 Buildathon 2026-এর জন্য তৈরি · মেমরি: Geniffy",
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


def save_memory(mem, text, code=None, **extra_labels):
    """Save one memory. Tries with labels first; falls back to plain text."""
    if code:
        try:
            return mem.memories.add(text, labels={"misconception": code, **extra_labels})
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
    save_memory(batch, f"[{student}] [{code}] [mastered] On {today}, student {student} MASTERED the "
                       f"fractions misconception: {name_en}.", code, student=student, event="mastered")
    return corrected

def nice_time(ts):
    """'2026-12-14T14:28:23+00:00' -> '14 Dec 2026, 07:58 PM' in the computer's local time."""
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo:
            dt = dt.astimezone()
        return dt.strftime("%d %b %Y, %I:%M %p")
    except (ValueError, TypeError):
        return str(ts)[:10] or "-"


def student_progress(mem):
    """Every memory about a misconception - current AND replaced - for the progress page."""
    rows = []
    for m in mem.search("fractions misconception denominators numerators multiplying mistake mastered",
                        limit=50):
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


def batch_records(batch):
    """Read the batch space into clean records: one per saved note (student, mistake, event, time)."""
    query = "student answered misconception mastered fractions denominators multiplying"
    try:
        results = batch.search(query, limit=100)
    except Exception:
        results = batch.search(query, limit=50)
    seen, records = set(), []
    for m in results:
        source = getattr(m, "source", None)
        sid = getattr(source, "id", None) or getattr(m, "id", None)
        if sid in seen:
            continue
        title = getattr(source, "title", "") or ""
        text = getattr(m, "text", "") or ""
        labels = getattr(source, "labels", None) or {}
        labels = labels if isinstance(labels, dict) else {}
        student, code, event = labels.get("student"), labels.get("misconception"), labels.get("event")
        tag = re.match(r"\[(.+?)\] \[(\w+)\] \[(mistake|mastered)\]", title or text)
        if tag:
            student = student or tag.group(1)
            code = code or tag.group(2)
            event = event or tag.group(3)
        if not student:   # older notes: "On <date>, student Riya answered ..."
            old = re.search(r"student (.+?) (answered|MASTERED)", f"{title} {text}")
            if old:
                student = old.group(1)
                event = event or ("mastered" if old.group(2) == "MASTERED" else "mistake")
        if code not in MISCONCEPTIONS:
            code = code_of(m)
        if not event:
            event = "mastered" if "mastered" in f"{title} {text}".lower() else "mistake"
        if not student or not code:
            continue
        seen.add(sid)
        records.append({"student": student.strip(), "code": code, "event": event,
                        "ts": str(getattr(m, "said_at", None) or getattr(m, "learned_at", None) or "")})
    return records


def class_report(records):
    """Turn records into one row per student with a status for every misconception."""
    students = {}
    for r in records:
        key = r["student"].lower()
        st_row = students.setdefault(key, {"name": r["student"], "last": "",
                                           "cells": {c: {"n": 0, "last_mistake": "", "mastered_at": ""}
                                                     for c in MISCONCEPTIONS}})
        cell = st_row["cells"][r["code"]]
        if r["event"] == "mastered":
            cell["mastered_at"] = max(cell["mastered_at"], r["ts"])
        else:
            cell["n"] += 1
            cell["last_mistake"] = max(cell["last_mistake"], r["ts"])
        st_row["last"] = max(st_row["last"], r["ts"])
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
        rows.append({**st_row, "open": n_open, "done": n_done, "total": total})
    rows.sort(key=lambda r: (-r["open"], -r["total"], r["name"].lower()))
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
        if topic in ("add", "sub") and lcm(b, d) > 24:   # keep the picture readable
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


def show_solution(q, yours=None):
    """Step-by-step solution with fraction bars, in the current language."""
    a, b, c, d, ans = q["a"], q["b"], q["c"], q["d"], q["correct"]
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
            st.markdown(t("step_simplify", z=z, L=L, ans=ans))
        rows = [(f"{t('bar_answer')} {z}/{L}", z, L, GREEN)]
    else:
        n, m = a * c, b * d
        st.markdown(t("step_mul1", a=a, c=c, n=n))
        st.markdown(t("step_mul2", b=b, d=d, m=m))
        st.markdown(t("step_mul3", n=n, m=m, ans=ans))
        rows = [(f"{a}/{b}", a, b, INDIGO), (f"{c}/{d}", c, d, PINK),
                (f"{t('bar_answer')} {ans}", ans.numerator, ans.denominator, GREEN)]
    # Compare with the student's wrong answer, if it can be drawn
    if yours is not None and yours != ans and 0 < yours <= 3 and yours.denominator <= 40:
        rows.append((f"{t('bar_yours')} {yours}", yours.numerator, yours.denominator, AMBER))
    st.markdown(bars_image(rows), unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session logic
# ---------------------------------------------------------------------------

def toast(msg):
    st.session_state.setdefault("toasts", []).append(msg)


def show_toasts():
    for msg in st.session_state.pop("toasts", []):
        st.toast(msg)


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
    if memory_on:
        mem = get_client().space(space_id_for(student))
        with st.spinner(t("reading")):
            st.session_state.briefing = mem.briefing(cue="fractions practice: past mistakes and misconceptions")
            st.session_state.open = open_misconceptions(mem)
        st.session_state.recalled = list(st.session_state.open)
        n = len(st.session_state.open)
        toast(t("toast_recalled", n=n, name=student) if n else t("toast_fresh", name=student))
    st.session_state.question = next_question()


def handle_answer(raw):
    q = st.session_state.question
    student = st.session_state.student
    answer = parse_answer(raw)
    if answer is None:
        st.session_state.feedback = ("warn", t("type_fraction"))
        return

    st.session_state.last = {"q": q, "yours": answer}
    qtext = question_text(q)
    target = q.get("target")
    mem = get_client().space(space_id_for(student)) if st.session_state.memory_on else None
    today = date.today().isoformat()
    topic_en = TOPICS[q["topic"]]["en"].lower()

    if answer == q["correct"]:
        st.session_state.score["right"] += 1
        st.session_state.xp += 10
        st.session_state.fire += 1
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
    head = t("not_quite", q=qtext, ans=q["correct"], yours=answer)
    if code:
        info = MISCONCEPTIONS[code]
        if mem:
            note = (f"Fractions attempt on {today} ({topic_en}): question {qtext}, the student answered "
                    f"{answer} (correct answer {q['correct']}). {info['sentence']}")
            save_memory(mem, note, code)
            batch = get_client().space(BATCH_SPACE)
            save_memory(batch, f"[{student}] [{code}] [mistake] On {today}, student {student} answered "
                               f"{qtext} = {answer} ({topic_en}). {info['sentence']}",
                        code, student=student, event="mistake")
            toast(t("toast_saved", name=student, m=mname(code)))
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
[data-testid="stSidebar"] {background: linear-gradient(180deg, #f5f3ff 0%, #fdf4ff 100%);}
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
.rtable th {background: linear-gradient(135deg, #ea580c, #db2777); color: white; padding: 10px 8px;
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
@media (max-width: 700px) {.stats {grid-template-columns: repeat(2, 1fr);} .jgrid {grid-template-columns: 1fr;}}
</style>
""", unsafe_allow_html=True)


def hero(title, subtitle, cls=""):
    st.markdown(f'<div class="hero {cls}"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def initials(name):
    return "".join(w[0] for w in name.split()[:2]).upper() or "?"


PAGE_BG = {
    "student": "radial-gradient(circle at 0% 0%, #ede9fe 0%, #fbfaff 40%, #fdf2f8 100%)",
    "progress": "linear-gradient(160deg, #d1fae5 0%, #ecfdf5 30%, #f8fafc 100%)",
    "teacher": "linear-gradient(160deg, #ffedd5 0%, #fff7ed 30%, #fdf2f8 100%)",
}


def page_theme(section):
    """A different background for each section of the app."""
    st.markdown(f"""<style>
.stApp, [data-testid="stAppViewContainer"] {{background: {PAGE_BG[section]} !important;}}
[data-testid="stHeader"] {{background: transparent;}}
.block-container {{max-width: 1280px; padding-left: 2rem; padding-right: 2rem;}}
</style>""", unsafe_allow_html=True)


def stats_html(items):
    """items = [(label, value, colour)] -> a row of stat cards."""
    cards = "".join(
        f'<div class="stat" style="--c:{c}"><div class="l">{html.escape(str(label))}</div>'
        f'<div class="v{" small" if len(str(v)) > 6 else ""}">{html.escape(str(v))}</div></div>'
        for label, v, c in items)
    return f'<div class="stats">{cards}</div>'


def render_progress(name):
    """The full progress report of one student: stats, badges, mistake journey and memory timeline."""
    mem = get_client().space(space_id_for(name))
    with st.spinner(t("loading_progress")):
        rows = student_progress(mem)
    st.markdown(f'<span class="avatar">{html.escape(initials(name))}</span>'
                f'<span class="who">{html.escape(t("progress_title", name=name))}</span>',
                unsafe_allow_html=True)
    st.write("")
    if not rows:
        st.info(t("no_progress"))
        return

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
        (t("badges"), len(done_codes), "#f59e0b"),
        (t("r_total"), sum(s["times"] for s in summary.values()), "#6366f1"),
    ]), unsafe_allow_html=True)

    st.subheader("🏅 " + t("badges"))
    if done_codes:
        st.markdown("".join(f'<span class="medal">{badge_text(c)}</span>' for c in done_codes),
                    unsafe_allow_html=True)
    else:
        st.caption(t("no_badges"))

    # Mistake journey cards
    st.subheader("🧭 " + t("journey"))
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
    st.subheader("🕒 " + t("timeline"))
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


def report_table_html(rows):
    head = "".join(f"<th>{html.escape(short(c))}</th>" for c in MISCONCEPTIONS)
    body = []
    for r in rows:
        cells = []
        for c in MISCONCEPTIONS:
            cell = r["cells"][c]
            if cell["status"] == "open":
                cells.append(f'<td><span class="pill p-open">❌ ×{cell["n"]}</span></td>')
            elif cell["status"] == "done":
                cells.append(f'<td><span class="pill p-done">✅ {t("pill_done")}</span></td>')
            else:
                cells.append('<td><span class="p-none">—</span></td>')
        last = nice_time(r["last"]).split(",")[0][:6] if r["last"] else "-"   # e.g. "14 Dec"
        body.append(
            f'<tr><td><span class="mini-av">{html.escape(initials(r["name"]))}</span>{html.escape(r["name"])}</td>'
            + "".join(cells)
            + f'<td><span class="num red">{r["open"]}</span></td>'
            f'<td><span class="num green">{r["done"]}</span></td><td>{html.escape(last)}</td></tr>')
    return (f'<div class="rwrap"><table class="rtable"><thead><tr><th>{t("r_student")}</th>{head}'
            f'<th>{t("r_open")}</th><th>{t("r_mastered")}</th><th>{t("r_last")}</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def report_csv(rows):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Student"] + [SHORT[c][0] for c in MISCONCEPTIONS] + ["Open", "Mastered", "Last active"])
    for r in rows:
        status = []
        for c in MISCONCEPTIONS:
            cell = r["cells"][c]
            status.append(f"still making it (x{cell['n']})" if cell["status"] == "open"
                          else "mastered" if cell["status"] == "done" else "")
        w.writerow([r["name"]] + status + [r["open"], r["done"], r["last"][:10]])
    return out.getvalue().encode("utf-8-sig")   # utf-8-sig so Excel shows Bengali names correctly


with st.sidebar:
    st.markdown("## 🧠 MistakeMate")
    choice = st.radio("Language / ভাষা", ["English", "বাংলা"], horizontal=True)
    st.session_state.lang = "bn" if choice == "বাংলা" else "en"
    views = {t("student"): "student", t("progress"): "progress", t("teacher"): "teacher"}
    icons = {"student": "🎓 ", "progress": "📈 ", "teacher": "👩‍🏫 "}
    view_label = st.radio(t("view"), list(views), format_func=lambda v: icons[views[v]] + v,
                          key="view_radio")
    view = views[view_label]
    st.divider()
    memory_on = st.toggle(t("memory_toggle"), value=True, help=t("memory_help"))
    chip = f'<span class="memchip">{t("mem_on")}</span>' if memory_on else \
        f'<span class="memchip off">{t("mem_off")}</span>'
    st.markdown(chip, unsafe_allow_html=True)
    st.write("")
    st.session_state.topics = st.multiselect(
        t("topics"), list(TOPICS), default=list(TOPICS),
        format_func=lambda tp: TOPICS[tp][lang()])
    st.divider()
    st.caption(t("footer"))

page_theme(view)

# ----- Teacher view -----
if view == "teacher":
    hero("👩‍🏫 " + t("teacher"), t("teacher_title"), "amber")
    st.caption(t("teacher_caption", space=BATCH_SPACE))
    if st.button(t("load_batch"), type="primary"):
        batch = get_client().space(BATCH_SPACE)
        with st.spinner(t("asking")):
            rows = class_report(batch_records(batch))
            question = ("Which fractions misconceptions are most common across students, "
                        "which students made each one, and which have been mastered?")
            if lang() == "bn":
                question += " Answer in Bengali."
            try:
                res = batch.ask(question)
                ai = getattr(res, "answer", None) or f"{t('no_answer')} {getattr(res, 'reason', '')}"
            except Exception as e:
                ai = f"{t('no_answer')} {e}"
        st.session_state.teacher = {"rows": rows, "ai": ai}

    data = st.session_state.get("teacher")
    if data:
        rows = data["rows"]
        if not rows:
            st.info(t("t_empty"))
            st.stop()

        per_code = {c: sum(r["cells"][c]["n"] for r in rows) for c in MISCONCEPTIONS}
        common = max(per_code, key=per_code.get)
        st.markdown(stats_html([
            (t("t_students"), len(rows), "#ea580c"),
            (t("t_logged"), sum(r["open"] for r in rows), "#ef4444"),
            (t("t_mastered"), sum(r["done"] for r in rows), "#10b981"),
            (t("t_common"), short(common) if per_code[common] else "-", "#db2777"),
        ]), unsafe_allow_html=True)

        attention = [r for r in rows if r["open"] >= 2]
        st.subheader("⚠️ " + t("t_attention"))
        if attention:
            st.markdown("".join(f'<span class="chip-warn">{html.escape(r["name"])} · {r["open"]} '
                                f'{t("r_open").lower()}</span>' for r in attention), unsafe_allow_html=True)
        else:
            st.caption(t("t_attention_none"))

        st.subheader("📋 " + t("t_table"))
        st.markdown(report_table_html(rows), unsafe_allow_html=True)
        st.markdown(f'<div class="legend">{t("t_legend")}</div>', unsafe_allow_html=True)
        st.download_button("⬇️ " + t("t_download"), report_csv(rows),
                           file_name=f"mistakemate_class_report_{date.today().isoformat()}.csv",
                           mime="text/csv")

        st.subheader("📊 " + t("count_open"))
        counts = {c: sum(1 for r in rows if r["cells"][c]["status"] == "open") for c in MISCONCEPTIONS}
        top = max(counts.values()) or 1
        bars = "".join(
            f'<div class="brow"><div class="bname">{html.escape(mname(c))}</div>'
            f'<div class="btrack"><div class="bfill" style="width:{n / top * 100:.0f}%"></div></div>'
            f'<div class="bnum">{n}</div></div>'
            for c, n in sorted(counts.items(), key=lambda kv: -kv[1]))
        st.markdown(f'<div class="blist">{bars}</div>', unsafe_allow_html=True)

        with st.expander("🤖 " + t("t_ai")):
            st.write(data["ai"])

        st.subheader("🔎 " + t("t_open_report"))
        pick = st.selectbox(t("t_pick"), [r["name"] for r in rows], index=None,
                            placeholder=t("t_pick"))
        if pick:
            with st.container(border=True):
                render_progress(pick)
    st.stop()

# ----- Progress view -----
if view == "progress":
    hero("📈 " + t("progress"), t("timeline"), "teal")
    c_who, c_go = st.columns([3, 1], vertical_alignment="bottom")
    who = c_who.text_input(t("progress_hint"), value=st.session_state.get("student", ""),
                           placeholder=t("name_ph"))
    if c_go.button(t("load_progress"), type="primary", disabled=not who.strip(), width="stretch"):
        st.session_state.progress_for = who.strip()
    if st.session_state.get("progress_for"):
        render_progress(st.session_state.progress_for)
    st.stop()

# ----- Student view -----
hero("MistakeMate 🧠", t("caption"))

c_name, c_btn = st.columns([3, 1], vertical_alignment="bottom")
name = c_name.text_input(t("name"), value=st.session_state.get("student", ""), placeholder=t("name_ph"))
if c_btn.button(t("start"), type="primary", disabled=not name.strip(), width="stretch"):
    start_session(name.strip(), memory_on)
show_toasts()

if "student" not in st.session_state:
    # Landing page
    st.markdown(f"""
<div class="cards">
  <div class="card"><div class="ic">🔍</div><b>{t('feat1_t')}</b><span>{t('feat1_d')}</span></div>
  <div class="card"><div class="ic">🧠</div><b>{t('feat2_t')}</b><span>{t('feat2_d')}</span></div>
  <div class="card"><div class="ic">🏅</div><b>{t('feat3_t')}</b><span>{t('feat3_d')}</span></div>
</div>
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
st.markdown(f'<span class="avatar">{initials(st.session_state.student)}</span>'
            f'<span class="who">{st.session_state.student}</span>', unsafe_allow_html=True)
st.write("")
s = st.session_state.score
c1, c2, c3, c4 = st.columns(4)
c1.metric("⭐ " + t("xp"), st.session_state.xp)
c2.metric("🔥 " + t("fire"), st.session_state.fire)
c3.metric("✅ " + t("m_right"), s["right"])
c4.metric("🎯 " + t("m_open"), len(st.session_state.open))

# Session plan, built from memory
with st.container(border=True):
    st.subheader("📋 " + t("plan_for", name=st.session_state.student))
    if st.session_state.open:
        recalled = st.session_state.get("recalled", [])
        st.write(t("struggled") if any(c in recalled for c in st.session_state.open) else t("to_work"))
        for code in st.session_state.open:
            n = st.session_state.streak.get(code, 0)
            topics = ", ".join(TOPICS[tp][lang()] for tp in MISCONCEPTIONS[code]["topics"])
            tag = t("from_memory") if code in recalled else t("new_today")
            st.markdown(f"🎯 **{mname(code)}**  ·  {topics}  `{tag}`")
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
meta = TOPICS[q["topic"]][lang()]
if q.get("target"):
    meta += f'<span class="target">{t("targeting", name=mname(q["target"]))}</span>'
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