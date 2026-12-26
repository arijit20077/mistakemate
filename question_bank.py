"""
MistakeMate - question bank for "Practice by Class".

  BOARDS      -> the 3 boards (West Bengal, CBSE, ICSE)
  CURRICULUM  -> board -> class (1 to 10) -> list of topics
  SKILLS      -> small question makers. Each one makes a NEW question every time,
                 so a student never runs out of practice.

Every question has an English and a Bengali version, a correct answer and a short
"how to solve" line. If the answer is a whole number it can be asked as an
INTEGER-type question (type the answer) or as an MCQ (pick from 4 options).
If the answer is not a whole number (a fraction, a time, a surd...) it is MCQ only.
"""

import random
import re
from fractions import Fraction
from math import gcd, lcm, isqrt

# ---------------------------------------------------------------------------
# Boards
# ---------------------------------------------------------------------------
BOARDS = {
    "wb": {"icon": "🐯", "colour": "#0ea5e9",
           "en": "West Bengal Board", "bn": "পশ্চিমবঙ্গ বোর্ড",
           "full_en": "WBBPE (Class 1-5) · WBBSE (Class 6-10)",
           "full_bn": "WBBPE (প্রথম-পঞ্চম) · WBBSE (ষষ্ঠ-দশম)"},
    "cbse": {"icon": "📘", "colour": "#8b5cf6",
             "en": "CBSE Board", "bn": "সিবিএসই বোর্ড",
             "full_en": "Central Board of Secondary Education · NCERT",
             "full_bn": "সেন্ট্রাল বোর্ড অফ সেকেন্ডারি এডুকেশন · NCERT"},
    "icse": {"icon": "🏛️", "colour": "#10b981",
             "en": "ICSE Board", "bn": "আইসিএসই বোর্ড",
             "full_en": "CISCE · ICSE syllabus",
             "full_bn": "CISCE · ICSE পাঠ্যক্রম"},
}

CLASSES = list(range(1, 11))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def Q(en, bn, ans, wrong=None, how_en="", how_bn=""):
    """One question. ans is an int (integer-type allowed) or a str (MCQ only).
    wrong = 3 wrong options for the MCQ (made automatically for int answers)."""
    return {"en": en, "bn": bn, "ans": ans, "wrong": wrong, "how_en": how_en, "how_bn": how_bn or how_en}


def ri(a, b):
    return random.randint(a, b)


def ndigit(d):
    return ri(10 ** (d - 1), 10 ** d - 1) if d > 1 else ri(1, 9)


def frac_str(f):
    f = Fraction(f)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def int_distractors(ans, extra=()):
    """3 believable wrong answers for a whole-number answer."""
    pool = [x for x in extra if x != ans]
    step = 10 if abs(ans) >= 100 else 1
    for off in (step, -step, 1, -1, 2, -2, 10, -10, 5, -5, 3, -3, 100, -100):
        pool.append(ans + off)
    out = []
    for x in pool:
        if x not in out and x != ans and (x >= 0 or ans < 0):
            out.append(x)
        if len(out) == 3:
            break
    return out


def options_for(q):
    """The 4 MCQ options (shuffled) as strings."""
    if isinstance(q["ans"], int):
        wrong = q["wrong"] or int_distractors(q["ans"])
    else:
        wrong = q["wrong"]
    if isinstance(q["ans"], int):
        wrong = list(wrong) + int_distractors(q["ans"], extra=[q["ans"] + 3, q["ans"] + 4, q["ans"] * 2 + 1])
    # 1 right + 3 different wrong options, never the same option twice
    uniq = [str(q["ans"])]
    for w in wrong:
        if str(w) not in uniq and len(uniq) < 4:
            uniq.append(str(w))
    # top up with near-misses if the wrong options happened to repeat
    m = re.fullmatch(r"\((-?\d+), (-?\d+)\)", str(q["ans"]))
    extra = []
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        extra = [f"({a + 1}, {b})", f"({a}, {b + 1})", f"({a - 1}, {b - 1})", f"({b + 1}, {a})"]
    elif "/" in str(q["ans"]) and re.fullmatch(r"-?\d+/\d+", str(q["ans"])):
        n, d = map(int, str(q["ans"]).split("/"))
        extra = [f"{n + 1}/{d}", f"{n}/{d + 1}", f"{max(n - 1, 1)}/{d + 2}"]
    elif re.fullmatch(r"-?\d+(\.\d+)?", str(q["ans"])):
        v = float(q["ans"])
        extra = [f"{v + 1:g}", f"{v - 1:g}", f"{v * 2:g}"]
    for w in extra:
        if w not in uniq and len(uniq) < 4:
            uniq.append(w)
    random.shuffle(uniq)
    return uniq


# ---------------------------------------------------------------------------
# Skills: each function returns one fresh question
# ---------------------------------------------------------------------------
def s_count_next(top=100):
    n = ri(5, top)
    if random.random() < .5:
        return Q(f"Which number comes just after {n}?", f"{n}-এর ঠিক পরের সংখ্যা কোনটি?", n + 1,
                 [n - 1, n + 2, n + 10], f"Just after means 1 more: {n} + 1 = {n + 1}",
                 f"ঠিক পরের মানে 1 বেশি: {n} + 1 = {n + 1}")
    return Q(f"Which number comes just before {n}?", f"{n}-এর ঠিক আগের সংখ্যা কোনটি?", n - 1,
             [n + 1, n - 2, n - 10], f"Just before means 1 less: {n} − 1 = {n - 1}",
             f"ঠিক আগের মানে 1 কম: {n} − 1 = {n - 1}")


def s_greatest(d=2):
    nums = random.sample(range(10 ** (d - 1) if d > 1 else 1, 10 ** d), 4)
    big = max(nums)
    txt = ", ".join(map(str, nums))
    if random.random() < .5:
        return Q(f"Which is the greatest number: {txt}?", f"সবচেয়ে বড় সংখ্যা কোনটি: {txt}?", big,
                 [x for x in nums if x != big], f"Compare the digits from the left. The greatest is {big}.",
                 f"বাঁদিক থেকে অঙ্কগুলো তুলনা করো। সবচেয়ে বড় {big}।")
    small = min(nums)
    return Q(f"Which is the smallest number: {txt}?", f"সবচেয়ে ছোট সংখ্যা কোনটি: {txt}?", small,
             [x for x in nums if x != small], f"Compare the digits from the left. The smallest is {small}.",
             f"বাঁদিক থেকে অঙ্কগুলো তুলনা করো। সবচেয়ে ছোট {small}।")


def s_add(d=2):
    a, b = ndigit(d), ndigit(d)
    return Q(f"{a} + {b} = ?", f"{a} + {b} = ?", a + b, [a + b + 10, a + b - 10, a + b + 1],
             f"Add ones first, then tens (carry when needed): {a} + {b} = {a + b}",
             f"আগে একক, তারপর দশক যোগ করো (দরকারে হাতে রেখে): {a} + {b} = {a + b}")


def s_sub(d=2):
    a, b = sorted((ndigit(d), ndigit(d)), reverse=True)
    if a == b:
        a += 1
    return Q(f"{a} − {b} = ?", f"{a} − {b} = ?", a - b, [a - b + 10, a - b - 1, a + b],
             f"Subtract ones first, then tens (borrow when needed): {a} − {b} = {a - b}",
             f"আগে একক, তারপর দশক বিয়োগ করো (দরকারে ধার নিয়ে): {a} − {b} = {a - b}")


def s_word_add():
    names = [("Riya", "রিয়া"), ("Arjun", "অর্জুন"), ("Mitu", "মিতু"), ("Rahul", "রাহুল")]
    things = [("mangoes", "টি আম"), ("pencils", "টি পেনসিল"), ("balloons", "টি বেলুন")]
    (ne, nb), (te, tb) = random.choice(names), random.choice(things)
    a, b = ri(2, 9), ri(1, 9)
    return Q(f"{ne} has {a} {te}. She gets {b} more. How many {te} does she have now?",
             f"{nb}-র কাছে {a}{tb} আছে। সে আরও {b}{tb} পেল। এখন তার কাছে কয়{tb} আছে?",
             a + b, None, f"Getting more means add: {a} + {b} = {a + b}", f"আরও পেলে যোগ করো: {a} + {b} = {a + b}")


def s_word_sub():
    things = [("birds on a tree", "টি পাখি গাছে", "fly away", "উড়ে গেল"),
              ("sweets in a box", "টি মিষ্টি বাক্সে", "are eaten", "খাওয়া হল")]
    te, tb, ve, vb = random.choice(things)
    a = ri(5, 18)
    b = ri(1, a - 1)
    return Q(f"There are {a} {te}. {b} {ve}. How many are left?",
             f"{a}{tb} আছে। {b}টি {vb}। কয়টি বাকি রইল?",
             a - b, None, f"Left means subtract: {a} − {b} = {a - b}", f"বাকি মানে বিয়োগ: {a} − {b} = {a - b}")


def s_mul_table():
    a, b = ri(2, 10), ri(2, 10)
    return Q(f"{a} × {b} = ?", f"{a} × {b} = ?", a * b, [a * b + a, a * b - b, a + b],
             f"From the table of {a}: {a} × {b} = {a * b}", f"{a}-এর নামতা থেকে: {a} × {b} = {a * b}")


def s_mul(d1=2, d2=1):
    a, b = ndigit(d1), ndigit(d2)
    return Q(f"{a} × {b} = ?", f"{a} × {b} = ?", a * b, [a * b + 10, a * b - b, a * b + a],
             f"Multiply place by place and add: {a} × {b} = {a * b}",
             f"প্রতিটি স্থানের অঙ্ক গুণ করে যোগ করো: {a} × {b} = {a * b}")


def s_div(maxd=9, maxq=20):
    d, qn = ri(2, maxd), ri(2, maxq)
    n = d * qn
    return Q(f"{n} ÷ {d} = ?", f"{n} ÷ {d} = ?", qn, [qn + 1, qn - 1, n - d],
             f"Which number × {d} gives {n}? {d} × {qn} = {n}, so the answer is {qn}.",
             f"কোন সংখ্যাকে {d} দিয়ে গুণ করলে {n} হয়? {d} × {qn} = {n}, তাই উত্তর {qn}।")


def s_place_value(d=4):
    while True:
        n = ndigit(d)
        s = str(n)
        i = ri(0, d - 1)
        if s.count(s[i]) == 1 and s[i] != "0":
            break
    digit = int(s[i])
    val = digit * 10 ** (d - 1 - i)
    return Q(f"What is the place value of the digit {digit} in {n}?",
             f"{n} সংখ্যায় {digit} অঙ্কটির স্থানীয় মান কত?", val,
             [digit, val * 10, max(val // 10, digit + 1)],
             f"{digit} is in the {10 ** (d - 1 - i)}s place, so its value is {digit} × {10 ** (d - 1 - i)} = {val}.",
             f"{digit} আছে {10 ** (d - 1 - i)}-এর ঘরে, তাই মান {digit} × {10 ** (d - 1 - i)} = {val}।")


def s_expanded(d=4):
    n = ndigit(d)
    parts = [int(c) * 10 ** (d - 1 - i) for i, c in enumerate(str(n)) if c != "0"]
    txt = " + ".join(map(str, parts))
    return Q(f"{txt} = ?", f"{txt} = ?", n, None, f"Put each digit in its place: {n}", f"প্রতিটি অঙ্ক নিজের ঘরে বসাও: {n}")


def s_rounding():
    n = ri(1000, 99999)
    to = random.choice([10, 100, 1000])
    r = (n + to // 2) // to * to
    return Q(f"Round {n} to the nearest {to}.", f"{n}-কে নিকটতম {to}-এ আসন্ন মান করো।", r,
             [n // to * to if n // to * to != r else r + to, r - to if r - to > 0 else r + 2 * to, r + to],
             f"Look at the digit to the right of the {to}s place: 5 or more rounds up. Answer {r}.",
             f"{to}-এর ঘরের ডানদিকের অঙ্ক দেখো: 5 বা বেশি হলে উপরের দিকে। উত্তর {r}।")


def s_pattern(big=False):
    a, d = (ri(2, 50), ri(3, 15)) if big else (ri(1, 20), ri(1, 5))
    seq = [a + d * k for k in range(4)]
    nxt = a + d * 4
    return Q(f"What comes next: {', '.join(map(str, seq))}, ?", f"পরের সংখ্যাটি কত: {', '.join(map(str, seq))}, ?",
             nxt, [nxt + 1, nxt - d, nxt + d], f"Each time add {d}: {seq[-1]} + {d} = {nxt}",
             f"প্রতিবার {d} যোগ হচ্ছে: {seq[-1]} + {d} = {nxt}")


def s_money():
    n, p = ri(2, 6), ri(3, 25)
    cost = n * p
    pay = next(x for x in (50, 100, 200, 500) if x >= cost)
    return Q(f"You buy {n} pens at ₹{p} each and pay ₹{pay}. How much change do you get (₹)?",
             f"তুমি প্রতিটি ₹{p} দামের {n}টি কলম কিনে ₹{pay} দিলে। কত টাকা ফেরত পাবে?",
             pay - cost, [cost, pay - cost + 10, pay - p],
             f"Cost = {n} × ₹{p} = ₹{cost}. Change = ₹{pay} − ₹{cost} = ₹{pay - cost}",
             f"দাম = {n} × ₹{p} = ₹{cost}। ফেরত = ₹{pay} − ₹{cost} = ₹{pay - cost}")


def s_days_weeks():
    if random.random() < .5:
        w = ri(2, 9)
        return Q(f"How many days are there in {w} weeks?", f"{w} সপ্তাহে কত দিন?", 7 * w, [7 + w, 7 * w - 7, 5 * w],
                 f"1 week = 7 days, so {w} weeks = {w} × 7 = {7 * w} days.",
                 f"1 সপ্তাহ = 7 দিন, তাই {w} সপ্তাহ = {w} × 7 = {7 * w} দিন।")
    h = ri(2, 6)
    return Q(f"How many minutes are there in {h} hours?", f"{h} ঘণ্টায় কত মিনিট?", 60 * h, [100 * h, 60 * h + 60, 6 * h],
             f"1 hour = 60 minutes, so {h} hours = {h} × 60 = {60 * h} minutes.",
             f"1 ঘণ্টা = 60 মিনিট, তাই {h} ঘণ্টা = {h} × 60 = {60 * h} মিনিট।")


def s_measure():
    k = ri(2, 9)
    u = random.choice([("km", "m", 1000, "কিলোমিটার", "মিটার"), ("m", "cm", 100, "মিটার", "সেন্টিমিটার"),
                       ("kg", "g", 1000, "কিলোগ্রাম", "গ্রাম"), ("L", "mL", 1000, "লিটার", "মিলিলিটার")])
    big, small, f, bb, sb = u
    return Q(f"How many {small} are there in {k} {big}?", f"{k} {bb}-এ কত {sb}?", k * f, [k * f // 10, k * f * 10, k + f],
             f"1 {big} = {f} {small}, so {k} {big} = {k} × {f} = {k * f} {small}.",
             f"1 {bb} = {f} {sb}, তাই {k} {bb} = {k} × {f} = {k * f} {sb}।")


def s_shape_sides():
    shapes = [("triangle", "ত্রিভুজের", 3), ("square", "বর্গক্ষেত্রের", 4), ("rectangle", "আয়তক্ষেত্রের", 4),
              ("pentagon", "পঞ্চভুজের", 5), ("hexagon", "ষড়ভুজের", 6), ("octagon", "অষ্টভুজের", 8)]
    e, b, n = random.choice(shapes)
    if random.random() < .5:
        return Q(f"How many sides does a {e} have?", f"একটি {b} কয়টি বাহু?", n, None,
                 f"A {e} has {n} sides.", f"{b} {n}টি বাহু।")
    return Q(f"How many corners (vertices) does a {e} have?", f"একটি {b} কয়টি কোণ (শীর্ষবিন্দু)?", n, None,
             f"A {e} has {n} corners - the same as its number of sides.", f"{b} {n}টি শীর্ষবিন্দু - বাহুর সংখ্যার সমান।")


def s_time_add():
    h, m = ri(1, 9), random.choice([0, 15, 20, 30, 40, 45])
    dh, dm = ri(1, 3), random.choice([15, 20, 30, 45, 50])
    tot = h * 60 + m + dh * 60 + dm
    fmt = lambda t: f"{(t // 60 - 1) % 12 + 1}:{t % 60:02d}"
    ans = fmt(tot)
    wrong = [fmt(tot - 60), fmt(tot + 60), fmt(tot + 10), fmt(tot - 10)]
    return Q(f"A film starts at {h}:{m:02d} and lasts {dh} h {dm} min. At what time does it end?",
             f"একটি সিনেমা {h}:{m:02d}-এ শুরু হয়ে {dh} ঘণ্টা {dm} মিনিট চলে। কখন শেষ হবে?",
             ans, wrong, f"Add hours and minutes; 60 minutes make 1 hour. It ends at {ans}.",
             f"ঘণ্টা আর মিনিট আলাদা যোগ করো; 60 মিনিট = 1 ঘণ্টা। শেষ হবে {ans}-এ।")


def roman(n):
    out = ""
    for v, s in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += s
            n -= v
    return out


def s_roman(top=50):
    n = ri(4, top)
    wrong = list({roman(n + 1), roman(max(n - 1, 1)), roman(n + 10 if n + 10 <= 100 else n - 10)} - {roman(n)})
    return Q(f"How is {n} written in Roman numerals?", f"{n}-কে রোমান সংখ্যায় কীভাবে লেখা হয়?", roman(n), wrong,
             f"Break {n} into tens and ones: {n} = {roman(n)}", f"{n}-কে দশক আর এককে ভাঙো: {n} = {roman(n)}")


def s_even_odd():
    even = random.choice(range(10, 99, 2))
    odds = random.sample(range(11, 99, 2), 3)
    if random.random() < .5:
        return Q("Which of these is an even number?", "কোনটি জোড় সংখ্যা?", str(even), odds,
                 f"Even numbers end in 0, 2, 4, 6 or 8: {even}.", f"জোড় সংখ্যার শেষ অঙ্ক 0, 2, 4, 6 বা 8: {even}।")
    odd = odds[0]
    evens = random.sample(range(10, 99, 2), 3)
    return Q("Which of these is an odd number?", "কোনটি বিজোড় সংখ্যা?", str(odd), evens,
             f"Odd numbers end in 1, 3, 5, 7 or 9: {odd}.", f"বিজোড় সংখ্যার শেষ অঙ্ক 1, 3, 5, 7 বা 9: {odd}।")


def s_frac_of(unit=False):
    k = ri(2, 10)
    a = 1 if unit else ri(1, k - 1)
    n = k * ri(2, 12)
    return Q(f"What is {a}/{k} of {n}?", f"{n}-এর {a}/{k} কত?", n * a // k, [n // k, n - n * a // k, n * a],
             f"{n} ÷ {k} = {n // k}, then × {a} = {n * a // k}", f"{n} ÷ {k} = {n // k}, তারপর × {a} = {n * a // k}")


def s_frac_like():
    d = ri(5, 12)
    a, b = ri(1, d - 2), 0
    b = ri(1, d - a - 1) if d - a - 1 >= 1 else 1
    ans = Fraction(a + b, d)
    return Q(f"{a}/{d} + {b}/{d} = ?", f"{a}/{d} + {b}/{d} = ?", frac_str(ans),
             [f"{a + b}/{2 * d}", f"{a * b}/{d}", frac_str(Fraction(a + b + 1, d)), frac_str(Fraction(abs(a + b - 1), d)) if a + b > 1 else f"{a}/{d}",
              f"{a + b}/{d + 1}"],
             f"Same denominator: add only the tops. ({a} + {b})/{d} = {frac_str(ans)}",
             f"হর একই: শুধু লব যোগ করো। ({a} + {b})/{d} = {frac_str(ans)}")


def s_frac_unlike():
    while True:
        b, d = random.sample([2, 3, 4, 5, 6, 8, 10, 12], 2)
        a, c = ri(1, b - 1), ri(1, d - 1)
        op = random.choice("+-")
        x, y = Fraction(a, b), Fraction(c, d)
        if op == "-" and x <= y:
            continue
        ans = x + y if op == "+" else x - y
        bad1 = f"{a + c if op == '+' else abs(a - c)}/{b + d}"
        bad2 = f"{a + c if op == '+' else abs(a - c)}/{max(b, d)}"
        bad3 = frac_str(ans + Fraction(1, lcm(b, d)))
        if frac_str(ans) not in (bad1, bad2, bad3):
            break
    sym = "+" if op == "+" else "−"
    more = [frac_str(ans + Fraction(2, lcm(b, d))), frac_str(x * y), frac_str(ans * 2)]
    return Q(f"{a}/{b} {sym} {c}/{d} = ?", f"{a}/{b} {sym} {c}/{d} = ?", frac_str(ans), [bad1, bad2, bad3] + more,
             f"Common denominator {lcm(b, d)}, change both fractions, then work with the tops. Answer {frac_str(ans)}",
             f"সাধারণ হর {lcm(b, d)} নাও, দুটো ভগ্নাংশ বদলাও, তারপর লব নিয়ে কাজ করো। উত্তর {frac_str(ans)}")


def s_frac_compare():
    fr = set()
    while len(fr) < 4:
        d = ri(2, 12)
        fr.add(Fraction(ri(1, d - 1), d))
    fr = list(fr)
    big = max(fr)
    return Q(f"Which fraction is the largest: {', '.join(frac_str(f) for f in fr)}?",
             f"সবচেয়ে বড় ভগ্নাংশ কোনটি: {', '.join(frac_str(f) for f in fr)}?",
             frac_str(big), [frac_str(f) for f in fr if f != big],
             f"Change them to a common denominator (or to decimals) and compare. Largest: {frac_str(big)}",
             f"সবগুলোকে একই হরে (বা দশমিকে) বদলে তুলনা করো। সবচেয়ে বড়: {frac_str(big)}")


def s_decimal():
    a, b = ri(11, 99) / 10, ri(11, 99) / 10
    if random.random() < .5:
        ans = round(a + b, 1)
        return Q(f"{a} + {b} = ?", f"{a} + {b} = ?", f"{ans}", [f"{round(ans + 1, 1)}", f"{round(ans - .1, 1)}",
                 f"{int(a) + int(b)}.{int(round(a * 10)) % 10 + int(round(b * 10)) % 10}" if
                 int(round(a * 10)) % 10 + int(round(b * 10)) % 10 >= 10 else f"{round(ans + .1, 1)}"],
                 f"Line up the decimal points and add: {a} + {b} = {ans}",
                 f"দশমিক বিন্দু এক লাইনে রেখে যোগ করো: {a} + {b} = {ans}")
    a, b = max(a, b), min(a, b)
    ans = round(a - b, 1)
    return Q(f"{a} − {b} = ?", f"{a} − {b} = ?", f"{ans}", [f"{round(ans + 1, 1)}", f"{round(ans + .1, 1)}",
             f"{round(a + b, 1)}"], f"Line up the decimal points and subtract: {a} − {b} = {ans}",
             f"দশমিক বিন্দু এক লাইনে রেখে বিয়োগ করো: {a} − {b} = {ans}")


def s_hcf(big=False):
    g = ri(2, 15) if not big else ri(6, 40)
    a, b = random.sample(range(2, 10 if not big else 15), 2)
    while gcd(a, b) != 1:
        a, b = random.sample(range(2, 10 if not big else 15), 2)
    x, y = g * a, g * b
    return Q(f"Find the HCF (GCD) of {x} and {y}.", f"{x} আর {y}-এর গ.সা.গু. (HCF) নির্ণয় করো।", g,
             [x * y // g, g * 2, max(g // 2, 1) if g > 2 else g + 1],
             f"The biggest number that divides both is {g}.", f"যে সবচেয়ে বড় সংখ্যা দুটোকেই ভাগ করে তা হল {g}।")


def s_lcm():
    a, b = random.sample(range(2, 16), 2)
    ans = lcm(a, b)
    return Q(f"Find the LCM of {a} and {b}.", f"{a} আর {b}-এর ল.সা.গু. (LCM) নির্ণয় করো।", ans,
             [a * b if a * b != ans else ans * 2, gcd(a, b) if gcd(a, b) != ans else ans + a, ans + a],
             f"The smallest number both divide into is {ans}.", f"যে সবচেয়ে ছোট সংখ্যাকে দুটোই ভাগ করে তা হল {ans}।")


def s_factors_count():
    n = random.choice([6, 8, 10, 12, 15, 16, 18, 20, 24, 28, 30, 36, 40, 45, 48])
    fs = [k for k in range(1, n + 1) if n % k == 0]
    return Q(f"How many factors does {n} have?", f"{n}-এর কয়টি উৎপাদক (গুণনীয়ক) আছে?", len(fs), None,
             f"Factors of {n}: {', '.join(map(str, fs))} → {len(fs)} factors.",
             f"{n}-এর উৎপাদক: {', '.join(map(str, fs))} → {len(fs)}টি।")


def is_prime(n):
    return n > 1 and all(n % k for k in range(2, isqrt(n) + 1))


def s_prime_pick():
    p = random.choice([x for x in range(11, 98) if is_prime(x)])
    comp = random.sample([x for x in range(12, 99) if not is_prime(x) and x % 2], 3)
    return Q("Which of these is a prime number?", "কোনটি মৌলিক সংখ্যা?", str(p), comp,
             f"{p} has only two factors: 1 and {p}. The others can be divided further.",
             f"{p}-এর মাত্র দুটো উৎপাদক: 1 আর {p}। বাকিগুলো অন্য সংখ্যা দিয়েও ভাগ যায়।")


def s_rect():
    l, w = ri(4, 25), ri(2, 15)
    kind = random.choice(["ap", "pp", "sa", "sp"])
    if kind == "ap":
        return Q(f"A rectangle is {l} cm long and {w} cm wide. What is its area (sq cm)?",
                 f"একটি আয়তক্ষেত্রের দৈর্ঘ্য {l} সেমি, প্রস্থ {w} সেমি। ক্ষেত্রফল কত বর্গ সেমি?", l * w,
                 [2 * (l + w), l + w, l * w + l], f"Area = length × width = {l} × {w} = {l * w} sq cm",
                 f"ক্ষেত্রফল = দৈর্ঘ্য × প্রস্থ = {l} × {w} = {l * w} বর্গ সেমি")
    if kind == "pp":
        return Q(f"A rectangle is {l} cm long and {w} cm wide. What is its perimeter (cm)?",
                 f"একটি আয়তক্ষেত্রের দৈর্ঘ্য {l} সেমি, প্রস্থ {w} সেমি। পরিসীমা কত সেমি?", 2 * (l + w),
                 [l * w, l + w, 2 * l + w], f"Perimeter = 2 × (length + width) = 2 × ({l} + {w}) = {2 * (l + w)} cm",
                 f"পরিসীমা = 2 × (দৈর্ঘ্য + প্রস্থ) = 2 × ({l} + {w}) = {2 * (l + w)} সেমি")
    s = ri(3, 20)
    if kind == "sa":
        return Q(f"A square has a side of {s} cm. What is its area (sq cm)?",
                 f"একটি বর্গক্ষেত্রের বাহু {s} সেমি। ক্ষেত্রফল কত বর্গ সেমি?", s * s, [4 * s, 2 * s, s * s + s],
                 f"Area = side × side = {s} × {s} = {s * s} sq cm", f"ক্ষেত্রফল = বাহু × বাহু = {s} × {s} = {s * s} বর্গ সেমি")
    return Q(f"A square has a side of {s} cm. What is its perimeter (cm)?",
             f"একটি বর্গক্ষেত্রের বাহু {s} সেমি। পরিসীমা কত সেমি?", 4 * s, [s * s, 2 * s, 4 * s + 4],
             f"Perimeter = 4 × side = 4 × {s} = {4 * s} cm", f"পরিসীমা = 4 × বাহু = 4 × {s} = {4 * s} সেমি")


def s_cuboid():
    l, b, h = ri(2, 12), ri(2, 10), ri(2, 10)
    if random.random() < .3:
        return Q(f"What is the volume of a cube with edge {l} cm (cubic cm)?",
                 f"{l} সেমি ধারবিশিষ্ট একটি ঘনকের আয়তন কত ঘন সেমি?", l ** 3, [3 * l, l * l, 6 * l * l],
                 f"Volume = edge³ = {l}³ = {l ** 3} cubic cm", f"আয়তন = ধার³ = {l}³ = {l ** 3} ঘন সেমি")
    return Q(f"A box (cuboid) is {l} cm × {b} cm × {h} cm. What is its volume (cubic cm)?",
             f"একটি বাক্সের (আয়তঘন) মাপ {l} সেমি × {b} সেমি × {h} সেমি। আয়তন কত ঘন সেমি?", l * b * h,
             [l + b + h, 2 * (l * b + b * h + h * l), l * b], f"Volume = l × b × h = {l} × {b} × {h} = {l * b * h} cubic cm",
             f"আয়তন = দৈর্ঘ্য × প্রস্থ × উচ্চতা = {l} × {b} × {h} = {l * b * h} ঘন সেমি")


def s_circle():
    r = 7 * ri(1, 5)
    if random.random() < .5:
        return Q(f"Find the area of a circle of radius {r} cm (use π = 22/7), in sq cm.",
                 f"{r} সেমি ব্যাসার্ধের বৃত্তের ক্ষেত্রফল নির্ণয় করো (π = 22/7), বর্গ সেমিতে।", 22 * r * r // 7,
                 [44 * r // 7, 22 * r // 7, 22 * r * r // 7 * 2], f"Area = πr² = 22/7 × {r} × {r} = {22 * r * r // 7} sq cm",
                 f"ক্ষেত্রফল = πr² = 22/7 × {r} × {r} = {22 * r * r // 7} বর্গ সেমি")
    return Q(f"Find the circumference of a circle of radius {r} cm (use π = 22/7), in cm.",
             f"{r} সেমি ব্যাসার্ধের বৃত্তের পরিধি নির্ণয় করো (π = 22/7), সেমিতে।", 44 * r // 7,
             [22 * r // 7, 22 * r * r // 7, 44 * r // 7 + r], f"Circumference = 2πr = 2 × 22/7 × {r} = {44 * r // 7} cm",
             f"পরিধি = 2πr = 2 × 22/7 × {r} = {44 * r // 7} সেমি")


def s_percent_of():
    p = random.choice([5, 10, 15, 20, 25, 30, 40, 50, 75])
    n = 20 * ri(2, 25)
    ans = p * n // 100
    return Q(f"What is {p}% of {n}?", f"{n}-এর {p}% কত?", ans, [ans * 10, n - ans, p + n // 10],
             f"{p}% of {n} = {p}/100 × {n} = {ans}", f"{n}-এর {p}% = {p}/100 × {n} = {ans}")


def s_profit_loss():
    cp = 100 * ri(2, 20)
    p = random.choice([5, 10, 12, 15, 20, 25])
    gain = random.random() < .6
    sp = cp + cp * p // 100 if gain else cp - cp * p // 100
    if random.random() < .5:
        word_e, word_b = ("profit", "লাভ") if gain else ("loss", "ক্ষতি")
        return Q(f"An article bought for ₹{cp} is sold for ₹{sp}. Find the {word_e} percent.",
                 f"₹{cp}-এ কেনা একটি জিনিস ₹{sp}-এ বিক্রি হল। শতকরা {word_b} কত?", p,
                 [abs(sp - cp), p + 5, round(abs(sp - cp) * 100 / sp)],
                 f"{word_e.title()} = ₹{abs(sp - cp)}. {word_e.title()} % = {abs(sp - cp)}/{cp} × 100 = {p}%",
                 f"{word_b} = ₹{abs(sp - cp)}। শতকরা {word_b} = {abs(sp - cp)}/{cp} × 100 = {p}%")
    word_e, word_b = ("a profit", "লাভে") if gain else ("a loss", "ক্ষতিতে")
    return Q(f"Cost price ₹{cp}. It is sold at {word_e} of {p}%. Find the selling price (₹).",
             f"ক্রয়মূল্য ₹{cp}। {p}% {word_b} বিক্রি হলে বিক্রয়মূল্য কত টাকা?", sp,
             [cp * p // 100, 2 * cp - sp, sp + 10],
             f"SP = CP {'+' if gain else '−'} {p}% of CP = {cp} {'+' if gain else '−'} {cp * p // 100} = ₹{sp}",
             f"বিক্রয়মূল্য = {cp} {'+' if gain else '−'} {cp * p // 100} = ₹{sp}")


def s_discount():
    mp = 100 * ri(3, 30)
    d = random.choice([5, 10, 15, 20, 25, 30])
    sp = mp - mp * d // 100
    return Q(f"The marked price of a shirt is ₹{mp}. A discount of {d}% is given. Find the selling price (₹).",
             f"একটি জামার ধার্যমূল্য ₹{mp}। {d}% ছাড় দিলে বিক্রয়মূল্য কত টাকা?", sp, [mp * d // 100, mp + mp * d // 100, sp - 10],
             f"Discount = {d}% of {mp} = ₹{mp * d // 100}. SP = {mp} − {mp * d // 100} = ₹{sp}",
             f"ছাড় = {mp}-এর {d}% = ₹{mp * d // 100}। বিক্রয়মূল্য = {mp} − {mp * d // 100} = ₹{sp}")


def s_simple_interest():
    p, r, t = 100 * ri(5, 50), random.choice([4, 5, 6, 8, 10, 12]), ri(2, 5)
    si = p * r * t // 100
    if random.random() < .6:
        return Q(f"Find the simple interest on ₹{p} at {r}% per annum for {t} years (₹).",
                 f"বার্ষিক {r}% সরল সুদে ₹{p}-এর {t} বছরের সুদ কত টাকা?", si, [p + si, p * r // 100, si + p * r // 100],
                 f"SI = P × R × T / 100 = {p} × {r} × {t} / 100 = ₹{si}",
                 f"সুদ = আসল × হার × সময় / 100 = {p} × {r} × {t} / 100 = ₹{si}")
    return Q(f"Find the amount on ₹{p} at {r}% simple interest per annum after {t} years (₹).",
             f"বার্ষিক {r}% সরল সুদে ₹{p}-এর {t} বছর পরে সুদে-আসলে কত টাকা হবে?", p + si, [si, p + p * r // 100, p + si + 100],
             f"SI = {p} × {r} × {t} / 100 = ₹{si}. Amount = {p} + {si} = ₹{p + si}",
             f"সুদ = {p} × {r} × {t} / 100 = ₹{si}। সুদে-আসলে = {p} + {si} = ₹{p + si}")


def s_compound_interest():
    r, base = random.choice([(10, 100), (20, 100), (5, 400)])
    p = base * ri(5, 60)
    amt = p * (100 + r) ** 2 // 10000
    ci = amt - p
    if random.random() < .5:
        return Q(f"Find the compound interest on ₹{p} at {r}% per annum for 2 years, compounded yearly (₹).",
                 f"বার্ষিক {r}% চক্রবৃদ্ধি হারে ₹{p}-এর 2 বছরের চক্রবৃদ্ধি সুদ কত টাকা?", ci,
                 [2 * p * r // 100, amt, ci + p * r // 100],
                 f"A = P(1 + R/100)² = {p} × ({100 + r}/100)² = ₹{amt}. CI = {amt} − {p} = ₹{ci}",
                 f"সুদে-আসলে = {p} × ({100 + r}/100)² = ₹{amt}। চক্রবৃদ্ধি সুদ = {amt} − {p} = ₹{ci}")
    return Q(f"Find the amount on ₹{p} at {r}% per annum compound interest after 2 years (₹).",
             f"বার্ষিক {r}% চক্রবৃদ্ধি হারে ₹{p}-এর 2 বছর পরে সুদে-আসলে কত টাকা হবে?", amt,
             [p + 2 * p * r // 100, ci, amt + 100], f"A = P(1 + R/100)² = {p} × ({100 + r}/100)² = ₹{amt}",
             f"সুদে-আসলে = আসল × (1 + হার/100)² = {p} × ({100 + r}/100)² = ₹{amt}")


def s_ratio_share():
    a, b = random.sample(range(1, 8), 2)
    while gcd(a, b) != 1:
        a, b = random.sample(range(1, 8), 2)
    n = (a + b) * ri(3, 40)
    big = n * max(a, b) // (a + b)
    return Q(f"Divide ₹{n} in the ratio {a} : {b}. What is the larger share (₹)?",
             f"₹{n}-কে {a} : {b} অনুপাতে ভাগ করো। বড় অংশটি কত টাকা?", big,
             [n - big, n // max(a, b), big + n // (a + b)],
             f"Total parts = {a + b}. Larger share = {max(a, b)}/{a + b} × {n} = ₹{big}",
             f"মোট ভাগ = {a + b}। বড় অংশ = {max(a, b)}/{a + b} × {n} = ₹{big}")


def s_unitary():
    n, each = ri(2, 12), ri(5, 60)
    m = ri(2, 15)
    while m == n:
        m = ri(2, 15)
    return Q(f"{n} notebooks cost ₹{n * each}. What is the cost of {m} notebooks (₹)?",
             f"{n}টি খাতার দাম ₹{n * each}। {m}টি খাতার দাম কত টাকা?", m * each,
             [n * each + m, m * each + each, n * each * m],
             f"Cost of 1 = {n * each} ÷ {n} = ₹{each}. Cost of {m} = {m} × {each} = ₹{m * each}",
             f"1টির দাম = {n * each} ÷ {n} = ₹{each}। {m}টির দাম = {m} × {each} = ₹{m * each}")


def s_speed():
    s, t = random.choice([30, 40, 45, 50, 60, 72, 80]), ri(2, 6)
    return Q(f"A bus travels {s * t} km in {t} hours. What is its speed (km/h)?",
             f"একটি বাস {t} ঘণ্টায় {s * t} কিমি যায়। তার গতিবেগ কত কিমি/ঘণ্টা?", s, [s * t * t, s + t, s - 5],
             f"Speed = distance ÷ time = {s * t} ÷ {t} = {s} km/h", f"গতিবেগ = দূরত্ব ÷ সময় = {s * t} ÷ {t} = {s} কিমি/ঘণ্টা")


def s_average():
    n = ri(3, 6)
    m = ri(30, 80)
    nums = [m + ri(-5, 5) for _ in range(n - 1)]
    nums.append(m * n - sum(nums))
    return Q(f"Find the average (mean) of {', '.join(map(str, nums))}.",
             f"{', '.join(map(str, nums))}-এর গড় নির্ণয় করো।", m, [sum(nums), m + 1, sum(nums) // (n + 1)],
             f"Sum = {sum(nums)}, count = {n}. Mean = {sum(nums)} ÷ {n} = {m}",
             f"যোগফল = {sum(nums)}, সংখ্যা {n}টি। গড় = {sum(nums)} ÷ {n} = {m}")


def s_median():
    nums = random.sample(range(5, 60), random.choice([5, 7]))
    med = sorted(nums)[len(nums) // 2]
    return Q(f"Find the median of {', '.join(map(str, nums))}.", f"{', '.join(map(str, nums))}-এর মধ্যমা নির্ণয় করো।",
             med, [nums[len(nums) // 2] if nums[len(nums) // 2] != med else med + 1, sum(nums) // len(nums) if
                   sum(nums) // len(nums) != med else med - 1, sorted(nums)[len(nums) // 2 + 1]],
             f"Arrange in order: {', '.join(map(str, sorted(nums)))}. The middle value is {med}.",
             f"ছোট থেকে বড় সাজাও: {', '.join(map(str, sorted(nums)))}। মাঝের মান {med}।")


def s_mode():
    base = random.sample(range(2, 30), 4)
    mo = base[0]
    nums = base + [mo, mo]
    if random.random() < .5:
        nums.append(base[1])
    random.shuffle(nums)
    return Q(f"Find the mode of {', '.join(map(str, nums))}.", f"{', '.join(map(str, nums))}-এর সংখ্যাগুরুমান নির্ণয় করো।",
             mo, [x for x in base[1:]], f"{mo} appears most often ({nums.count(mo)} times).",
             f"{mo} সবচেয়ে বেশিবার ({nums.count(mo)} বার) এসেছে।")


def s_integers():
    a, b = ri(-30, 30), ri(-30, 30)
    if b == 0:
        b = -7
    op = random.choice(["+", "−", "×"])
    ans = a + b if op == "+" else a - b if op == "−" else a * b
    bs = f"({b})" if b < 0 else str(b)
    return Q(f"{a} {op} {bs} = ?", f"{a} {op} {bs} = ?", ans, [-ans if ans else 1, ans + 2, (a - b if op == '+' else a + b) if op != "×" else -ans + 1],
             f"Use the sign rules carefully: {a} {op} {bs} = {ans}", f"চিহ্নের নিয়ম মেনে: {a} {op} {bs} = {ans}")


def s_lin_eq(neg=False):
    x = ri(-12, 15) if neg else ri(1, 15)
    a = ri(2, 9)
    b = ri(-20, 20) if neg else ri(1, 20)
    c = a * x + b
    bs = f"+ {b}" if b >= 0 else f"− {-b}"
    return Q(f"Solve for x: {a}x {bs} = {c}", f"x-এর মান নির্ণয় করো: {a}x {bs} = {c}", x,
             [x + 1, -x if x else 2, (c + b) // a if (c + b) // a != x else x + 2],
             f"{a}x = {c} {'−' if b >= 0 else '+'} {abs(b)} = {a * x}, so x = {a * x} ÷ {a} = {x}",
             f"{a}x = {c} {'−' if b >= 0 else '+'} {abs(b)} = {a * x}, তাই x = {a * x} ÷ {a} = {x}")


def s_simul():
    x, y = ri(1, 15), ri(1, 15)
    a, b = ri(1, 4), ri(1, 4)
    e1 = f"{'' if a == 1 else a}x + {'' if b == 1 else b}y = {a * x + b * y}"
    e2 = f"x − y = {x - y}" if x >= y else f"y − x = {y - x}"
    if random.random() < .5:
        return Q(f"Solve: {e1} and {e2}. Find x.", f"সমাধান করো: {e1} এবং {e2}। x-এর মান কত?", x, [y, x + 1, x + y],
                 f"Use the second equation to replace one variable, then solve: x = {x}, y = {y}",
                 f"দ্বিতীয় সমীকরণ থেকে একটি চলের মান বসিয়ে সমাধান করো: x = {x}, y = {y}")
    return Q(f"Solve: {e1} and {e2}. Find y.", f"সমাধান করো: {e1} এবং {e2}। y-এর মান কত?", y, [x, y + 1, x + y],
             f"Use the second equation to replace one variable, then solve: x = {x}, y = {y}",
             f"দ্বিতীয় সমীকরণ থেকে একটি চলের মান বসিয়ে সমাধান করো: x = {x}, y = {y}")


def s_power():
    a, n = random.choice([(2, ri(3, 10)), (3, ri(2, 5)), (5, ri(2, 4)), (ri(4, 12), 2), (10, ri(2, 5))])
    if random.random() < .4:
        m = ri(1, 3)
        return Q(f"Find the value of {a}^{n + m} ÷ {a}^{m}.", f"{a}^{n + m} ÷ {a}^{m}-এর মান নির্ণয় করো।", a ** n,
                 [a ** (n + 1), a * n, a ** (n - 1)], f"Subtract the powers: {a}^({n + m} − {m}) = {a}^{n} = {a ** n}",
                 f"ঘাত বিয়োগ করো: {a}^({n + m} − {m}) = {a}^{n} = {a ** n}")
    return Q(f"Find the value of {a}^{n}.", f"{a}^{n}-এর মান নির্ণয় করো।", a ** n, [a * n, a ** (n + 1), a ** n + a],
             f"{a}^{n} means {a} multiplied {n} times = {a ** n}", f"{a}^{n} মানে {a}-কে {n} বার গুণ = {a ** n}")


def s_square_root():
    n = ri(11, 35)
    if random.random() < .5:
        return Q(f"Find √{n * n}.", f"√{n * n}-এর মান নির্ণয় করো।", n, [n + 1, n - 1, n * 2],
                 f"{n} × {n} = {n * n}, so √{n * n} = {n}", f"{n} × {n} = {n * n}, তাই √{n * n} = {n}")
    return Q(f"Find the square of {n}.", f"{n}-এর বর্গ নির্ণয় করো।", n * n, [n * 2, n * n + n, n * n - 1],
             f"{n}² = {n} × {n} = {n * n}", f"{n}² = {n} × {n} = {n * n}")


def s_cube_root():
    n = ri(2, 15)
    if random.random() < .5:
        return Q(f"Find the cube root of {n ** 3}.", f"{n ** 3}-এর ঘনমূল নির্ণয় করো।", n, [n + 1, n * 3, n - 1],
                 f"{n} × {n} × {n} = {n ** 3}, so ∛{n ** 3} = {n}", f"{n} × {n} × {n} = {n ** 3}, তাই ∛{n ** 3} = {n}")
    return Q(f"Find the cube of {n}.", f"{n}-এর ঘন নির্ণয় করো।", n ** 3, [3 * n, n * n, n ** 3 + n],
             f"{n}³ = {n} × {n} × {n} = {n ** 3}", f"{n}³ = {n} × {n} × {n} = {n ** 3}")


def poly_str(cs):
    """[a, b, c] -> 'ax² + bx + c' (nice signs)."""
    terms, deg = [], len(cs) - 1
    for i, c in enumerate(cs):
        p = deg - i
        if c == 0:
            continue
        var = "" if p == 0 else "x" if p == 1 else "x²" if p == 2 else "x³" if p == 3 else f"x^{p}"
        num = str(abs(c)) if (abs(c) != 1 or p == 0) else ""
        terms.append(("− " if c < 0 else "+ ") + num + var)
    s = " ".join(terms)
    return s[2:] if s.startswith("+ ") else "−" + s[2:]


def s_alg_eval():
    a, b, c = ri(1, 5), ri(-9, 9), ri(-9, 9)
    x = ri(-4, 5)
    val = a * x * x + b * x + c
    return Q(f"If x = {x}, find the value of {poly_str([a, b, c])}.", f"x = {x} হলে {poly_str([a, b, c])}-এর মান কত?",
             val, [val + 2 * b * x if b * x else val + 3, a * x * 2 + b * x + c, val - 2 * c if c else val + 1],
             f"Put x = {x}: {a}×({x})² {'+' if b >= 0 else '−'} {abs(b)}×({x}) {'+' if c >= 0 else '−'} {abs(c)} = {val}",
             f"x = {x} বসাও: {a}×({x})² {'+' if b >= 0 else '−'} {abs(b)}×({x}) {'+' if c >= 0 else '−'} {abs(c)} = {val}")


def s_identity():
    a, b = ri(2, 12), ri(1, 9)
    kind = random.choice(["sq", "diff"])
    if kind == "sq":
        return Q(f"Using (a + b)² = a² + 2ab + b², find ({a * 10} + {b})².",
                 f"(a + b)² = a² + 2ab + b² সূত্র ব্যবহার করে ({a * 10} + {b})²-এর মান নির্ণয় করো।",
                 (a * 10 + b) ** 2, [(a * 10) ** 2 + b * b, (a * 10 + b) ** 2 + 10, 2 * (a * 10 + b)],
                 f"{a * 10}² + 2×{a * 10}×{b} + {b}² = {(a * 10) ** 2} + {20 * a * b} + {b * b} = {(a * 10 + b) ** 2}",
                 f"{a * 10}² + 2×{a * 10}×{b} + {b}² = {(a * 10) ** 2} + {20 * a * b} + {b * b} = {(a * 10 + b) ** 2}")
    x, y = a * 10 + b, a * 10 - b
    return Q(f"Using a² − b² = (a + b)(a − b), find {x}² − {y}².",
             f"a² − b² = (a + b)(a − b) সূত্র ব্যবহার করে {x}² − {y}²-এর মান নির্ণয় করো।",
             x * x - y * y, [(x - y) ** 2, x * x - y * y + 10, x + y],
             f"({x} + {y})({x} − {y}) = {x + y} × {x - y} = {x * x - y * y}",
             f"({x} + {y})({x} − {y}) = {x + y} × {x - y} = {x * x - y * y}")


def s_factorise():
    p, q = random.sample([n for n in range(-8, 9) if n], 2)
    expr = poly_str([1, p + q, p * q])
    sgn = lambda n: f"(x + {n})" if n > 0 else f"(x − {-n})"
    ans = sgn(p) + sgn(q)
    wrong = [sgn(-p) + sgn(-q), sgn(p) + sgn(-q), sgn(p * q if abs(p * q) < 40 else p + 1) + sgn(1 if p + q != 1 else 2)]
    wrong += [sgn(-p) + sgn(q), sgn(p + 1) + sgn(q - 1) if p + 1 and q - 1 else sgn(p + 2) + sgn(q), sgn(p - 1) + sgn(q + 2)]
    wrong = [w for w in wrong if w != ans and w != sgn(q) + sgn(p) and "x + 0" not in w and "x − 0" not in w]
    return Q(f"Factorise: {expr}", f"উৎপাদকে বিশ্লেষণ করো: {expr}", ans, wrong,
             f"Find two numbers that add to {p + q} and multiply to {p * q}: {p} and {q}.",
             f"এমন দুটো সংখ্যা খোঁজো যাদের যোগফল {p + q} আর গুণফল {p * q}: {p} আর {q}।")


def s_poly_remainder():
    cs = [ri(1, 3), ri(-6, 6), ri(-6, 6), ri(-9, 9)]
    k = ri(-3, 3)
    val = sum(c * k ** (3 - i) for i, c in enumerate(cs))
    div = f"(x − {k})" if k > 0 else f"(x + {-k})" if k < 0 else "x"
    return Q(f"Find the remainder when p(x) = {poly_str(cs)} is divided by {div}.",
             f"p(x) = {poly_str(cs)}-কে {div} দিয়ে ভাগ করলে ভাগশেষ কত?", val,
             [sum(c * (-k) ** (3 - i) for i, c in enumerate(cs)) if k else val + 1, val + cs[-1] if cs[-1] else val + 2, val - 1],
             f"Remainder theorem: remainder = p({k}) = {val}", f"ভাগশেষ উপপাদ্য: ভাগশেষ = p({k}) = {val}")


def s_zeroes_sum():
    p, q = ri(-9, 9), ri(-9, 9)
    expr = poly_str([1, -(p + q), p * q])
    if random.random() < .5:
        return Q(f"Find the sum of the zeroes of {expr}.", f"{expr} বহুপদীর শূন্যগুলোর যোগফল কত?", p + q,
                 [-(p + q) if p + q else 1, p * q, p + q + 1], f"Sum of zeroes = −b/a = {p + q} (zeroes are {p} and {q}).",
                 f"শূন্যগুলোর যোগফল = −b/a = {p + q} (শূন্য দুটি {p} ও {q})।")
    return Q(f"Find the product of the zeroes of {expr}.", f"{expr} বহুপদীর শূন্যগুলোর গুণফল কত?", p * q,
             [-(p * q) if p * q else 1, p + q, p * q + 1], f"Product of zeroes = c/a = {p * q} (zeroes are {p} and {q}).",
             f"শূন্যগুলোর গুণফল = c/a = {p * q} (শূন্য দুটি {p} ও {q})।")


def s_quadratic():
    p, q = random.sample(range(-9, 13), 2)
    expr = poly_str([1, -(p + q), p * q])
    big, small = max(p, q), min(p, q)
    if random.random() < .5:
        return Q(f"Solve {expr} = 0. What is the larger root?", f"{expr} = 0 সমাধান করো। বড় বীজটি কত?", big,
                 [small, -big if big else 1, -small if -small != big else big + 1],
                 f"{expr} = (x − {p})(x − {q}) → x = {p} or {q}. Larger root = {big}".replace("− -", "+ "),
                 f"{expr} = (x − {p})(x − {q}) → x = {p} বা {q}। বড় বীজ = {big}".replace("− -", "+ "))
    return Q(f"Solve {expr} = 0. What is the smaller root?", f"{expr} = 0 সমাধান করো। ছোট বীজটি কত?", small,
             [big, -small if small else 1, -big if -big != small else small - 1],
             f"{expr} = (x − {p})(x − {q}) → x = {p} or {q}. Smaller root = {small}".replace("− -", "+ "),
             f"{expr} = (x − {p})(x − {q}) → x = {p} বা {q}। ছোট বীজ = {small}".replace("− -", "+ "))


def s_ap():
    a, d, n = ri(-10, 20), ri(-5, 9) or 3, ri(8, 25)
    seq = ", ".join(str(a + d * k) for k in range(4))
    if random.random() < .5:
        t = a + (n - 1) * d
        return Q(f"Find the {n}th term of the AP: {seq}, ...", f"সমান্তর প্রগতি {seq}, ...-এর {n}-তম পদ নির্ণয় করো।", t,
                 [a + n * d, t + d if d else t + 1, a * n], f"aₙ = a + (n − 1)d = {a} + {n - 1}×({d}) = {t}",
                 f"aₙ = a + (n − 1)d = {a} + {n - 1}×({d}) = {t}")
    s = n * (2 * a + (n - 1) * d) // 2
    return Q(f"Find the sum of the first {n} terms of the AP: {seq}, ...",
             f"সমান্তর প্রগতি {seq}, ...-এর প্রথম {n}টি পদের যোগফল নির্ণয় করো।", s,
             [n * (2 * a + n * d) // 2, s + n, a + (n - 1) * d], f"Sₙ = n/2 × [2a + (n − 1)d] = {n}/2 × [{2 * a} + {(n - 1) * d}] = {s}",
             f"Sₙ = n/2 × [2a + (n − 1)d] = {n}/2 × [{2 * a} + {(n - 1) * d}] = {s}")


TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (6, 8, 10), (9, 12, 15), (20, 21, 29)]


def s_pythagoras():
    a, b, c = random.choice(TRIPLES)
    k = random.choice([1, 1, 2, 3])
    a, b, c = a * k, b * k, c * k
    if random.random() < .5:
        return Q(f"The two shorter sides of a right-angled triangle are {a} cm and {b} cm. Find the hypotenuse (cm).",
                 f"একটি সমকোণী ত্রিভুজের সমকোণ সংলগ্ন বাহু দুটি {a} সেমি ও {b} সেমি। অতিভুজ কত সেমি?", c,
                 [a + b, c + 1, b + 1 if b + 1 != c else c + 2], f"c² = {a}² + {b}² = {a * a + b * b}, so c = {c} cm",
                 f"অতিভুজ² = {a}² + {b}² = {a * a + b * b}, তাই অতিভুজ = {c} সেমি")
    return Q(f"In a right-angled triangle the hypotenuse is {c} cm and one side is {a} cm. Find the other side (cm).",
             f"একটি সমকোণী ত্রিভুজের অতিভুজ {c} সেমি এবং একটি বাহু {a} সেমি। অপর বাহুটি কত সেমি?", b,
             [c - a, b + 1, c + a], f"b² = {c}² − {a}² = {c * c - a * a}, so b = {b} cm",
             f"বাহু² = {c}² − {a}² = {c * c - a * a}, তাই বাহু = {b} সেমি")


def s_angles():
    kind = random.choice(["comp", "supp", "tri"])
    if kind == "comp":
        x = ri(10, 80)
        return Q(f"Find the complement of {x}°.", f"{x}°-এর পূরক কোণ কত ডিগ্রি?", 90 - x, [180 - x, 90 + x, 100 - x],
                 f"Complementary angles add up to 90°: 90 − {x} = {90 - x}°",
                 f"পূরক কোণের যোগফল 90°: 90 − {x} = {90 - x}°")
    if kind == "supp":
        x = ri(20, 160)
        return Q(f"Find the supplement of {x}°.", f"{x}°-এর সম্পূরক কোণ কত ডিগ্রি?", 180 - x, [90 - x if x < 90 else 360 - x, 180 + x, 170 - x],
                 f"Supplementary angles add up to 180°: 180 − {x} = {180 - x}°",
                 f"সম্পূরক কোণের যোগফল 180°: 180 − {x} = {180 - x}°")
    a, b = ri(25, 85), ri(25, 85)
    return Q(f"Two angles of a triangle are {a}° and {b}°. Find the third angle (degrees).",
             f"একটি ত্রিভুজের দুটি কোণ {a}° ও {b}°। তৃতীয় কোণটি কত ডিগ্রি?", 180 - a - b, [360 - a - b, 90 - a + b if 90 - a + b > 0 else a, a + b],
             f"Angles of a triangle add up to 180°: 180 − {a} − {b} = {180 - a - b}°",
             f"ত্রিভুজের তিন কোণের যোগফল 180°: 180 − {a} − {b} = {180 - a - b}°")


def s_distance():
    a, b, c = random.choice(TRIPLES[:5])
    x1, y1 = ri(-5, 5), ri(-5, 5)
    sx, sy = random.choice([1, -1]), random.choice([1, -1])
    x2, y2 = x1 + sx * a, y1 + sy * b
    return Q(f"Find the distance between the points ({x1}, {y1}) and ({x2}, {y2}).",
             f"({x1}, {y1}) এবং ({x2}, {y2}) বিন্দু দুটির দূরত্ব নির্ণয় করো।", c, [a + b, c * c, c + 1],
             f"d = √[({x2} − {x1})² + ({y2} − {y1})²] = √({a * a} + {b * b}) = {c}",
             f"দূরত্ব = √[({x2} − {x1})² + ({y2} − {y1})²] = √({a * a} + {b * b}) = {c}")


def s_midpoint():
    x1, y1 = ri(-8, 8), ri(-8, 8)
    x2, y2 = x1 + 2 * ri(-5, 5), y1 + 2 * ri(-5, 5)
    mx, my = (x1 + x2) // 2, (y1 + y2) // 2
    p = lambda a, b: f"({a}, {b})"
    return Q(f"Find the midpoint of ({x1}, {y1}) and ({x2}, {y2}).", f"({x1}, {y1}) এবং ({x2}, {y2})-এর মধ্যবিন্দু নির্ণয় করো।",
             p(mx, my), [p(x2 - x1, y2 - y1), p(my, mx) if mx != my else p(mx + 1, my), p(x1 + x2, y1 + y2),
                        p((x2 - x1) // 2, (y2 - y1) // 2), p(mx + 1, my - 1), p(mx - 1, my + 1)],
             f"Midpoint = ((x₁ + x₂)/2, (y₁ + y₂)/2) = {p(mx, my)}", f"মধ্যবিন্দু = ((x₁ + x₂)/2, (y₁ + y₂)/2) = {p(mx, my)}")


TRIG = {("sin", 0): "0", ("sin", 30): "1/2", ("sin", 45): "1/√2", ("sin", 60): "√3/2", ("sin", 90): "1",
        ("cos", 0): "1", ("cos", 30): "√3/2", ("cos", 45): "1/√2", ("cos", 60): "1/2", ("cos", 90): "0",
        ("tan", 0): "0", ("tan", 30): "1/√3", ("tan", 45): "1", ("tan", 60): "√3"}


def s_trig_value():
    (f, a), v = random.choice(list(TRIG.items()))
    pool = ["0", "1/2", "1/√2", "√3/2", "1", "√3", "1/√3", "2"]
    wrong = random.sample([x for x in pool if x != v], 3)
    return Q(f"What is the value of {f} {a}°?", f"{f} {a}°-এর মান কত?", v, wrong,
             f"From the standard table: {f} {a}° = {v}", f"আদর্শ মানের তালিকা থেকে: {f} {a}° = {v}")


def s_trig_eval():
    a, b, c = 2 * ri(1, 4), ri(1, 5), 2 * ri(1, 4)
    val = a // 2 + b + c // 2
    return Q(f"Find the value of {a} sin 30° + {b} tan 45° + {c} cos 60°.",
             f"{a} sin 30° + {b} tan 45° + {c} cos 60°-এর মান নির্ণয় করো।", val, [a + b + c, val + 1, a // 2 + c // 2],
             f"sin 30° = 1/2, tan 45° = 1, cos 60° = 1/2 → {a // 2} + {b} + {c // 2} = {val}",
             f"sin 30° = 1/2, tan 45° = 1, cos 60° = 1/2 → {a // 2} + {b} + {c // 2} = {val}")


def s_probability():
    kind = random.choice(["die", "bag", "coin"])
    if kind == "die":
        ev = random.choice([("an even number", "জোড় সংখ্যা", 3), ("a number greater than 4", "4-এর বেশি সংখ্যা", 2),
                            ("a prime number", "মৌলিক সংখ্যা", 3), ("a multiple of 3", "3-এর গুণিতক", 2),
                            ("the number 6", "6", 1)])
        e, b, k = ev
        ans = frac_str(Fraction(k, 6))
        return Q(f"A die is rolled once. What is the probability of getting {e}?",
                 f"একটি ছক্কা একবার ছোড়া হল। {b} পড়ার সম্ভাবনা কত?", ans,
                 [x for x in ["1/6", "1/3", "1/2", "2/3", "5/6"] if x != ans][:3],
                 f"Favourable outcomes = {k}, total = 6. P = {k}/6 = {ans}", f"অনুকূল ফল = {k}, মোট = 6। সম্ভাবনা = {k}/6 = {ans}")
    if kind == "bag":
        r, bl = ri(2, 9), ri(2, 9)
        ans = frac_str(Fraction(r, r + bl))
        return Q(f"A bag has {r} red and {bl} blue balls. One ball is drawn at random. P(red) = ?",
                 f"একটি থলিতে {r}টি লাল ও {bl}টি নীল বল আছে। যেকোনো একটি বল তোলা হল। লাল হওয়ার সম্ভাবনা কত?", ans,
                 [f"{r}/{bl}", frac_str(Fraction(bl, r + bl)), f"1/{r + bl}", f"{r + 1}/{r + bl}", "1/3", "2/3"],
                 f"P(red) = red ÷ total = {r}/{r + bl} = {ans}", f"লাল হওয়ার সম্ভাবনা = লাল ÷ মোট = {r}/{r + bl} = {ans}")
    return Q("Two coins are tossed together. What is the probability of getting two heads?",
             "দুটি মুদ্রা একসাথে ছোড়া হল। দুটোই হেড পড়ার সম্ভাবনা কত?", "1/4", ["1/2", "1/3", "3/4"],
             "Outcomes: HH, HT, TH, TT. Only 1 of 4 is HH → 1/4", "ফল: HH, HT, TH, TT। 4টির মধ্যে 1টি HH → 1/4")


def s_solid():
    kind = random.choice(["cyl", "cone", "sphere", "cylcsa"])
    r = 7 * ri(1, 3)
    if kind == "cyl":
        h = ri(2, 20)
        v = 22 * r * r * h // 7
        return Q(f"Find the volume of a cylinder with radius {r} cm and height {h} cm (π = 22/7), in cubic cm.",
                 f"ব্যাসার্ধ {r} সেমি ও উচ্চতা {h} সেমি এমন একটি লম্ব বৃত্তাকার চোঙের আয়তন নির্ণয় করো (π = 22/7), ঘন সেমিতে।", v,
                 [v // 3 if v % 3 == 0 else v + 22, 44 * r * h // 7, v * 2], f"V = πr²h = 22/7 × {r}² × {h} = {v} cubic cm",
                 f"আয়তন = πr²h = 22/7 × {r}² × {h} = {v} ঘন সেমি")
    if kind == "cylcsa":
        h = ri(2, 20)
        v = 44 * r * h // 7
        return Q(f"Find the curved surface area of a cylinder with radius {r} cm and height {h} cm (π = 22/7), in sq cm.",
                 f"ব্যাসার্ধ {r} সেমি ও উচ্চতা {h} সেমি এমন চোঙের বক্রতলের ক্ষেত্রফল নির্ণয় করো (π = 22/7), বর্গ সেমিতে।", v,
                 [22 * r * r * h // 7, 22 * r * h // 7, v + 44 * r * r // 7], f"CSA = 2πrh = 2 × 22/7 × {r} × {h} = {v} sq cm",
                 f"বক্রতল = 2πrh = 2 × 22/7 × {r} × {h} = {v} বর্গ সেমি")
    if kind == "cone":
        h = 3 * ri(1, 8)
        v = 22 * r * r * h // 21
        return Q(f"Find the volume of a cone with radius {r} cm and height {h} cm (π = 22/7), in cubic cm.",
                 f"ব্যাসার্ধ {r} সেমি ও উচ্চতা {h} সেমি এমন একটি শঙ্কুর আয়তন নির্ণয় করো (π = 22/7), ঘন সেমিতে।", v,
                 [v * 3, v * 2, v + 22], f"V = ⅓πr²h = ⅓ × 22/7 × {r}² × {h} = {v} cubic cm",
                 f"আয়তন = ⅓πr²h = ⅓ × 22/7 × {r}² × {h} = {v} ঘন সেমি")
    v = 88 * r * r // 7
    return Q(f"Find the surface area of a sphere of radius {r} cm (π = 22/7), in sq cm.",
             f"{r} সেমি ব্যাসার্ধের একটি গোলকের পৃষ্ঠতলের ক্ষেত্রফল নির্ণয় করো (π = 22/7), বর্গ সেমিতে।", v,
             [v // 2, v // 4, 88 * r * r * r // 21], f"S = 4πr² = 4 × 22/7 × {r}² = {v} sq cm",
             f"পৃষ্ঠতল = 4πr² = 4 × 22/7 × {r}² = {v} বর্গ সেমি")


def s_irrational():
    sq = [4, 9, 16, 25, 36, 49]
    non = random.choice([2, 3, 5, 6, 7, 8, 10, 11])
    rationals = random.sample([f"√{random.choice(sq)}", "0.25", "3/4", "1.5", "22/7", "0.333..."], 3)
    return Q("Which of these is an irrational number?", "কোনটি অমূলদ সংখ্যা?", f"√{non}", rationals,
             f"√{non} is not a perfect square root, so it can't be written as p/q.",
             f"{non} পূর্ণবর্গ নয়, তাই √{non}-কে p/q আকারে লেখা যায় না।")


def s_surd():
    k, m = ri(2, 9), random.choice([2, 3, 5, 6, 7])
    ans = f"{k}√{m}"
    return Q(f"Simplify √{k * k * m}.", f"√{k * k * m}-কে সরল করো।", ans,
             [f"{m}√{k}", f"{k * k}√{m}", f"{k + 1}√{m}", f"{k - 1}√{m}", f"{k}√{m + 1}"],
             f"√{k * k * m} = √({k * k} × {m}) = {k}√{m}", f"√{k * k * m} = √({k * k} × {m}) = {k}√{m}")


def s_log():
    b = random.choice([2, 3, 5, 10])
    lg = "log" + str(b).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))   # log₂, log₁₀ ...
    if random.random() < .5:
        n = ri(1, 5 if b != 10 else 4)
        return Q(f"Find the value of {lg} {b ** n}.", f"{lg} {b ** n}-এর মান কত?", n,
                 [b ** n // b, n + 1, b * n], f"{b}^{n} = {b ** n}, so {lg} {b ** n} = {n}",
                 f"{b}^{n} = {b ** n}, তাই {lg} {b ** n} = {n}")
    m, n = ri(1, 3), ri(1, 3)
    return Q(f"Find {lg} {b ** m} + {lg} {b ** n}.", f"{lg} {b ** m} + {lg} {b ** n}-এর মান কত?",
             m + n, [m * n if m * n != m + n else m + n + 1, b ** (m + n), m + n - 1],
             f"log a + log b = log(ab) = {lg} {b ** (m + n)} = {m + n}", f"log a + log b = log(ab) = {lg} {b ** (m + n)} = {m + n}")


def s_sets():
    ab = ri(2, 10)
    a, b = ab + ri(2, 15), ab + ri(2, 15)
    return Q(f"n(A) = {a}, n(B) = {b} and n(A ∩ B) = {ab}. Find n(A ∪ B).",
             f"n(A) = {a}, n(B) = {b} এবং n(A ∩ B) = {ab}। n(A ∪ B) কত?", a + b - ab, [a + b, a + b - 2 * ab, a - ab],
             f"n(A ∪ B) = n(A) + n(B) − n(A ∩ B) = {a} + {b} − {ab} = {a + b - ab}",
             f"n(A ∪ B) = n(A) + n(B) − n(A ∩ B) = {a} + {b} − {ab} = {a + b - ab}")


def s_gst():
    p = 100 * ri(2, 60)
    r = random.choice([5, 12, 18, 28])
    tax = p * r // 100
    if random.random() < .5:
        return Q(f"An item costs ₹{p} before tax. GST is {r}%. What is the price including GST (₹)?",
                 f"একটি জিনিসের কর-ছাড়া দাম ₹{p}। GST {r}% হলে GST সহ দাম কত টাকা?", p + tax, [tax, p + tax // 2, p - tax],
                 f"GST = {r}% of {p} = ₹{tax}. Price = {p} + {tax} = ₹{p + tax}", f"GST = {p}-এর {r}% = ₹{tax}। দাম = {p} + {tax} = ₹{p + tax}")
    p, tax = 2 * p, 2 * tax          # keeps CGST (half of GST) a whole number
    return Q(f"An intra-state sale of ₹{p} has GST {r}%. How much is the CGST (₹)?",
             f"রাজ্যের ভিতরে ₹{p}-এর বিক্রিতে GST {r}%। CGST কত টাকা?", tax // 2,
             [tax, tax * 2, p + tax // 2],
             f"CGST = SGST = half the GST = {r // 2}% of {p} = ₹{tax // 2}", f"CGST = SGST = GST-এর অর্ধেক = {p}-এর {r // 2}% = ₹{tax // 2}")


def s_recurring_deposit():
    n = random.choice([12, 24])
    r = random.choice([6, 8, 9, 10, 12])
    p = (200 if n == 12 else 100) * ri(2, 15)
    interest = p * n * (n + 1) // 2 * r // 1200
    return Q(f"₹{p} is deposited every month in a recurring deposit for {n} months at {r}% p.a. Find the interest (₹).",
             f"একটি রেকারিং ডিপোজিটে প্রতি মাসে ₹{p} করে {n} মাস জমা হল, সুদের হার বার্ষিক {r}%। সুদ কত টাকা?", interest,
             [p * n * r // 100, interest + p, interest * 2],
             f"I = P × n(n+1)/2 × 1/12 × r/100 = {p} × {n * (n + 1) // 2} × 1/12 × {r}/100 = ₹{interest}",
             f"সুদ = P × n(n+1)/2 × 1/12 × r/100 = {p} × {n * (n + 1) // 2} × 1/12 × {r}/100 = ₹{interest}")


def s_shares():
    n, fv, r = 10 * ri(5, 50), random.choice([10, 20, 50, 100]), random.choice([5, 8, 10, 12, 15])
    div = n * fv * r // 100
    return Q(f"A man holds {n} shares of face value ₹{fv}. The company declares a {r}% dividend. Find his dividend (₹).",
             f"একজন ব্যক্তির কাছে ₹{fv} অভিহিত মূল্যের {n}টি শেয়ার আছে। কোম্পানি {r}% লভ্যাংশ দিলে তিনি কত টাকা পাবেন?", div,
             [n * fv, div * 10, n * r], f"Dividend = {n} × {r}% of ₹{fv} = {n} × {fv * r / 100:g} = ₹{div}",
             f"লভ্যাংশ = {n} × ₹{fv}-এর {r}% = {n} × {fv * r / 100:g} = ₹{div}")


def s_matrix():
    a, b, c, d = (ri(-4, 5) for _ in range(4))
    e, f, g, h = (ri(-4, 5) for _ in range(4))
    pos = random.choice([("top-left", "উপরের বাঁদিকের", a * e + b * g), ("top-right", "উপরের ডানদিকের", a * f + b * h),
                         ("bottom-left", "নিচের বাঁদিকের", c * e + d * g)])
    pe, pb, val = pos
    return Q(f"A = [{a} {b}; {c} {d}], B = [{e} {f}; {g} {h}]. Find the {pe} element of AB.",
             f"A = [{a} {b}; {c} {d}], B = [{e} {f}; {g} {h}]। AB-এর {pb} পদটি কত?", val,
             [a * e + c * g if a * e + c * g != val else val + 1, a * e * b * g if a * e * b * g != val else val - 1, val + 2],
             "Multiply the row of A by the column of B and add: answer " + str(val),
             f"A-এর সারি আর B-এর স্তম্ভ গুণ করে যোগ করো: উত্তর {val}")


def s_partnership():
    a, b = 1000 * ri(2, 9), 1000 * ri(2, 9)
    g = gcd(a, b)
    profit = (a + b) // g * ri(100, 900)
    share = profit * a // (a + b)
    return Q(f"A invests ₹{a} and B invests ₹{b} in a business for the same time. The profit is ₹{profit}. Find A's share (₹).",
             f"একটি ব্যবসায় একই সময়ের জন্য A ₹{a} ও B ₹{b} মূলধন দিল। লাভ ₹{profit} হলে A কত টাকা পাবে?", share,
             [profit - share if profit - share != share else share + 100, profit // 2 if profit // 2 != share else share - 100, share + 100],
             f"Ratio = {a} : {b} = {a // g} : {b // g}. A's share = {a // g}/{(a + b) // g} × {profit} = ₹{share}",
             f"অনুপাত = {a} : {b} = {a // g} : {b // g}। A-র অংশ = {a // g}/{(a + b) // g} × {profit} = ₹{share}")


def s_variation():
    k = ri(2, 9)
    x1, x2 = ri(2, 10), ri(2, 15)
    if random.random() < .5:
        return Q(f"y varies directly as x. If y = {k * x1} when x = {x1}, find y when x = {x2}.",
                 f"y, x-এর সরলভেদে আছে। x = {x1} হলে y = {k * x1}; x = {x2} হলে y কত?", k * x2,
                 [k * x1 * x1 // x2 if k * x1 * x1 // x2 != k * x2 else k * x2 + 1, k * x2 + k, x2],
                 f"y = kx, k = {k * x1}/{x1} = {k}. So y = {k} × {x2} = {k * x2}", f"y = kx, k = {k * x1}/{x1} = {k}। তাই y = {k} × {x2} = {k * x2}")
    prod = k * x1 * x2
    return Q(f"y varies inversely as x. If y = {k * x2} when x = {x1}, find y when x = {k * x1}.",
             f"y, x-এর ব্যস্তভেদে আছে। x = {x1} হলে y = {k * x2}; x = {k * x1} হলে y কত?", x2,
             [k * k * x2, k * x2 + x1, prod], f"xy = constant = {x1} × {k * x2} = {prod}. y = {prod} ÷ {k * x1} = {x2}",
             f"xy = ধ্রুবক = {x1} × {k * x2} = {prod}। y = {prod} ÷ {k * x1} = {x2}")



# ---------------------------------------------------------------------------
# More skills, added so every chapter of every board has its own questions
# ---------------------------------------------------------------------------
def s_count20():
    n = ri(1, 19)
    return Q(f"Which number comes just after {n}?", f"{n}-এর ঠিক পরের সংখ্যা কোনটি?", n + 1, [n - 1 if n > 1 else n + 3, n + 2, n + 10],
             f"Just after means 1 more: {n} + 1 = {n + 1}", f"ঠিক পরের মানে 1 বেশি: {n} + 1 = {n + 1}")


def s_make10():
    a = ri(1, 9)
    return Q(f"{a} + ? = 10", f"{a} + ? = 10", 10 - a, [10 + a, a, 11 - a if 11 - a != 10 - a else 9 - a],
             f"Count on from {a} to 10: {10 - a} more.", f"{a} থেকে 10 পর্যন্ত গোনো: আরও {10 - a}।")


def s_mul_small():
    a, b = ri(2, 5), ri(1, 5)
    return Q(f"{a} groups of {b} make how many? ({a} × {b})", f"{b} করে {a}টি দল হলে মোট কত? ({a} × {b})", a * b,
             [a + b, a * b + 1, a * b - 1 if a * b > 1 else 3], f"Add {b} again and again, {a} times: {a * b}",
             f"{b}-কে {a} বার যোগ করো: {a * b}")


def s_money_small():
    a, b = ri(2, 20), ri(1, 15)
    return Q(f"A toy costs ₹{a} and a ball costs ₹{b}. How much do both cost (₹)?",
             f"একটি খেলনার দাম ₹{a} আর একটি বলের দাম ₹{b}। দুটোর দাম মোট কত টাকা?", a + b, [abs(a - b), a + b + 1, a + b - 2],
             f"Add the prices: ₹{a} + ₹{b} = ₹{a + b}", f"দাম যোগ করো: ₹{a} + ₹{b} = ₹{a + b}")


def s_pv7():
    return s_place_value(random.choice([7, 8]))


def s_pictograph():
    k = random.choice([2, 5, 10])
    n = ri(2, 9)
    return Q(f"In a picture graph, one 🍎 stands for {k} apples. How many apples do {n} 🍎 show?",
             f"একটি ছবি-লেখচিত্রে একটি 🍎 মানে {k}টি আপেল। {n}টি 🍎 মানে কতগুলো আপেল?", n * k, [n + k, n, n * k + k],
             f"{n} pictures × {k} = {n * k} apples", f"{n}টি ছবি × {k} = {n * k}টি আপেল")


SYM = [("square", "বর্গক্ষেত্রের", 4), ("rectangle", "আয়তক্ষেত্রের", 2), ("equilateral triangle", "সমবাহু ত্রিভুজের", 3),
       ("isosceles triangle", "সমদ্বিবাহু ত্রিভুজের", 1), ("regular hexagon", "সুষম ষড়ভুজের", 6),
       ("regular pentagon", "সুষম পঞ্চভুজের", 5), ("rhombus", "রম্বসের", 2), ("scalene triangle", "বিষমবাহু ত্রিভুজের", 0)]


def s_symmetry():
    e, b, n = random.choice(SYM)
    return Q(f"How many lines of symmetry does a {e} have?", f"একটি {b} কয়টি প্রতিসাম্য রেখা আছে?", n, [n + 1, n + 2, n * 2 if n else 3],
             f"A {e} has {n} line(s) of symmetry.", f"{b} প্রতিসাম্য রেখা {n}টি।")


SOLIDS = [("cube", "ঘনকের", 6, 12, 8), ("cuboid", "আয়তঘনের", 6, 12, 8), ("triangular prism", "ত্রিভুজাকার প্রিজমের", 5, 9, 6),
          ("square pyramid", "বর্গাকার পিরামিডের", 5, 8, 5), ("tetrahedron (triangular pyramid)", "চতুস্তলকের", 4, 6, 4)]


def s_solid_faces():
    e, b, f, ed, v = random.choice(SOLIDS)
    which = random.choice([("faces", "তল", f), ("edges", "ধার", ed), ("vertices (corners)", "শীর্ষবিন্দু", v)])
    we, wb, ans = which
    return Q(f"How many {we} does a {e} have?", f"একটি {b} কয়টি {wb}?", ans, [x for x in (f, ed, v, ans + 2) if x != ans],
             f"A {e} has {f} faces, {ed} edges and {v} vertices (F + V − E = 2).",
             f"{b} তল {f}টি, ধার {ed}টি, শীর্ষবিন্দু {v}টি (F + V − E = 2)।")


def s_turns():
    t = random.choice([("a quarter turn", "এক-চতুর্থাংশ পাক", 90), ("a half turn", "অর্ধেক পাক", 180),
                       ("three-quarter turn", "তিন-চতুর্থাংশ পাক", 270), ("a full turn", "একটি পূর্ণ পাক", 360)])
    e, b, d = t
    return Q(f"How many degrees is {e}?", f"{b} মানে কত ডিগ্রি?", d, [x for x in (90, 180, 270, 360, 45) if x != d],
             f"A full turn is 360°, so {e} = {d}°.", f"পূর্ণ পাক = 360°, তাই {b} = {d}°।")


def s_map_scale():
    k, d = random.choice([5, 10, 20, 25, 50]), ri(2, 12)
    return Q(f"On a map, 1 cm stands for {k} km. Two towns are {d} cm apart on the map. How far apart are they really (km)?",
             f"একটি মানচিত্রে 1 সেমি মানে {k} কিমি। মানচিত্রে দুটি শহরের দূরত্ব {d} সেমি। আসল দূরত্ব কত কিমি?", d * k,
             [d + k, d * k // 10 if d * k >= 10 else d * k + 5, d * k + k], f"{d} × {k} = {d * k} km", f"{d} × {k} = {d * k} কিমি")


def s_frac_mul():
    a, b, c, d = ri(1, 6), ri(2, 9), ri(1, 6), ri(2, 9)
    x, y = Fraction(a, b), Fraction(c, d)
    if random.random() < .5:
        ans = x * y
        return Q(f"{a}/{b} × {c}/{d} = ?", f"{a}/{b} × {c}/{d} = ?", frac_str(ans),
                 [f"{a + c}/{b + d}", frac_str(x / y), f"{a * c}/{b + d}", frac_str(ans * 2)],
                 f"Multiply tops and bottoms: {a * c}/{b * d} = {frac_str(ans)}", f"লবে লব, হরে হর গুণ: {a * c}/{b * d} = {frac_str(ans)}")
    ans = x / y
    return Q(f"{a}/{b} ÷ {c}/{d} = ?", f"{a}/{b} ÷ {c}/{d} = ?", frac_str(ans),
             [frac_str(x * y), frac_str(y / x), f"{a * c}/{b * d}", frac_str(ans * 2)],
             f"Flip the second fraction and multiply: {a}/{b} × {d}/{c} = {frac_str(ans)}",
             f"দ্বিতীয় ভগ্নাংশ উল্টে গুণ করো: {a}/{b} × {d}/{c} = {frac_str(ans)}")


def s_dec_mul():
    a, b = ri(11, 99) / 10, ri(2, 9)
    ans = round(a * b, 1)
    if random.random() < .5:
        return Q(f"{a} × {b} = ?", f"{a} × {b} = ?", f"{ans:g}", [f"{ans * 10:g}", f"{ans / 10:g}", f"{round(ans + b / 10, 1):g}"],
                 f"Multiply {int(a * 10)} × {b} = {int(round(a * 10)) * b}, then put back 1 decimal place: {ans:g}",
                 f"{int(round(a * 10))} × {b} = {int(round(a * 10)) * b}, তারপর 1 ঘর দশমিক বসাও: {ans:g}")
    return Q(f"{ans:g} ÷ {b} = ?", f"{ans:g} ÷ {b} = ?", f"{a:g}", [f"{a * 10:g}", f"{a / 10:g}", f"{round(a + .1, 1):g}"],
             f"{ans:g} ÷ {b} = {a:g}", f"{ans:g} ÷ {b} = {a:g}")


def s_recurring():
    if random.random() < .5:
        d = ri(1, 8)
        ans = frac_str(Fraction(d, 9))
        return Q(f"Write 0.{d}{d}{d}... (0.{d} recurring) as a fraction.", f"0.{d}{d}{d}... (আবৃত্ত দশমিক)-কে ভগ্নাংশে প্রকাশ করো।", ans,
                 [f"{d}/10", f"{d}/99", f"{d}/100"], f"0.{d} recurring = {d}/9 = {ans}", f"আবৃত্ত 0.{d} = {d}/9 = {ans}")
    ab = ri(10, 98)
    ans = frac_str(Fraction(ab, 99))
    return Q(f"Write 0.{ab}{ab}... (0.{ab} recurring) as a fraction.", f"0.{ab}{ab}... (আবৃত্ত দশমিক)-কে ভগ্নাংশে প্রকাশ করো।", ans,
             [f"{ab}/100", f"{ab}/90", f"{ab}/999"], f"Two repeating digits → over 99: {ab}/99 = {ans}",
             f"দুটি অঙ্ক পুনরাবৃত্ত → হর 99: {ab}/99 = {ans}")


def s_hcf3():
    g = ri(2, 12)
    a, b, c = random.sample(range(2, 12), 3)
    while gcd(gcd(a, b), c) != 1:
        a, b, c = random.sample(range(2, 12), 3)
    x, y, z = g * a, g * b, g * c
    if random.random() < .5:
        return Q(f"Find the HCF of {x}, {y} and {z}.", f"{x}, {y} ও {z}-এর গ.সা.গু. নির্ণয় করো।", g, [g * 2, 1 if g != 1 else 3, gcd(x, y) if gcd(x, y) != g else g + 1],
                 f"The biggest number dividing all three is {g}.", f"তিনটি সংখ্যাকেই ভাগ করে এমন সবচেয়ে বড় সংখ্যা {g}।")
    a, b, c = random.sample(range(2, 13), 3)
    ans = lcm(lcm(a, b), c)
    return Q(f"Find the LCM of {a}, {b} and {c}.", f"{a}, {b} ও {c}-এর ল.সা.গু. নির্ণয় করো।", ans, [a * b * c if a * b * c != ans else ans * 2, lcm(a, b), ans + c],
             f"The smallest number that all three divide is {ans}.", f"তিনটি সংখ্যাই ভাগ করে এমন সবচেয়ে ছোট সংখ্যা {ans}।")


def s_alg_lin():
    a, b, x = ri(2, 9), ri(1, 15), ri(1, 10)
    return Q(f"If x = {x}, what is {a}x + {b}?", f"x = {x} হলে {a}x + {b}-এর মান কত?", a * x + b, [a + x + b, a * (x + b), a * x - b],
             f"{a} × {x} + {b} = {a * x + b}", f"{a} × {x} + {b} = {a * x + b}")


def s_circle_basic():
    r = ri(2, 25)
    if random.random() < .5:
        return Q(f"The radius of a circle is {r} cm. What is its diameter (cm)?", f"একটি বৃত্তের ব্যাসার্ধ {r} সেমি। ব্যাস কত সেমি?", 2 * r,
                 [r, r * r, 4 * r], f"Diameter = 2 × radius = {2 * r} cm", f"ব্যাস = 2 × ব্যাসার্ধ = {2 * r} সেমি")
    return Q(f"The diameter of a circle is {2 * r} cm. What is its radius (cm)?", f"একটি বৃত্তের ব্যাস {2 * r} সেমি। ব্যাসার্ধ কত সেমি?", r,
             [2 * r, 4 * r, r + 2], f"Radius = diameter ÷ 2 = {r} cm", f"ব্যাসার্ধ = ব্যাস ÷ 2 = {r} সেমি")


def s_frac_to_percent():
    f = random.choice([Fraction(1, 2), Fraction(1, 4), Fraction(3, 4), Fraction(1, 5), Fraction(2, 5), Fraction(3, 5),
                       Fraction(1, 10), Fraction(7, 10), Fraction(1, 20), Fraction(3, 20), Fraction(9, 25), Fraction(1, 25)])
    p = int(f * 100)
    if random.random() < .5:
        return Q(f"Write {frac_str(f)} as a percentage (%).", f"{frac_str(f)}-কে শতকরায় প্রকাশ করো (%)।", p, [p // 10 if p >= 10 else p + 10, p * 2, 100 - p],
                 f"{frac_str(f)} × 100 = {p}%", f"{frac_str(f)} × 100 = {p}%")
    return Q(f"Write {f.numerator / f.denominator:g} as a percentage (%).", f"{f.numerator / f.denominator:g}-কে শতকরায় প্রকাশ করো (%)।", p,
             [p // 10 if p >= 10 else p + 10, p * 10, 100 - p], f"{f.numerator / f.denominator:g} × 100 = {p}%",
             f"{f.numerator / f.denominator:g} × 100 = {p}%")


def s_proportion4():
    a, b, k = ri(2, 9), ri(2, 9), ri(2, 6)
    c = a * k
    return Q(f"Find x if {a} : {b} = {c} : x.", f"{a} : {b} = {c} : x হলে x-এর মান কত?", b * k, [b + k, c * b, a * b],
             f"x = {b} × {c} ÷ {a} = {b * k} (product of extremes = product of means)",
             f"x = {b} × {c} ÷ {a} = {b * k} (প্রান্তীয় পদের গুণফল = মধ্যপদের গুণফল)")


CONG = [("all three sides of one triangle are equal to the three sides of the other", "একটি ত্রিভুজের তিনটি বাহু অপরটির তিনটি বাহুর সমান", "SSS"),
        ("two sides and the angle between them are equal", "দুটি বাহু ও তাদের অন্তর্ভুক্ত কোণ সমান", "SAS"),
        ("two angles and the side between them are equal", "দুটি কোণ ও তাদের সংলগ্ন বাহু সমান", "ASA"),
        ("both are right-angled with equal hypotenuse and one equal side", "দুটিই সমকোণী, অতিভুজ ও একটি বাহু সমান", "RHS")]


def s_congruence():
    e, b, ans = random.choice(CONG)
    return Q(f"Two triangles are congruent because {e}. Which condition is this?", f"দুটি ত্রিভুজ সর্বসম কারণ {b}। এটি কোন শর্ত?", ans,
             [x for x in ("SSS", "SAS", "ASA", "RHS", "AAA") if x != ans and x != "AAA"][:3],
             f"This is the {ans} condition of congruence.", f"এটি সর্বসমতার {ans} শর্ত।")


def s_sqrt_frac():
    a, b = ri(1, 12), ri(2, 15)
    while gcd(a, b) != 1 or a == b:
        a, b = ri(1, 12), ri(2, 15)
    return Q(f"Find √({a * a}/{b * b}).", f"√({a * a}/{b * b})-এর মান নির্ণয় করো।", f"{a}/{b}",
             [f"{b}/{a}", f"{a * a}/{b}", f"{a}/{b * b}", f"{a * 2}/{b}"], f"√{a * a} = {a}, √{b * b} = {b} → {a}/{b}",
             f"√{a * a} = {a}, √{b * b} = {b} → {a}/{b}")


def s_transversal():
    x = ri(35, 145)
    kind = random.choice([("corresponding", "অনুরূপ", x), ("alternate", "একান্তর", x), ("co-interior (same side interior)", "একই পার্শ্বের অন্তঃস্থ", 180 - x)])
    e, b, ans = kind
    return Q(f"Two parallel lines are cut by a transversal. One angle is {x}°. What is its {e} angle (degrees)?",
             f"দুটি সমান্তরাল সরলরেখাকে একটি ছেদক ছেদ করেছে। একটি কোণ {x}°। তার {b} কোণটি কত ডিগ্রি?", ans,
             [180 - ans if 180 - ans != ans else ans + 10, 90 - x if x < 90 else x - 90, 360 - ans],
             f"{e.title()} angles are {'equal' if ans == x else 'supplementary (add to 180°)'}: {ans}°",
             f"{b} কোণ {'সমান' if ans == x else 'পরস্পর সম্পূরক (যোগফল 180°)'}: {ans}°")


def s_quad_angle():
    a, b, c = ri(60, 120), ri(60, 120), ri(50, 110)
    d = 360 - a - b - c
    if not 20 < d < 170:
        a, b, c, d = 80, 95, 100, 85
    return Q(f"Three angles of a quadrilateral are {a}°, {b}° and {c}°. Find the fourth angle (degrees).",
             f"একটি চতুর্ভুজের তিনটি কোণ {a}°, {b}° ও {c}°। চতুর্থ কোণটি কত ডিগ্রি?", d, [180 - a - b + c if 0 < 180 - a - b + c != d else d + 10, d + 20, 360 - a - b],
             f"Angles of a quadrilateral add to 360°: 360 − {a} − {b} − {c} = {d}°",
             f"চতুর্ভুজের চার কোণের যোগফল 360°: 360 − {a} − {b} − {c} = {d}°")


def s_polygon_angle():
    n = random.choice([5, 6, 8, 9, 10, 12])
    if random.random() < .5:
        return Q(f"Find the sum of the interior angles of a polygon with {n} sides (degrees).",
                 f"{n}টি বাহুবিশিষ্ট বহুভুজের অন্তঃকোণগুলোর যোগফল কত ডিগ্রি?", (n - 2) * 180, [n * 180, (n - 1) * 180, 360],
                 f"(n − 2) × 180° = {n - 2} × 180 = {(n - 2) * 180}°", f"(n − 2) × 180° = {n - 2} × 180 = {(n - 2) * 180}°")
    return Q(f"Find each exterior angle of a regular polygon with {n} sides (degrees).",
             f"{n}টি বাহুবিশিষ্ট সুষম বহুভুজের প্রতিটি বহিঃকোণ কত ডিগ্রি?", 360 // n if 360 % n == 0 else 40,
             [180 - 360 // n, 180 // n * 2 + 1, 360 // n + 10], f"Exterior angles add to 360°: 360 ÷ {n} = {360 // n}°",
             f"বহিঃকোণগুলোর যোগফল 360°: 360 ÷ {n} = {360 // n}°")


def s_pie_chart():
    total = random.choice([60, 90, 120, 180, 360, 720])
    part = total * random.choice([1, 2, 3, 4, 5]) // random.choice([6, 12])
    while part <= 0 or part >= total or 360 * part % total:
        part = total // random.choice([2, 3, 4, 6, 12])
    ang = 360 * part // total
    return Q(f"In a pie chart of {total} students, {part} like football. What is the angle of that sector (degrees)?",
             f"{total} জন ছাত্রছাত্রীর পাই-চিত্রে {part} জন ফুটবল ভালোবাসে। ওই অংশের কোণ কত ডিগ্রি?", ang,
             [part, 180 * part // total if 180 * part // total != ang else ang + 10, 360 - ang],
             f"Angle = {part}/{total} × 360° = {ang}°", f"কোণ = {part}/{total} × 360° = {ang}°")


def s_time_work():
    a, b = random.choice([(3, 6), (4, 12), (6, 12), (10, 15), (12, 24), (20, 30), (6, 3), (12, 4), (15, 10), (20, 5)])
    t = a * b // (a + b)
    return Q(f"A can finish a job in {a} days and B in {b} days. Working together, in how many days will they finish it?",
             f"A একটি কাজ {a} দিনে এবং B {b} দিনে শেষ করে। দুজনে একসাথে কাজ করলে কত দিনে শেষ হবে?", t,
             [a + b, (a + b) // 2, abs(a - b) if abs(a - b) != t else t + 2],
             f"In 1 day: 1/{a} + 1/{b} = {a + b}/{a * b}. Days = {a * b}/{a + b} = {t}",
             f"1 দিনে: 1/{a} + 1/{b} = {a + b}/{a * b}। দিন = {a * b}/{a + b} = {t}")


def s_mixture():
    m, w = random.choice([(3, 1), (4, 1), (1, 1), (3, 2), (7, 3), (9, 1), (4, 6)])
    k = ri(1, 5)
    p = 100 * m // (m + w)
    return Q(f"{m * k} litres of milk is mixed with {w * k} litres of water. What percent of the mixture is milk?",
             f"{m * k} লিটার দুধের সঙ্গে {w * k} লিটার জল মেশানো হল। মিশ্রণের শতকরা কত ভাগ দুধ?", p,
             [100 - p if 100 - p != p else p + 10, 100 * m // w if w and 100 * m // w != p else p + 5, p + 10],
             f"Milk ÷ total = {m * k}/{(m + w) * k} = {p}%", f"দুধ ÷ মোট = {m * k}/{(m + w) * k} = {p}%")


def s_poly_mul():
    a, b, c, d = ri(1, 5), ri(-7, 7) or 2, ri(1, 5), ri(-7, 7) or 3
    coef = a * d + b * c
    return Q(f"In ({poly_str([a, b])})({poly_str([c, d])}), what is the coefficient of x?",
             f"({poly_str([a, b])})({poly_str([c, d])}) গুণফলে x-এর সহগ কত?", coef, [a * c, b * d, a * c + b * d if a * c + b * d != coef else coef + 1],
             f"x-terms: {a}x × {d} + {b} × {c}x = {coef}x", f"x-এর পদ: {a}x × {d} + {b} × {c}x = {coef}x")


def s_alg_hcf():
    g = ri(2, 6)
    p, q = random.sample([2, 3, 5, 7], 2)
    m1, m2 = ri(1, 3), ri(1, 3)
    n1, n2 = ri(1, 3), ri(1, 3)
    term = lambda c, i, j: f"{c}x{'²' if i == 2 else '³' if i == 3 else ''}y{'²' if j == 2 else '³' if j == 3 else ''}"
    mm, nn = min(m1, m2), min(n1, n2)
    ans = term(g, mm, nn)
    return Q(f"Find the HCF of {term(g * p, m1, n1)} and {term(g * q, m2, n2)}.",
             f"{term(g * p, m1, n1)} ও {term(g * q, m2, n2)}-এর গ.সা.গু. নির্ণয় করো।", ans,
             [term(g * p * q, max(m1, m2), max(n1, n2)), term(g, max(m1, m2), max(n1, n2)), term(g * p, mm, nn), term(1, mm, nn)],
             f"HCF of numbers = {g}; take the smallest power of each letter → {ans}",
             f"সংখ্যার গ.সা.গু. = {g}; প্রতিটি অক্ষরের ছোট ঘাত নাও → {ans}")


def s_quadrant():
    x, y = random.choice([1, -1]) * ri(1, 9), random.choice([1, -1]) * ri(1, 9)
    q = "I" if x > 0 and y > 0 else "II" if x < 0 < y else "III" if x < 0 and y < 0 else "IV"
    return Q(f"In which quadrant does the point ({x}, {y}) lie?", f"({x}, {y}) বিন্দুটি কোন পাদে অবস্থিত?", q,
             [z for z in ("I", "II", "III", "IV") if z != q], f"x is {'+' if x > 0 else '−'} and y is {'+' if y > 0 else '−'} → quadrant {q}",
             f"x {'ধনাত্মক' if x > 0 else 'ঋণাত্মক'}, y {'ধনাত্মক' if y > 0 else 'ঋণাত্মক'} → {q} পাদ")


def s_midpoint_thm():
    s = 2 * ri(3, 20)
    if random.random() < .5:
        return Q(f"In a triangle, the third side is {s} cm. Find the length of the segment joining the midpoints of the other two sides (cm).",
                 f"একটি ত্রিভুজের তৃতীয় বাহু {s} সেমি। অপর দুই বাহুর মধ্যবিন্দু যোগকারী রেখাংশের দৈর্ঘ্য কত সেমি?", s // 2,
                 [s, s * 2, s // 2 + 1], f"Midpoint theorem: it is half the third side = {s // 2} cm",
                 f"মধ্যবিন্দু উপপাদ্য: এটি তৃতীয় বাহুর অর্ধেক = {s // 2} সেমি")
    return Q(f"The segment joining the midpoints of two sides of a triangle is {s // 2} cm. How long is the third side (cm)?",
             f"ত্রিভুজের দুই বাহুর মধ্যবিন্দু যোগকারী রেখাংশ {s // 2} সেমি। তৃতীয় বাহু কত সেমি?", s, [s // 2, s + 2, s * 2],
             f"The third side is twice as long: {s} cm", f"তৃতীয় বাহু তার দ্বিগুণ: {s} সেমি")


def s_parallelogram():
    x = ri(40, 140)
    if random.random() < .5:
        return Q(f"One angle of a parallelogram is {x}°. Find the angle next to it (degrees).",
                 f"একটি সামান্তরিকের একটি কোণ {x}°। তার সন্নিহিত কোণটি কত ডিগ্রি?", 180 - x, [x, 360 - x, 90 + x // 2],
                 f"Adjacent angles add to 180°: 180 − {x} = {180 - x}°", f"সন্নিহিত কোণের যোগফল 180°: 180 − {x} = {180 - x}°")
    return Q(f"One angle of a parallelogram is {x}°. Find the opposite angle (degrees).",
             f"একটি সামান্তরিকের একটি কোণ {x}°। তার বিপরীত কোণটি কত ডিগ্রি?", x, [180 - x if 180 - x != x else x + 10, 360 - x, x // 2],
             f"Opposite angles of a parallelogram are equal: {x}°", f"সামান্তরিকের বিপরীত কোণ সমান: {x}°")


def s_circle_angle():
    x = 2 * ri(20, 85)
    if random.random() < .5:
        return Q(f"An arc subtends {x}° at the centre of a circle. What angle does it subtend at a point on the remaining circle (degrees)?",
                 f"একটি বৃত্তচাপ কেন্দ্রে {x}° কোণ উৎপন্ন করে। বৃত্তের অবশিষ্ট অংশের কোনো বিন্দুতে কত ডিগ্রি কোণ উৎপন্ন করবে?", x // 2,
                 [x, 2 * x, 180 - x // 2], f"Angle at centre = 2 × angle at circumference → {x} ÷ 2 = {x // 2}°",
                 f"কেন্দ্রস্থ কোণ = 2 × বৃত্তস্থ কোণ → {x} ÷ 2 = {x // 2}°")
    y = ri(40, 140)
    return Q(f"ABCD is a cyclic quadrilateral and ∠A = {y}°. Find ∠C (degrees).",
             f"ABCD একটি বৃত্তস্থ চতুর্ভুজ এবং ∠A = {y}°। ∠C কত ডিগ্রি?", 180 - y, [y, 360 - y, 90 + y // 2 if 90 + y // 2 != 180 - y else y + 5],
             f"Opposite angles of a cyclic quadrilateral add to 180°: 180 − {y} = {180 - y}°",
             f"বৃত্তস্থ চতুর্ভুজের বিপরীত কোণের যোগফল 180°: 180 − {y} = {180 - y}°")


def s_tangent():
    a, b, c = random.choice(TRIPLES[:6])
    return Q(f"The radius of a circle is {a} cm and a point is {c} cm from the centre. Find the length of the tangent from that point (cm).",
             f"একটি বৃত্তের ব্যাসার্ধ {a} সেমি এবং একটি বিন্দু কেন্দ্র থেকে {c} সেমি দূরে। ওই বিন্দু থেকে অঙ্কিত স্পর্শকের দৈর্ঘ্য কত সেমি?", b,
             [c - a, a + c, b + 1], f"Radius ⟂ tangent, so tangent² = {c}² − {a}² = {b * b} → {b} cm",
             f"ব্যাসার্ধ স্পর্শকের উপর লম্ব, তাই স্পর্শক² = {c}² − {a}² = {b * b} → {b} সেমি")


def s_similarity():
    a, b = ri(2, 9), ri(2, 9)
    k = ri(2, 4)
    return Q(f"△ABC ~ △PQR. AB = {a} cm, BC = {b} cm and PQ = {a * k} cm. Find QR (cm).",
             f"△ABC ~ △PQR। AB = {a} সেমি, BC = {b} সেমি এবং PQ = {a * k} সেমি। QR কত সেমি?", b * k,
             [b + a * k - a, b * a, b * k + k], f"Sides are in the same ratio: k = {a * k}/{a} = {k}, QR = {b} × {k} = {b * k} cm",
             f"বাহুগুলো একই অনুপাতে: k = {a * k}/{a} = {k}, QR = {b} × {k} = {b * k} সেমি")


def s_height_distance():
    d = ri(5, 60)
    if random.random() < .5:
        return Q(f"From a point {d} m away from the foot of a tower, the angle of elevation of its top is 45°. Find the height of the tower (m).",
                 f"একটি মিনারের পাদদেশ থেকে {d} মিটার দূরের একটি বিন্দু থেকে মিনারের চূড়ার উন্নতি কোণ 45°। মিনারের উচ্চতা কত মিটার?", d,
                 [2 * d, d // 2 if d > 1 else 3, d + 10], f"tan 45° = 1 = height/{d} → height = {d} m", f"tan 45° = 1 = উচ্চতা/{d} → উচ্চতা = {d} মিটার")
    return Q(f"From a point {d} m from the foot of a tower, the angle of elevation of the top is 60°. Find the height (m).",
             f"মিনারের পাদদেশ থেকে {d} মিটার দূর থেকে চূড়ার উন্নতি কোণ 60°। উচ্চতা কত মিটার?", f"{d}√3",
             [f"{d}/√3", f"{2 * d}", f"{d}√2"], f"tan 60° = √3 = height/{d} → height = {d}√3 m",
             f"tan 60° = √3 = উচ্চতা/{d} → উচ্চতা = {d}√3 মিটার")


def s_trig_comp():
    a = ri(10, 80)
    kind = random.choice(["ratio", "find"])
    if kind == "ratio":
        f, g = random.choice([("sin", "cos"), ("cos", "sin"), ("tan", "cot"), ("sec", "cosec")])
        return Q(f"Find the value of {f} {a}° ÷ {g} {90 - a}°.", f"{f} {a}° ÷ {g} {90 - a}°-এর মান কত?", 1, [0, 2, -1],
                 f"{f} {a}° = {g}(90° − {a}°) = {g} {90 - a}°, so the ratio is 1.", f"{f} {a}° = {g} {90 - a}°, তাই অনুপাত 1।")
    return Q(f"If sin A = cos {a}°, and A is acute, find A (degrees).", f"sin A = cos {a}° এবং A সূক্ষ্মকোণ হলে A কত ডিগ্রি?", 90 - a,
             [a, 180 - a, 90 + a], f"sin A = cos(90° − A) → 90 − A = {a} → A = {90 - a}°", f"sin A = cos(90° − A) → A = {90 - a}°")


TRIG_ID = [("sin²θ + cos²θ", "1"), ("sec²θ − tan²θ", "1"), ("cosec²θ − cot²θ", "1"), ("(1 − sin²θ) sec²θ", "1"),
           ("tan θ × cot θ", "1"), ("1 + tan²θ", "sec²θ"), ("1 − cos²θ", "sin²θ"), ("1 + cot²θ", "cosec²θ"), ("sin θ / cos θ", "tan θ")]


def s_trig_identity():
    e, ans = random.choice(TRIG_ID)
    return Q(f"Simplify: {e}", f"সরল করো: {e}", ans, [x for x in ("0", "1", "2", "sec²θ", "sin²θ", "tan θ", "cos²θ") if x != ans][:4],
             f"Use the identities sin²θ + cos²θ = 1, 1 + tan²θ = sec²θ, 1 + cot²θ = cosec²θ → {ans}",
             f"অভেদ sin²θ + cos²θ = 1, 1 + tan²θ = sec²θ, 1 + cot²θ = cosec²θ ব্যবহার করো → {ans}")


def s_area_coord():
    while True:
        pts = [(ri(-6, 6), ri(-6, 6)) for _ in range(3)]
        (x1, y1), (x2, y2), (x3, y3) = pts
        d = abs(x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
        if d and d % 2 == 0:
            break
    return Q(f"Find the area of the triangle with vertices ({x1}, {y1}), ({x2}, {y2}) and ({x3}, {y3}) (sq units).",
             f"({x1}, {y1}), ({x2}, {y2}) ও ({x3}, {y3}) শীর্ষবিন্দুবিশিষ্ট ত্রিভুজের ক্ষেত্রফল কত বর্গ একক?", d // 2,
             [d, d // 2 + 1, d // 4 if d // 4 and d // 4 != d // 2 else d + 2],
             f"Area = ½|x₁(y₂−y₃) + x₂(y₃−y₁) + x₃(y₁−y₂)| = ½ × {d} = {d // 2}",
             f"ক্ষেত্রফল = ½|x₁(y₂−y₃) + x₂(y₃−y₁) + x₃(y₁−y₂)| = ½ × {d} = {d // 2}")


def s_section():
    m, n = random.choice([(1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2)])
    x1, y1 = ri(-6, 6), ri(-6, 6)
    x2, y2 = x1 + (m + n) * ri(-2, 2), y1 + (m + n) * ri(-2, 2)
    if (x1, y1) == (x2, y2):
        x2 += m + n
    px, py = (m * x2 + n * x1) // (m + n), (m * y2 + n * y1) // (m + n)
    p = lambda a, b: f"({a}, {b})"
    qx, qy = (n * x2 + m * x1) // (m + n), (n * y2 + m * y1) // (m + n)
    return Q(f"Find the point dividing the join of ({x1}, {y1}) and ({x2}, {y2}) internally in the ratio {m} : {n}.",
             f"({x1}, {y1}) ও ({x2}, {y2}) বিন্দুর সংযোজক রেখাংশকে {m} : {n} অনুপাতে অন্তর্বিভক্ত করে এমন বিন্দুটি নির্ণয় করো।", p(px, py),
             [p(qx, qy), p(x1 + x2, y1 + y2), p(px + 1, py - 1), p(py, px)],
             f"((m x₂ + n x₁)/(m + n), (m y₂ + n y₁)/(m + n)) = {p(px, py)}", f"((m x₂ + n x₁)/(m + n), (m y₂ + n y₁)/(m + n)) = {p(px, py)}")


HERON = [(13, 14, 15, 84), (5, 12, 13, 30), (3, 4, 5, 6), (6, 8, 10, 24), (7, 24, 25, 84), (9, 10, 17, 36), (10, 13, 13, 60), (5, 5, 6, 12), (5, 5, 8, 12)]


def s_heron():
    a, b, c, ar = random.choice(HERON)
    s = (a + b + c) // 2
    return Q(f"Find the area of a triangle with sides {a} cm, {b} cm and {c} cm (sq cm).",
             f"{a} সেমি, {b} সেমি ও {c} সেমি বাহুবিশিষ্ট ত্রিভুজের ক্ষেত্রফল কত বর্গ সেমি?", ar, [a * b // 2 if a * b // 2 != ar else ar + 6, a + b + c, s * 2 + ar],
             f"s = {s}. Area = √[s(s−a)(s−b)(s−c)] = √({s}×{s - a}×{s - b}×{s - c}) = {ar} sq cm",
             f"s = {s}। ক্ষেত্রফল = √[s(s−a)(s−b)(s−c)] = √({s}×{s - a}×{s - b}×{s - c}) = {ar} বর্গ সেমি")


def s_inequation():
    a, x = ri(2, 7), ri(2, 12)
    b = ri(1, 15)
    c = a * x + b + ri(1, a - 1) if a > 1 else a * x + b + 1
    return Q(f"x is a natural number and {a}x + {b} < {c}. What is the greatest value of x?",
             f"x একটি স্বাভাবিক সংখ্যা এবং {a}x + {b} < {c}। x-এর সবচেয়ে বড় মান কত?", x, [x + 1, x - 1, (c - b) // a + 1],
             f"{a}x < {c - b} → x < {(c - b) / a:.2f} → greatest natural x = {x}", f"{a}x < {c - b} → x < {(c - b) / a:.2f} → সবচেয়ে বড় x = {x}")


def s_gp():
    a, r, n = ri(1, 5), random.choice([2, 3, -2]), ri(4, 7)
    seq = ", ".join(str(a * r ** k) for k in range(3))
    t = a * r ** (n - 1)
    return Q(f"Find the {n}th term of the GP: {seq}, ...", f"গুণোত্তর প্রগতি {seq}, ...-এর {n}-তম পদ নির্ণয় করো।", t,
             [a * r ** n, a * r * (n - 1), t + r], f"aₙ = a·rⁿ⁻¹ = {a} × ({r})^{n - 1} = {t}", f"aₙ = a·rⁿ⁻¹ = {a} × ({r})^{n - 1} = {t}")


def s_linear_zero():
    a, z = ri(2, 9), ri(-9, 9)
    b = -a * z
    return Q(f"Find the zero of the polynomial {poly_str([a, b])}.", f"{poly_str([a, b])} বহুপদীর শূন্য নির্ণয় করো।", z,
             [-z if z else 1, b, a], f"{poly_str([a, b])} = 0 → x = {-b}/{a} = {z}", f"{poly_str([a, b])} = 0 → x = {-b}/{a} = {z}")


def s_mean_prop():
    k, s, t = ri(1, 3), ri(1, 5), ri(2, 6)
    a, b = k * s * s, k * t * t
    if a == b:
        b = k * (t + 1) ** 2
        t += 1
    ans = k * s * t
    return Q(f"Find the mean proportional between {a} and {b}.", f"{a} ও {b}-এর মধ্যসমানুপাতী নির্ণয় করো।", ans,
             [(a + b) // 2 if (a + b) // 2 != ans else ans + 1, a * b, ans * 2], f"Mean proportional = √({a} × {b}) = √{a * b} = {ans}",
             f"মধ্যসমানুপাতী = √({a} × {b}) = √{a * b} = {ans}")


PROPS = [("If a number is divisible by 4, then it is even.", "যদি একটি সংখ্যা 4 দিয়ে বিভাজ্য হয়, তবে সেটি জোড়।",
          "If a number is even, then it is divisible by 4.", "If a number is not even, then it is not divisible by 4.",
          "If a number is not divisible by 4, then it is not even."),
         ("If a triangle is equilateral, then it is isosceles.", "যদি একটি ত্রিভুজ সমবাহু হয়, তবে সেটি সমদ্বিবাহু।",
          "If a triangle is isosceles, then it is equilateral.", "If a triangle is not isosceles, then it is not equilateral.",
          "If a triangle is not equilateral, then it is not isosceles."),
         ("If x = 3, then x² = 9.", "যদি x = 3 হয়, তবে x² = 9।", "If x² = 9, then x = 3.", "If x² ≠ 9, then x ≠ 3.", "If x ≠ 3, then x² ≠ 9.")]


def s_converse():
    st, sb, conv, contra, inv = random.choice(PROPS)
    return Q(f"Which is the CONVERSE of: “{st}”", f"নিচের বাক্যের বিপরীত (converse) কোনটি: “{sb}”", conv, [contra, inv, st],
             "The converse swaps the 'if' part and the 'then' part.", "Converse-এ 'যদি' অংশ আর 'তবে' অংশ জায়গা বদলায়।")


def s_algorithm():
    if random.random() < .5:
        n = ri(5, 60)
        return Q(f"Linear search looks at items one by one. In the worst case, how many items does it check in a list of {n}?",
                 f"রৈখিক অনুসন্ধানে একে একে প্রতিটি পদ দেখা হয়। {n}টি পদের তালিকায় সবচেয়ে খারাপ ক্ষেত্রে কতগুলো পদ দেখতে হবে?", n,
                 [n // 2, n - 1, n + 1], f"Worst case: the item is last (or missing), so all {n} are checked.",
                 f"সবচেয়ে খারাপ ক্ষেত্রে পদটি শেষে থাকে, তাই {n}টিই দেখতে হয়।")
    k = ri(3, 10)
    return Q(f"Binary search halves a sorted list each step. At most how many checks are needed for a list of {2 ** k} items?",
             f"বাইনারি অনুসন্ধানে প্রতি ধাপে সাজানো তালিকা অর্ধেক হয়। {2 ** k}টি পদের তালিকায় সর্বাধিক কতবার দেখতে হবে?", k + 1,
             [k, 2 ** k // 2, k + 2], f"{2 ** k} → 1 takes {k} halvings, plus the last check = {k + 1}",
             f"{2 ** k} থেকে 1-এ পৌঁছতে {k} বার অর্ধেক, শেষ পরীক্ষা মিলিয়ে = {k + 1}")


def s_centroid():
    m = 3 * ri(2, 12)
    return Q(f"A median of a triangle is {m} cm long. How far is the centroid from the vertex on that median (cm)?",
             f"একটি ত্রিভুজের একটি মধ্যমার দৈর্ঘ্য {m} সেমি। ভরকেন্দ্র ওই শীর্ষবিন্দু থেকে কত সেমি দূরে?", 2 * m // 3,
             [m // 3, m // 2 if m // 2 != 2 * m // 3 else m - 1, m], f"The centroid divides a median 2 : 1 from the vertex: ⅔ × {m} = {2 * m // 3} cm",
             f"ভরকেন্দ্র মধ্যমাকে শীর্ষ থেকে 2 : 1 অনুপাতে ভাগ করে: ⅔ × {m} = {2 * m // 3} সেমি")


def s_cuboid_more():
    if random.random() < .5:
        l, b, h, d = random.choice([(2, 3, 6, 7), (1, 4, 8, 9), (2, 6, 9, 11), (4, 4, 7, 9), (3, 4, 12, 13), (2, 10, 11, 15)])
        return Q(f"Find the length of the diagonal of a cuboid {l} cm × {b} cm × {h} cm (cm).",
                 f"{l} সেমি × {b} সেমি × {h} সেমি আয়তঘনের কর্ণের দৈর্ঘ্য কত সেমি?", d, [l + b + h, d + 1, d * d],
                 f"Diagonal = √(l² + b² + h²) = √{l * l + b * b + h * h} = {d} cm", f"কর্ণ = √(l² + b² + h²) = √{l * l + b * b + h * h} = {d} সেমি")
    l, b, h = ri(2, 12), ri(2, 10), ri(2, 10)
    s = 2 * (l * b + b * h + h * l)
    return Q(f"Find the total surface area of a cuboid {l} cm × {b} cm × {h} cm (sq cm).",
             f"{l} সেমি × {b} সেমি × {h} সেমি আয়তঘনের সমগ্রতলের ক্ষেত্রফল কত বর্গ সেমি?", s, [l * b * h, s // 2, s + 2 * l * b],
             f"TSA = 2(lb + bh + hl) = 2({l * b} + {b * h} + {h * l}) = {s} sq cm", f"সমগ্রতল = 2(lb + bh + hl) = 2({l * b} + {b * h} + {h * l}) = {s} বর্গ সেমি")


def s_reflection():
    x, y = ri(-9, 9) or 2, ri(-9, 9) or 3
    p = lambda a, b: f"({a}, {b})"
    axis = random.choice([("the x-axis", "x-অক্ষে", p(x, -y)), ("the y-axis", "y-অক্ষে", p(-x, y)), ("the origin", "মূলবিন্দুতে", p(-x, -y))])
    e, b, ans = axis
    return Q(f"Find the image of the point ({x}, {y}) when reflected in {e}.", f"({x}, {y}) বিন্দুর {b} প্রতিফলন নির্ণয় করো।", ans,
             [z for z in (p(x, -y), p(-x, y), p(-x, -y), p(y, x)) if z != ans],
             "x-axis: change the sign of y; y-axis: change the sign of x; origin: change both.",
             "x-অক্ষ: y-এর চিহ্ন বদলাও; y-অক্ষ: x-এর চিহ্ন বদলাও; মূলবিন্দু: দুটোরই।")


def s_slope():
    x1, y1 = ri(-6, 6), ri(-6, 6)
    dx = random.choice([1, 2, 3, -1, -2])
    m = ri(-4, 5)
    x2, y2 = x1 + dx, y1 + m * dx
    return Q(f"Find the slope of the line through ({x1}, {y1}) and ({x2}, {y2}).", f"({x1}, {y1}) ও ({x2}, {y2}) বিন্দুগামী সরলরেখার নতি নির্ণয় করো।", m,
             [-m if m else 1, dx, m * dx if m * dx != m else m + 1], f"m = (y₂ − y₁)/(x₂ − x₁) = {y2 - y1}/{x2 - x1} = {m}",
             f"নতি = (y₂ − y₁)/(x₂ − x₁) = {y2 - y1}/{x2 - x1} = {m}")


def s_trapezium():
    a, b, h = ri(3, 20), ri(3, 20), 2 * ri(1, 8)
    ar = (a + b) * h // 2
    return Q(f"The parallel sides of a trapezium are {a} cm and {b} cm, and the distance between them is {h} cm. Find its area (sq cm).",
             f"একটি ট্রাপিজিয়ামের সমান্তরাল বাহু {a} সেমি ও {b} সেমি এবং তাদের দূরত্ব {h} সেমি। ক্ষেত্রফল কত বর্গ সেমি?", ar,
             [(a + b) * h, a * b, ar + h], f"Area = ½ × (a + b) × h = ½ × {a + b} × {h} = {ar} sq cm",
             f"ক্ষেত্রফল = ½ × (a + b) × h = ½ × {a + b} × {h} = {ar} বর্গ সেমি")


def s_divisibility():
    k = random.choice([3, 4, 5, 9, 11])
    good = k * ri(12, 900)
    bad = []
    while len(bad) < 3:
        x = good + ri(1, k - 1) + k * ri(-20, 20)
        if x > 0 and x % k and x not in bad:
            bad.append(x)
    return Q(f"Which of these numbers is divisible by {k}?", f"কোন সংখ্যাটি {k} দিয়ে বিভাজ্য?", str(good), bad,
             f"Use the divisibility rule for {k}: {good} ÷ {k} = {good // k}", f"{k}-এর বিভাজ্যতার নিয়ম ব্যবহার করো: {good} ÷ {k} = {good // k}")


def s_bodmas():
    a, b, c, d = ri(2, 20), ri(2, 9), ri(2, 9), ri(1, 20)
    form = random.choice(["a + b × c", "a × b − c", "(a + b) × c", "a + b × c − d"])
    expr = form.replace("a", str(a)).replace("b", str(b)).replace("c", str(c)).replace("d", str(d))
    val = eval(expr.replace("×", "*").replace("−", "-"))
    wrong = {"a + b × c": (a + b) * c, "a × b − c": a * (b - c), "(a + b) × c": a + b * c, "a + b × c − d": (a + b) * c - d}[form]
    return Q(f"{expr} = ?", f"{expr} = ?", val, [wrong if wrong != val else val + 1, val + 2, val - 1],
             f"Brackets first, then × and ÷, then + and −: {expr} = {val}", f"আগে বন্ধনী, তারপর গুণ-ভাগ, তারপর যোগ-বিয়োগ: {expr} = {val}")


def s_ordinal():
    names = ["Asha", "Bimal", "Chandu", "Dipa", "Esha", "Farid", "Gopal"]
    n = ri(4, 7)
    row = random.sample(names, n)
    i = ri(0, n - 1)
    return Q(f"Children stand in a line: {', '.join(row)}. In which position is {row[i]} (from the left)?",
             f"শিশুরা লাইনে দাঁড়িয়ে আছে: {', '.join(row)}। বাঁদিক থেকে {row[i]} কত নম্বরে আছে?", i + 1,
             [n - i, i, i + 2], f"Count from the left: {row[i]} is number {i + 1}.", f"বাঁদিক থেকে গোনো: {row[i]} আছে {i + 1} নম্বরে।")


def s_angle_measure():
    deg = random.choice([30, 45, 60, 90, 120, 135, 150, 180])
    frac = Fraction(deg, 180)
    rad = ("π" if frac.numerator == 1 else f"{frac.numerator}π") + ("" if frac.denominator == 1 else f"/{frac.denominator}")
    if random.random() < .5:
        return Q(f"Convert {rad} radian into degrees.", f"{rad} রেডিয়ানকে ডিগ্রিতে প্রকাশ করো।", deg, [deg * 2, deg // 2 if deg > 30 else 15, 180 - deg if 180 - deg != deg else 45],
                 f"π radian = 180°, so {rad} = {deg}°", f"π রেডিয়ান = 180°, তাই {rad} = {deg}°")
    m = ri(1, 3)
    return Q(f"How many minutes (′) are there in {m}°?", f"{m}°-এ কত মিনিট (′)?", 60 * m, [100 * m, 60 * m + 60, 3600 * m],
             f"1° = 60′, so {m}° = {60 * m}′", f"1° = 60′, তাই {m}° = {60 * m}′")


def s_side_angle():
    a, b = ri(30, 80), ri(30, 80)
    c = 180 - a - b
    angs = {"A": a, "B": b, "C": c}
    big = max(angs, key=angs.get)
    opp = {"A": "BC", "B": "CA", "C": "AB"}
    if len(set(angs.values())) < 3:
        return s_angles()
    return Q(f"In △ABC, ∠A = {a}°, ∠B = {b}°, ∠C = {c}°. Which side is the longest?",
             f"△ABC-তে ∠A = {a}°, ∠B = {b}°, ∠C = {c}°। কোন বাহুটি সবচেয়ে বড়?", opp[big],
             [s for s in ("AB", "BC", "CA") if s != opp[big]] + ["All equal"],
             f"The longest side is opposite the largest angle (∠{big}): {opp[big]}", f"বৃহত্তম কোণের (∠{big}) বিপরীত বাহুই বৃহত্তম: {opp[big]}")


def s_ascending():
    nums = random.sample(range(100, 9999), 4)
    asc = sorted(nums)
    ans = ", ".join(map(str, asc))
    wrong = [", ".join(map(str, sorted(nums, reverse=True))), ", ".join(map(str, [asc[1], asc[0], asc[2], asc[3]])),
             ", ".join(map(str, [asc[0], asc[2], asc[1], asc[3]]))]
    return Q(f"Arrange in ascending order: {', '.join(map(str, nums))}", f"ঊর্ধ্বক্রমে সাজাও: {', '.join(map(str, nums))}", ans, wrong,
             f"Smallest to largest: {ans}", f"ছোট থেকে বড়: {ans}")


def s_exterior():
    a, b = ri(30, 80), ri(30, 80)
    return Q(f"In a triangle, two interior opposite angles are {a}° and {b}°. Find the exterior angle (degrees).",
             f"একটি ত্রিভুজের দুটি অন্তঃস্থ বিপরীত কোণ {a}° ও {b}°। বহিঃস্থ কোণটি কত ডিগ্রি?", a + b, [180 - a - b, abs(a - b), 360 - a - b],
             f"Exterior angle = sum of the two interior opposite angles = {a + b}°", f"বহিঃস্থ কোণ = দুই অন্তঃস্থ বিপরীত কোণের যোগফল = {a + b}°")


def s_poly_degree():
    cs = [ri(1, 9)] + [ri(-9, 9) for _ in range(ri(1, 4))]
    d = len(cs) - 1
    return Q(f"What is the degree of the polynomial {poly_str(cs)}?", f"{poly_str(cs)} বহুপদীর মাত্রা কত?", d, [d + 1, len(cs), cs[0]] if cs[0] not in (d, d + 1) else [d + 1, d + 2, 0],
             f"Degree = highest power of x = {d}", f"মাত্রা = x-এর সর্বোচ্চ ঘাত = {d}")


def s_seconds():
    m = ri(2, 9)
    return Q(f"How many seconds are there in {m} minutes?", f"{m} মিনিটে কত সেকেন্ড?", 60 * m, [100 * m, 6 * m, 60 * m + 60],
             f"1 minute = 60 seconds → {m} × 60 = {60 * m}", f"1 মিনিট = 60 সেকেন্ড → {m} × 60 = {60 * m}")


def s_estimate():
    a, b = ri(11, 99), ri(11, 99)
    ra, rb = (a + 5) // 10 * 10, (b + 5) // 10 * 10
    return Q(f"Estimate {a} + {b} by rounding each number to the nearest ten.", f"প্রতিটি সংখ্যাকে নিকটতম দশকে আসন্ন করে {a} + {b}-এর আনুমানিক মান বলো।",
             ra + rb, [a + b if a + b != ra + rb else ra + rb + 10, ra + rb + 10, ra + rb - 10],
             f"{a} ≈ {ra}, {b} ≈ {rb} → {ra + rb}", f"{a} ≈ {ra}, {b} ≈ {rb} → {ra + rb}")


SKILLS2 = {
    "count20": s_count20, "make10": s_make10, "mul_small": s_mul_small, "money_small": s_money_small, "pv7": s_pv7,
    "pictograph": s_pictograph, "symmetry": s_symmetry, "solid_faces": s_solid_faces, "turns": s_turns, "map_scale": s_map_scale,
    "frac_mul": s_frac_mul, "dec_mul": s_dec_mul, "recurring": s_recurring, "hcf3": s_hcf3, "alg_lin": s_alg_lin,
    "circle_basic": s_circle_basic, "frac_percent": s_frac_to_percent, "proportion4": s_proportion4, "congruence": s_congruence,
    "sqrt_frac": s_sqrt_frac, "transversal": s_transversal, "quad_angle": s_quad_angle, "polygon_angle": s_polygon_angle,
    "pie_chart": s_pie_chart, "time_work": s_time_work, "mixture": s_mixture, "poly_mul": s_poly_mul, "alg_hcf": s_alg_hcf,
    "quadrant": s_quadrant, "midpoint_thm": s_midpoint_thm, "parallelogram": s_parallelogram, "circle_angle": s_circle_angle,
    "tangent": s_tangent, "similarity": s_similarity, "height_distance": s_height_distance, "trig_comp": s_trig_comp,
    "trig_identity": s_trig_identity, "area_coord": s_area_coord, "section": s_section, "heron": s_heron,
    "inequation": s_inequation, "gp": s_gp, "linear_zero": s_linear_zero, "mean_prop": s_mean_prop, "converse": s_converse,
    "algorithm": s_algorithm, "centroid": s_centroid, "cuboid_more": s_cuboid_more, "reflection": s_reflection, "slope": s_slope,
    "trapezium": s_trapezium, "divisibility": s_divisibility, "bodmas": s_bodmas, "ordinal": s_ordinal,
    "angle_measure": s_angle_measure, "side_angle": s_side_angle, "ascending": s_ascending, "exterior": s_exterior,
    "poly_degree": s_poly_degree, "seconds": s_seconds, "estimate": s_estimate,
}


SKILLS = {
    "count100": lambda: s_count_next(100), "count1000": lambda: s_count_next(999),
    "greatest2": lambda: s_greatest(2), "greatest3": lambda: s_greatest(3),
    "greatest4": lambda: s_greatest(4), "greatest6": lambda: s_greatest(6),
    "add1": lambda: s_add(1), "add2": lambda: s_add(2), "add3": lambda: s_add(3), "add4": lambda: s_add(4),
    "sub1": lambda: s_sub(1), "sub2": lambda: s_sub(2), "sub3": lambda: s_sub(3), "sub4": lambda: s_sub(4),
    "word_add": s_word_add, "word_sub": s_word_sub,
    "mul_table": s_mul_table, "mul21": lambda: s_mul(2, 1), "mul32": lambda: s_mul(3, 2), "mul22": lambda: s_mul(2, 2),
    "div_small": lambda: s_div(5, 10), "div": lambda: s_div(9, 25), "div_big": lambda: s_div(25, 99),
    "pv3": lambda: s_place_value(3), "pv4": lambda: s_place_value(4), "pv5": lambda: s_place_value(5),
    "pv6": lambda: s_place_value(6), "expanded3": lambda: s_expanded(3), "expanded4": lambda: s_expanded(4),
    "rounding": s_rounding, "pattern": lambda: s_pattern(False), "pattern_big": lambda: s_pattern(True),
    "money": s_money, "days_weeks": s_days_weeks, "measure": s_measure, "shape_sides": s_shape_sides,
    "time_add": s_time_add, "roman20": lambda: s_roman(20), "roman100": lambda: s_roman(100),
    "even_odd": s_even_odd, "frac_unit": lambda: s_frac_of(True), "frac_of": lambda: s_frac_of(False),
    "frac_like": s_frac_like, "frac_unlike": s_frac_unlike, "frac_compare": s_frac_compare, "decimal": s_decimal,
    "hcf": lambda: s_hcf(False), "hcf_big": lambda: s_hcf(True), "lcm": s_lcm, "factors_count": s_factors_count,
    "prime_pick": s_prime_pick, "rect": s_rect, "cuboid": s_cuboid, "circle": s_circle,
    "percent_of": s_percent_of, "profit_loss": s_profit_loss, "discount": s_discount,
    "simple_interest": s_simple_interest, "compound_interest": s_compound_interest, "ratio_share": s_ratio_share,
    "unitary": s_unitary, "speed": s_speed, "average": s_average, "median": s_median, "mode": s_mode,
    "integers": s_integers, "lin_eq": lambda: s_lin_eq(False), "lin_eq_neg": lambda: s_lin_eq(True), "simul": s_simul,
    "power": s_power, "square_root": s_square_root, "cube_root": s_cube_root, "alg_eval": s_alg_eval,
    "identity": s_identity, "factorise": s_factorise, "poly_remainder": s_poly_remainder, "zeroes": s_zeroes_sum,
    "quadratic": s_quadratic, "ap": s_ap, "pythagoras": s_pythagoras, "angles": s_angles,
    "distance": s_distance, "midpoint": s_midpoint, "trig_value": s_trig_value, "trig_eval": s_trig_eval,
    "probability": s_probability, "solid": s_solid, "irrational": s_irrational, "surd": s_surd, "log": s_log,
    "sets": s_sets, "gst": s_gst, "rd": s_recurring_deposit, "shares": s_shares, "matrix": s_matrix,
    "partnership": s_partnership, "variation": s_variation,
}
SKILLS.update(SKILLS2)


# ---------------------------------------------------------------------------
# Curriculum: board -> class -> chapters IN BOOK ORDER
#   (English name, Bengali name, [skills])
#   An empty skill list means a construction / drawing / proof chapter:
#   it is shown in the list (so the syllabus is complete) but has no quiz.
# ---------------------------------------------------------------------------
BOOKS = {
    "wb": {1: "Amar Ganit (WBBPE)", 2: "Amar Ganit (WBBPE)", 3: "Amar Ganit (WBBPE)", 4: "Amar Ganit (WBBPE)",
           5: "Amar Ganit (WBBPE)", 6: "Ganitprabha (WBBSE)", 7: "Ganitprabha (WBBSE)", 8: "Ganitprabha (WBBSE)",
           9: "Ganit Prakash (WBBSE)", 10: "Ganit Prakash (WBBSE, Madhyamik)"},
    "cbse": {1: "Joyful Mathematics (NCERT)", 2: "Joyful Mathematics (NCERT)", 3: "Maths Mela (NCERT)",
             4: "Maths Mela (NCERT)", 5: "Maths Mela (NCERT)", 6: "Ganita Prakash (NCERT)",
             7: "Ganita Prakash Part 1 & 2 (NCERT)", 8: "Ganita Prakash Part 1 & 2 (NCERT)",
             9: "Ganita Manjari Part 1 & 2 (NCERT, 2026-27)", 10: "Mathematics (NCERT, rationalised) · CBSE 2026-27"},
    "icse": {1: "CISCE primary curriculum", 2: "CISCE primary curriculum", 3: "CISCE primary curriculum",
             4: "CISCE primary curriculum", 5: "CISCE primary curriculum",
             6: "CISCE syllabus · chapter order of Selina Concise Mathematics", 7: "CISCE syllabus (25 units)",
             8: "CISCE syllabus (25 units)", 9: "CISCE ICSE syllabus 2026-27 · Selina Concise order",
             10: "CISCE ICSE syllabus 2026-27 · Selina Concise order"},
}

CURRICULUM = {
    # ===================== WEST BENGAL =====================
    "wb": {
        1: [("Numbers 1 to 9 and zero", "১ থেকে ৯ ও শূন্য", ["count20"]),
            ("Numbers up to 20", "২০ পর্যন্ত সংখ্যা", ["count20", "greatest2"]),
            ("Addition", "যোগ", ["add1", "word_add", "make10"]),
            ("Subtraction", "বিয়োগ", ["sub1", "word_sub"]),
            ("Numbers up to 100", "১০০ পর্যন্ত সংখ্যা", ["count100", "greatest2"]),
            ("Shapes", "আকার", ["shape_sides"]),
            ("Money", "টাকা-পয়সা", ["money_small"]),
            ("Patterns", "নকশা", ["pattern"])],
        2: [("Numbers up to 100", "১০০ পর্যন্ত সংখ্যা", ["count100", "greatest2"]),
            ("Place value (tens and ones)", "স্থানীয় মান (দশক ও একক)", ["pv3", "expanded3"]),
            ("Addition with carrying", "হাতে রেখে যোগ", ["add2", "word_add"]),
            ("Subtraction with borrowing", "ধার নিয়ে বিয়োগ", ["sub2", "word_sub"]),
            ("Multiplication", "গুণ", ["mul_small", "mul_table"]),
            ("Money", "টাকা-পয়সা", ["money_small", "money"]),
            ("Time and calendar", "সময় ও ক্যালেন্ডার", ["days_weeks"]),
            ("Measurement", "মাপজোখ", ["measure"])],
        3: [("Numbers up to 1000", "১০০০ পর্যন্ত সংখ্যা", ["count1000", "pv3", "greatest3"]),
            ("Addition", "যোগ", ["add3"]), ("Subtraction", "বিয়োগ", ["sub3"]),
            ("Multiplication", "গুণ", ["mul_table", "mul21"]), ("Division", "ভাগ", ["div_small", "div"]),
            ("Fractions (halves, quarters)", "ভগ্নাংশ (অর্ধেক, সিকি)", ["frac_unit"]),
            ("Money", "টাকা-পয়সা", ["money"]), ("Measurement: length, weight, capacity", "দৈর্ঘ্য, ওজন ও তরলের মাপ", ["measure"]),
            ("Time", "সময়", ["time_add", "days_weeks"]), ("Shapes and patterns", "আকার ও নকশা", ["shape_sides", "pattern"])],
        4: [("Numbers up to 10,000", "১০,০০০ পর্যন্ত সংখ্যা", ["pv4", "expanded4", "greatest4"]),
            ("Addition and subtraction", "যোগ ও বিয়োগ", ["add4", "sub4"]),
            ("Multiplication", "গুণ", ["mul32"]), ("Division", "ভাগ", ["div", "div_big"]),
            ("Fractions", "ভগ্নাংশ", ["frac_like", "frac_of"]), ("Decimals (introduction)", "দশমিক (পরিচয়)", ["decimal"]),
            ("Roman numerals", "রোমান সংখ্যা", ["roman20"]), ("Measurement", "মাপজোখ", ["measure"]),
            ("Time", "সময়", ["time_add", "seconds"]), ("Perimeter", "পরিসীমা", ["rect"]),
            ("Data (picture graphs)", "তথ্য (ছবি-লেখ)", ["pictograph"])],
        5: [("Large numbers", "বড় সংখ্যা", ["pv6", "greatest6"]), ("Four operations", "চার প্রক্রিয়া", ["add4", "sub4", "mul32", "div_big"]),
            ("Factors and multiples", "গুণনীয়ক ও গুণিতক", ["factors_count", "prime_pick", "divisibility"]),
            ("HCF and LCM", "গ.সা.গু. ও ল.সা.গু.", ["hcf", "lcm"]), ("Fractions", "ভগ্নাংশ", ["frac_unlike", "frac_compare"]),
            ("Decimals", "দশমিক", ["decimal"]), ("Percentage", "শতকরা", ["percent_of"]),
            ("Average", "গড়", ["average"]), ("Area and perimeter", "ক্ষেত্রফল ও পরিসীমা", ["rect"]),
            ("Volume", "ঘনফল", ["cuboid"]), ("Roman numerals", "রোমান সংখ্যা", ["roman100"])],
        6: [("Revision of previous lessons", "পূর্বপাঠের পুনরালোচনা", ["add4", "sub4", "mul32", "div_big"]),
            ("Seven and eight digit numbers", "সাত ও আট অঙ্কের সংখ্যার ধারণা", ["pv7", "greatest6"]),
            ("Logical approximation of numbers", "সংখ্যার যুক্তিসম্মত আসন্নমান", ["rounding", "estimate"]),
            ("Roman numbers", "রোমান সংখ্যা", ["roman100"]),
            ("Concept of algebraic variables", "বীজগাণিতিক চলের ধারণা", ["alg_lin"]),
            ("Multiplication and division of fractions", "ভগ্নাংশের গুণ ও ভাগ", ["frac_mul"]),
            ("Multiplication and division of decimals", "দশমিক ভগ্নাংশের গুণ ও ভাগ", ["dec_mul"]),
            ("Metric system", "মেট্রিক পদ্ধতি", ["measure"]), ("Percentage", "শতকরা", ["percent_of"]),
            ("Recurring decimal numbers", "আবৃত্ত দশমিক সংখ্যা", ["recurring"]),
            ("Geometrical concepts of regular solids", "নিয়মিত ঘনবস্তু সংক্রান্ত জ্যামিতিক ধারণা", ["solid_faces"]),
            ("HCF and LCM of three numbers", "তিনটি সংখ্যার গ.সা.গু. ও ল.সা.গু.", ["hcf3"]),
            ("Data handling and analysis", "তথ্য বিশ্লেষণ", ["pictograph", "average"]),
            ("Line, line segment, ray and point", "বিন্দু, রেখা, রেখাংশ ও রশ্মি", []),
            ("Area and perimeter", "ক্ষেত্রফল ও পরিসীমা নির্ণয়", ["rect"]),
            ("Directed numbers and the number line", "ধনাত্মক-ঋণাত্মক সংখ্যা ও সংখ্যারেখা", ["integers"]),
            ("Instruments of the geometry box", "জ্যামিতি বাক্সের যন্ত্রপাতি", []),
            ("Square root", "বর্গমূল", ["square_root"]), ("Measurement of time", "সময়ের পরিমাপ", ["time_add", "seconds"]),
            ("The circle", "বৃত্তের ধারণা", ["circle_basic"]),
            ("Ratio and proportion", "অনুপাত ও সমানুপাতের ধারণা", ["ratio_share", "proportion4"]),
            ("Drawing geometrical figures", "বিভিন্ন জ্যামিতিক চিত্র অঙ্কন", []), ("Symmetry", "প্রতিসাম্য", ["symmetry"]),
            ("Solids seen from different sides", "বিভিন্ন দিক থেকে ঘনবস্তু", ["solid_faces"]),
            ("Fun with numbers", "সংখ্যা নিয়ে মজা", ["pattern_big", "even_odd"]),
            ("Nets of regular solids", "নিয়মিত ঘনবস্তুর খোলা রূপ", ["solid_faces"]),
            ("Fraction, decimal, percentage and ratio", "ভগ্নাংশ, দশমিক, শতকরা ও অনুপাতের সম্পর্ক", ["frac_percent"])],
        7: [("Revision of previous knowledge", "পূর্বপাঠের পুনরালোচনা", ["frac_mul", "dec_mul", "percent_of"]),
            ("Ratio", "অনুপাত", ["ratio_share"]), ("Proportion", "সমানুপাত", ["proportion4", "unitary"]),
            ("Operations on integers", "পূর্ণসংখ্যার যোগ, বিয়োগ, গুণ ও ভাগ", ["integers"]),
            ("Concept of index", "ঘাতের ধারণা", ["power"]), ("Algebraic operations", "বীজগাণিতিক যোগ, বিয়োগ, গুণ ও ভাগ", ["alg_eval", "poly_mul"]),
            ("Drawing angles with a compass", "কম্পাসের সাহায্যে কোণ অঙ্কন", []),
            ("Construction of triangles", "ত্রিভুজ অঙ্কন", []), ("Congruence", "সর্বসমতার ধারণা", ["congruence"]),
            ("Approximation of values", "আসন্ন মান", ["rounding", "estimate"]),
            ("Square root of fractions", "ভগ্নাংশের বর্গমূল", ["sqrt_frac"]),
            ("Algebraic formulae", "বীজগাণিতিক সূত্রাবলি", ["identity"]),
            ("Parallel lines and transversal", "সমান্তরাল সরলরেখা ও ছেদক", ["transversal"]),
            ("Properties of triangles", "ত্রিভুজের ধর্ম", ["angles", "exterior"]),
            ("Time and distance", "সময় ও দূরত্ব", ["speed"]), ("Double bar graph", "দ্বিস্তম্ভ লেখচিত্র", ["pictograph", "average"]),
            ("Area of rectangles and squares", "আয়তক্ষেত্র ও বর্গক্ষেত্রের ক্ষেত্রফল", ["rect"]),
            ("Symmetry", "প্রতিসাম্য", ["symmetry"]), ("Factorisation", "উৎপাদকে বিশ্লেষণ", ["factorise"]),
            ("Types of quadrilaterals", "চতুর্ভুজের শ্রেণিবিভাগ", ["quad_angle", "parallelogram"]),
            ("Construction of quadrilaterals", "চতুর্ভুজ অঙ্কন", []),
            ("Framing equations and solving them", "সমীকরণ গঠন ও সমাধান", ["lin_eq"]),
            ("Fun with sums", "অঙ্ক নিয়ে মজা", ["bodmas", "pattern_big"])],
        8: [("Revision", "পূর্বপাঠের পুনরালোচনা", ["percent_of", "frac_unlike", "integers"]), ("Pie chart", "পাই-চিত্র", ["pie_chart"]),
            ("Rational numbers", "মূলদ সংখ্যার ধারণা", ["frac_unlike", "frac_compare"]),
            ("Multiplication and division of polynomials", "বহুপদী সংখ্যামালার গুণ ও ভাগ", ["poly_mul"]),
            ("Cubes", "ঘনফল নির্ণয়", ["cube_root"]),
            ("Complementary, supplementary and adjacent angles", "পূরক কোণ, সম্পূরক কোণ ও সন্নিহিত কোণ", ["angles"]),
            ("Vertically opposite angles", "বিপ্রতীপ কোণের ধারণা", ["angles"]),
            ("Parallel lines and transversal", "সমান্তরাল সরলরেখা ও ছেদকের ধর্ম", ["transversal"]),
            ("Sides and opposite angles of a triangle", "ত্রিভুজের দুটি বাহু ও তাদের বিপরীত কোণের সম্পর্ক", ["side_angle"]),
            ("Rule of three", "ত্রৈরাশিক", ["unitary", "proportion4"]), ("Percentage", "শতকরা", ["percent_of", "profit_loss"]),
            ("Mixture", "মিশ্রণ", ["mixture"]), ("Factorisation of algebraic expressions", "বীজগাণিতিক সংখ্যামালার উৎপাদকে বিশ্লেষণ", ["factorise"]),
            ("HCF and LCM of algebraic expressions", "বীজগাণিতিক সংখ্যামালার গ.সা.গু. ও ল.সা.গু.", ["alg_hcf"]),
            ("Simplification of algebraic expressions", "বীজগাণিতিক সংখ্যামালার সরলীকরণ", ["alg_eval", "identity"]),
            ("Verifying angles and sides of a triangle", "ত্রিভুজের কোণ ও বাহুর সম্পর্কের যাচাই", ["side_angle", "exterior"]),
            ("Time and work", "সময় ও কার্য", ["time_work"]), ("Graphs", "লেখচিত্র", ["quadrant"]),
            ("Forming and solving equations", "সমীকরণ গঠন ও সমাধান", ["lin_eq_neg"]),
            ("Geometrical proofs", "জ্যামিতিক প্রমাণ", ["angles", "transversal"]),
            ("Construction of triangles", "ত্রিভুজ অঙ্কন", []), ("Construction of parallel lines", "সমান্তরাল সরলরেখা অঙ্কন", []),
            ("Dividing a line segment into 3 or 5 equal parts", "সরলরেখাংশকে তিন ও পাঁচ সমান ভাগে বিভক্ত করা", []),
            ("A few interesting problems", "কয়েকটি মজার অঙ্ক", ["bodmas", "pattern_big"])],
        9: [("Real numbers", "বাস্তব সংখ্যা", ["irrational", "surd", "recurring"]), ("Laws of indices", "সূচকের নিয়মাবলি", ["power"]),
            ("Graph", "লেখচিত্র", ["quadrant"]), ("Coordinate geometry: distance formula", "স্থানাঙ্ক জ্যামিতি: দূরত্ব নির্ণয়", ["distance"]),
            ("Linear simultaneous equations", "রৈখিক সহসমীকরণ (দুই চলবিশিষ্ট)", ["simul"]),
            ("Properties of parallelogram", "সামান্তরিকের ধর্ম", ["parallelogram"]), ("Polynomial", "বহুপদী সংখ্যামালা", ["poly_degree", "poly_remainder"]),
            ("Factorisation", "উৎপাদকে বিশ্লেষণ", ["factorise"]),
            ("Transversal and mid-point theorem", "ভেদক ও মধ্যবিন্দু সংক্রান্ত উপপাদ্য", ["midpoint_thm"]),
            ("Profit and loss", "লাভ ও ক্ষতি", ["profit_loss", "discount"]), ("Statistics", "রাশিবিজ্ঞান", ["average", "median", "mode"]),
            ("Theorems on area", "ক্ষেত্রফল সংক্রান্ত উপপাদ্য", ["parallelogram", "rect"]),
            ("Construction: parallelogram equal in area to a triangle", "সম্পাদ্য: ত্রিভুজের সমান ক্ষেত্রফলবিশিষ্ট সামান্তরিক অঙ্কন", []),
            ("Construction: triangle equal in area to a quadrilateral", "সম্পাদ্য: চতুর্ভুজের সমান ক্ষেত্রফলবিশিষ্ট ত্রিভুজ অঙ্কন", []),
            ("Area and perimeter of triangle and quadrilateral", "ত্রিভুজ ও চতুর্ভুজের পরিসীমা ও ক্ষেত্রফল", ["heron", "trapezium"]),
            ("Circumference of circle", "বৃত্তের পরিধি", ["circle"]), ("Theorems on concurrence", "সমবিন্দু সংক্রান্ত উপপাদ্য", ["centroid"]),
            ("Area of circular region", "বৃত্তের ক্ষেত্রফল", ["circle"]),
            ("Coordinate geometry: division of a line segment", "স্থানাঙ্ক জ্যামিতি: সরলরেখাংশের অন্তঃস্থ ও বহিঃস্থ বিভাজন", ["section", "midpoint"]),
            ("Coordinate geometry: area of a triangle", "স্থানাঙ্ক জ্যামিতি: ত্রিভুজাকার ক্ষেত্রের ক্ষেত্রফল", ["area_coord"]),
            ("Logarithm", "লগারিদম", ["log"])],
        10: [("Quadratic equations in one variable", "একচলবিশিষ্ট দ্বিঘাত সমীকরণ", ["quadratic"]),
             ("Simple interest", "সরল সুদকষা", ["simple_interest"]), ("Theorems related to circle", "বৃত্ত সম্পর্কিত উপপাদ্য", ["tangent", "circle_basic"]),
             ("Rectangular parallelopiped (cuboid)", "আয়তঘন", ["cuboid", "cuboid_more"]),
             ("Ratio and proportion", "অনুপাত ও সমানুপাত", ["ratio_share", "proportion4", "mean_prop"]),
             ("Compound interest and uniform rate of increase or decrease", "চক্রবৃদ্ধি সুদ ও সমহার বৃদ্ধি বা হ্রাস", ["compound_interest"]),
             ("Theorems related to angles in a circle", "বৃত্তস্থ কোণ সম্পর্কিত উপপাদ্য", ["circle_angle"]),
             ("Right circular cylinder", "লম্ব বৃত্তাকার চোঙ", ["solid"]), ("Quadratic surd", "দ্বিঘাত করণী", ["surd"]),
             ("Theorems related to cyclic quadrilateral", "বৃত্তস্থ চতুর্ভুজ সম্পর্কিত উপপাদ্য", ["circle_angle"]),
             ("Construction: circumcircle and incircle of a triangle", "সম্পাদ্য: ত্রিভুজের পরিবৃত্ত ও অন্তর্বৃত্ত অঙ্কন", []),
             ("Sphere", "গোলক", ["solid"]), ("Variation", "ভেদ", ["variation"]), ("Partnership business", "অংশীদারি কারবার", ["partnership"]),
             ("Theorems related to tangent to a circle", "বৃত্তের স্পর্শক সম্পর্কিত উপপাদ্য", ["tangent"]),
             ("Right circular cone", "লম্ব বৃত্তাকার শঙ্কু", ["solid"]),
             ("Construction: tangent to a circle", "সম্পাদ্য: বৃত্তের স্পর্শক অঙ্কন", []), ("Similarity", "সদৃশতা", ["similarity"]),
             ("Real-life problems on solids", "বিভিন্ন ঘনবস্তু সংক্রান্ত বাস্তব সমস্যা", ["solid", "cuboid_more"]),
             ("Trigonometry: measuring angles", "ত্রিকোণমিতি: কোণ পরিমাপের ধারণা", ["angle_measure"]),
             ("Construction: mean proportional", "সম্পাদ্য: মধ্যসমানুপাতী নির্ণয়", ["mean_prop"]),
             ("Pythagoras theorem", "পিথাগোরাসের উপপাদ্য", ["pythagoras"]),
             ("Trigonometric ratios and identities", "ত্রিকোণমিতিক অনুপাত এবং ত্রিকোণমিতিক অভেদাবলি", ["trig_value", "trig_eval", "trig_identity"]),
             ("Trigonometric ratios of complementary angles", "পূরক কোণের ত্রিকোণমিতিক অনুপাত", ["trig_comp"]),
             ("Heights and distances", "ত্রিকোণমিতিক অনুপাতের প্রয়োগ: উচ্চতা ও দূরত্ব", ["height_distance"]),
             ("Statistics: mean, median, ogive, mode", "রাশিবিজ্ঞান: গড়, মধ্যমা, ওজাইভ, সংখ্যাগুরুমান", ["average", "median", "mode"])],
    },
    # ===================== CBSE (NCERT) =====================
    "cbse": {
        1: [("Finding the Furry Cat!", "লোমশ বিড়াল খোঁজো! (অবস্থান)", ["ordinal"]),
            ("What is Long? What is Round?", "কোনটা লম্বা? কোনটা গোল?", ["shape_sides"]), ("Mango Treat", "আমের ভোজ (১-৯ গোনা)", ["count20"]),
            ("Making 10", "১০ বানাই", ["make10"]), ("How Many?", "কতগুলো?", ["count20", "greatest2"]),
            ("Vegetable Farm", "সবজি খেত (যোগ)", ["add1", "word_add"]), ("Lina's Family", "লিনার পরিবার (বিয়োগ)", ["sub1", "word_sub"]),
            ("Fun with Numbers", "সংখ্যা নিয়ে মজা", ["count100", "greatest2"]), ("Utsav", "উৎসব (নকশা)", ["pattern"]),
            ("How do I Spend my Day?", "আমার দিন কীভাবে কাটে (সময়)", ["days_weeks"]),
            ("How Many Times?", "কতবার? (বারবার যোগ)", ["mul_small"]), ("How Much Can We Spend?", "কত খরচ করতে পারি? (টাকা)", ["money_small"]),
            ("So Many Toys", "কত খেলনা! (তথ্য)", ["pictograph"])],
        2: [("A Day at the Beach", "সমুদ্রতীরে একদিন (গোনা)", ["count100", "pattern"]),
            ("Shapes Around Us", "আমাদের চারপাশের আকার", ["shape_sides"]), ("Fun with Numbers", "সংখ্যা নিয়ে মজা", ["pv3", "greatest2", "add2"]),
            ("Shadow Story", "ছায়ার গল্প (ঘনবস্তু)", ["solid_faces"]), ("Playing with Lines", "রেখা নিয়ে খেলা", ["shape_sides"]),
            ("Decoration for Festival", "উৎসবের সাজ (নকশা)", ["pattern"]), ("Rani's Gift", "রানির উপহার (মাপ)", ["measure", "add2", "sub2"]),
            ("Grouping and Sharing", "দল বানানো ও ভাগ করা", ["mul_small", "div_small"]),
            ("Which Season is it?", "কোন ঋতু? (ক্যালেন্ডার)", ["days_weeks"]), ("Fun at the Fair", "মেলায় মজা (টাকা)", ["money_small", "money"]),
            ("Data Handling", "তথ্য পরিচালনা", ["pictograph"])],
        3: [("What's in a Name?", "নামে কী আছে? (গোনা ও ট্যালি)", ["count100"]), ("Toy Joy", "খেলনার আনন্দ (আকার)", ["solid_faces", "shape_sides"]),
            ("Double Century", "দ্বিশতক (২০০ পর্যন্ত)", ["count1000", "add2"]), ("Vacation with My Nani Maa", "দিদিমার সঙ্গে ছুটি (নকশা)", ["pattern"]),
            ("Fun with Shapes", "আকার নিয়ে মজা", ["shape_sides"]), ("House of Hundreds – I", "শতকের ঘর – ১", ["pv3", "greatest3"]),
            ("Raksha Bandhan", "রাখিবন্ধন (গুণ)", ["mul_table"]), ("Fair Share", "সমান ভাগ (ভাগ ও ভগ্নাংশ)", ["div_small", "frac_unit"]),
            ("House of Hundreds – II", "শতকের ঘর – ২ (যোগ-বিয়োগ)", ["add3", "sub3"]), ("Fun at Class Party!", "ক্লাস পার্টির মজা (মাপ)", ["measure"]),
            ("Filling and Lifting", "ভরা আর তোলা (ওজন ও আয়তন)", ["measure"]), ("Give and Take", "দেওয়া-নেওয়া", ["add3", "sub3", "money"]),
            ("Time Goes On", "সময় চলে যায়", ["days_weeks", "time_add"]), ("The Surajkund Fair", "সূরজকুণ্ড মেলা", ["money", "pictograph"])],
        4: [("Shapes Around Us", "আমাদের চারপাশের আকার", ["shape_sides"]), ("Hide and Seek", "লুকোচুরি (বিভিন্ন দিক থেকে দেখা)", ["solid_faces"]),
            ("Pattern Around Us", "চারপাশের নকশা", ["pattern_big"]), ("Thousands Around Us", "আমাদের চারপাশে হাজার", ["pv4", "expanded4"]),
            ("Sharing and Measuring", "ভাগ করা ও মাপা (ভগ্নাংশ)", ["frac_unit", "frac_of"]), ("Measuring Length", "দৈর্ঘ্য মাপা", ["measure"]),
            ("The Cleanest Village", "সবচেয়ে পরিষ্কার গ্রাম (যোগ-বিয়োগ)", ["add3", "sub3"]), ("Weigh it, Pour it", "ওজন করো, ঢালো", ["measure"]),
            ("Equal Groups", "সমান দল (গুণ)", ["mul21", "mul_table"]),
            ("Elephants, Tigers and Leopards", "হাতি, বাঘ আর চিতা (গুণ ও ভাগ)", ["mul21", "div"]), ("Fun with Symmetry", "প্রতিসাম্য নিয়ে মজা", ["symmetry"]),
            ("Ticking Clocks and Turning Calendar", "ঘড়ি আর ক্যালেন্ডার", ["time_add", "days_weeks"]),
            ("The Transport Museum", "পরিবহন জাদুঘর (বড় সংখ্যা)", ["add4", "greatest4"]), ("Data Handling", "তথ্য পরিচালনা", ["pictograph"])],
        5: [("We the Travellers – I", "আমরা পর্যটক – ১ (বড় সংখ্যা)", ["pv5", "rounding"]), ("Fractions", "ভগ্নাংশ", ["frac_like", "frac_of"]),
            ("Angles as Turns", "পাক হিসেবে কোণ", ["turns"]), ("We the Travellers – II", "আমরা পর্যটক – ২ (যোগ-বিয়োগ)", ["add4", "sub4"]),
            ("Far and Near", "দূরে ও কাছে (দৈর্ঘ্য)", ["measure", "map_scale"]), ("The Dairy Farm", "গোশালা (গুণ)", ["mul32"]),
            ("Shapes and Patterns", "আকার ও নকশা", ["shape_sides", "pattern_big"]), ("Weight and Capacity", "ওজন ও ধারকত্ব", ["measure"]),
            ("Coconut Farm", "নারকেল বাগান (ভাগ)", ["div_big"]), ("Symmetrical Designs", "প্রতিসম নকশা", ["symmetry"]),
            ("Grandmother's Quilt", "দিদিমার কাঁথা (ক্ষেত্রফল ও পরিসীমা)", ["rect"]), ("Racing Seconds", "সেকেন্ডের দৌড়", ["seconds", "time_add"]),
            ("Animal Jumps", "প্রাণীদের লাফ (গুণিতক ও উৎপাদক)", ["lcm", "factors_count"]), ("Maps and Locations", "মানচিত্র ও অবস্থান", ["map_scale"]),
            ("Data Through Pictures", "ছবির মাধ্যমে তথ্য", ["pictograph", "average"])],
        6: [("Patterns in Mathematics", "গণিতে নকশা", ["pattern_big"]), ("Lines and Angles", "রেখা ও কোণ", ["angles", "turns"]),
            ("Number Play", "সংখ্যার খেলা", ["divisibility", "even_odd"]), ("Data Handling and Presentation", "তথ্য পরিচালনা ও উপস্থাপন", ["pictograph"]),
            ("Prime Time", "মৌলিক সংখ্যা", ["prime_pick", "factors_count", "hcf", "lcm"]), ("Perimeter and Area", "পরিসীমা ও ক্ষেত্রফল", ["rect"]),
            ("Fractions", "ভগ্নাংশ", ["frac_unlike", "frac_compare"]), ("Playing with Constructions", "অঙ্কন নিয়ে খেলা", []),
            ("Symmetry", "প্রতিসাম্য", ["symmetry"]), ("The Other Side of Zero", "শূন্যের অন্য দিক (পূর্ণসংখ্যা)", ["integers"])],
        7: [("Large Numbers Around Us", "আমাদের চারপাশের বড় সংখ্যা", ["pv7", "rounding"]), ("Arithmetic Expressions", "গাণিতিক রাশি", ["bodmas"]),
            ("A Peek Beyond the Point", "দশমিকের ওপারে", ["decimal"]), ("Expressions using Letter-Numbers", "অক্ষর-সংখ্যা দিয়ে রাশি", ["alg_lin", "alg_eval"]),
            ("Parallel and Intersecting Lines", "সমান্তরাল ও ছেদী রেখা", ["transversal"]), ("Number Play", "সংখ্যার খেলা", ["divisibility", "pattern_big"]),
            ("A Tale of Three Intersecting Lines", "তিনটি ছেদী রেখার গল্প (ত্রিভুজ)", ["angles", "exterior"]),
            ("Working with Fractions", "ভগ্নাংশ নিয়ে কাজ", ["frac_mul"]), ("Geometric Twins", "জ্যামিতিক যমজ (সর্বসমতা)", ["congruence"]),
            ("Operations with Integers", "পূর্ণসংখ্যার প্রক্রিয়া", ["integers"]), ("Finding Common Ground", "সাধারণ খোঁজা (গ.সা.গু. ও ল.সা.গু.)", ["hcf", "lcm"]),
            ("Another Peek Beyond the Point", "দশমিকের ওপারে আবার", ["dec_mul"]), ("Connecting the Dots", "বিন্দু মেলাও (তথ্য)", ["average", "median"]),
            ("Constructions and Tilings", "অঙ্কন ও টালি", []), ("Finding the Unknown", "অজানাকে খোঁজা (সমীকরণ)", ["lin_eq"])],
        8: [("A Square and a Cube", "বর্গ ও ঘন", ["square_root", "cube_root"]), ("Power Play", "ঘাতের খেলা", ["power"]),
            ("A Story of Numbers", "সংখ্যার গল্প", ["roman100", "pv6"]), ("Quadrilaterals", "চতুর্ভুজ", ["quad_angle", "parallelogram"]),
            ("Number Play", "সংখ্যার খেলা", ["divisibility"]), ("We Distribute, Yet Things Multiply", "বণ্টন করি, তবু গুণ বাড়ে", ["poly_mul", "identity"]),
            ("Proportional Reasoning – 1", "সমানুপাতিক যুক্তি – ১", ["ratio_share", "proportion4"]),
            ("Fractions in Disguise", "ছদ্মবেশী ভগ্নাংশ (শতকরা)", ["percent_of", "profit_loss", "discount"]),
            ("The Baudhayana–Pythagoras Theorem", "বৌধায়ন–পিথাগোরাসের উপপাদ্য", ["pythagoras"]),
            ("Proportional Reasoning – 2", "সমানুপাতিক যুক্তি – ২", ["variation", "unitary"]),
            ("Exploring Some Geometric Themes", "কিছু জ্যামিতিক বিষয়", ["solid_faces", "polygon_angle"]),
            ("Tales by Dots and Lines", "বিন্দু আর রেখার গল্প (তথ্য)", ["average", "median", "mode"]), ("Algebra Play", "বীজগণিতের খেলা", ["lin_eq_neg", "alg_eval"]),
            ("Area", "ক্ষেত্রফল", ["trapezium", "rect"])],
        9: [("Orienting Yourself: The Use of Coordinates", "স্থানাঙ্কের ব্যবহার", ["quadrant", "distance"]),
            ("Introduction to Linear Polynomials", "রৈখিক বহুপদীর পরিচয়", ["linear_zero", "poly_degree"]),
            ("The World of Numbers", "সংখ্যার জগৎ", ["irrational", "surd", "recurring"]),
            ("Exploring Algebraic Identities", "বীজগাণিতিক অভেদ", ["identity", "factorise"]),
            ("I'm Up and Down, and Round and Round (Circles)", "বৃত্ত", ["circle_angle", "circle_basic"]),
            ("Measuring Space: Perimeter and Area", "পরিসীমা ও ক্ষেত্রফল", ["heron", "trapezium"]),
            ("The Mathematics of Maybe: Introduction to Probability", "সম্ভাবনার পরিচয়", ["probability"]),
            ("Predicting What Comes Next: Sequences and Progressions", "অনুক্রম ও প্রগতি", ["ap", "pattern_big"]),
            ("Propositions and their Converses", "প্রতিজ্ঞা ও তার বিপরীত", ["converse"]),
            ("How Quantities Combine: Understanding Data", "তথ্য বোঝা", ["average", "median", "mode"]),
            ("The World of Algorithms", "অ্যালগরিদমের জগৎ", ["algorithm"]), ("Quadrilaterals", "চতুর্ভুজ", ["quad_angle", "parallelogram", "midpoint_thm"]),
            ("Two Variables, One Line", "দুই চল, এক রেখা", ["simul", "slope"]),
            ("Math of Space: Surface Area and Volume", "পৃষ্ঠতলের ক্ষেত্রফল ও আয়তন", ["solid", "cuboid_more"])],
        10: [("Real Numbers", "বাস্তব সংখ্যা", ["hcf_big", "lcm", "irrational"]), ("Polynomials", "বহুপদী", ["zeroes"]),
             ("Pair of Linear Equations in Two Variables", "দুই চলবিশিষ্ট রৈখিক সমীকরণ জোড়", ["simul"]),
             ("Quadratic Equations", "দ্বিঘাত সমীকরণ", ["quadratic"]), ("Arithmetic Progressions", "সমান্তর প্রগতি", ["ap"]),
             ("Triangles", "ত্রিভুজ (সদৃশতা)", ["similarity"]), ("Coordinate Geometry", "স্থানাঙ্ক জ্যামিতি", ["distance", "section", "midpoint"]),
             ("Introduction to Trigonometry", "ত্রিকোণমিতির পরিচয়", ["trig_value", "trig_eval", "trig_identity"]),
             ("Some Applications of Trigonometry", "ত্রিকোণমিতির প্রয়োগ (উচ্চতা ও দূরত্ব)", ["height_distance"]),
             ("Circles", "বৃত্ত (স্পর্শক)", ["tangent"]), ("Areas Related to Circles", "বৃত্ত সংক্রান্ত ক্ষেত্রফল", ["circle"]),
             ("Surface Areas and Volumes", "পৃষ্ঠতলের ক্ষেত্রফল ও আয়তন", ["solid"]), ("Statistics", "রাশিবিজ্ঞান", ["average", "median", "mode"]),
             ("Probability", "সম্ভাবনা", ["probability"])],
    },
    # ===================== ICSE (CISCE) =====================
    "icse": {
        1: [("Pre-number concepts and numbers 1 to 10", "সংখ্যার আগের ধারণা ও ১-১০", ["count20"]),
            ("Numbers up to 100 and number names", "১০০ পর্যন্ত সংখ্যা ও নাম", ["count100"]), ("Addition", "যোগ", ["add1", "make10", "word_add"]),
            ("Subtraction", "বিয়োগ", ["sub1", "word_sub"]), ("Shapes", "আকার", ["shape_sides"]),
            ("Ascending and descending order", "ঊর্ধ্বক্রম ও অধঃক্রম", ["greatest2"]), ("Ordinal numbers", "ক্রমবাচক সংখ্যা", ["ordinal"]),
            ("Measurement", "মাপজোখ", ["measure"]), ("Money", "টাকা-পয়সা", ["money_small"]),
            ("Multiplication (tables of 2, 3, 5, 10)", "গুণ (২, ৩, ৫, ১০-এর নামতা)", ["mul_small"]), ("Data handling", "তথ্য পরিচালনা", ["pictograph"]),
            ("Time and calendar", "সময় ও ক্যালেন্ডার", ["days_weeks"])],
        2: [("Numbers up to 1000", "১০০০ পর্যন্ত সংখ্যা", ["count1000", "pv3", "expanded3"]), ("Addition with carrying", "হাতে রেখে যোগ", ["add2"]),
            ("Subtraction with borrowing", "ধার নিয়ে বিয়োগ", ["sub2"]), ("Multiplication", "গুণ", ["mul_table"]),
            ("Division", "ভাগ", ["div_small"]), ("Geometry: shapes and lines", "জ্যামিতি: আকার ও রেখা", ["shape_sides"]),
            ("Measurement", "মাপজোখ", ["measure"]), ("Money", "টাকা-পয়সা", ["money"]), ("Time", "সময়", ["days_weeks"]),
            ("Data handling", "তথ্য পরিচালনা", ["pictograph"]), ("Patterns", "নকশা", ["pattern"])],
        3: [("Numbers", "সংখ্যা", ["pv4", "expanded4", "ascending"]), ("Number operations", "সংখ্যার প্রক্রিয়া", ["add3", "sub3", "mul21", "div_small"]),
            ("Fractions", "ভগ্নাংশ", ["frac_unit"]), ("Geometry", "জ্যামিতি", ["shape_sides"]), ("Measurement", "মাপজোখ", ["measure"]),
            ("Time and money", "সময় ও টাকা", ["time_add", "money"]), ("Roman numerals", "রোমান সংখ্যা", ["roman20"]),
            ("Data handling", "তথ্য পরিচালনা", ["pictograph"]), ("Patterns", "নকশা", ["pattern"])],
        4: [("Numbers", "সংখ্যা", ["pv5", "rounding", "roman100"]), ("Number operations", "সংখ্যার প্রক্রিয়া", ["mul32", "div"]),
            ("Playing with numbers (factors and multiples)", "সংখ্যার খেলা (গুণনীয়ক ও গুণিতক)", ["factors_count", "lcm"]),
            ("Fractions", "ভগ্নাংশ", ["frac_like", "frac_of"]), ("Decimals", "দশমিক", ["decimal"]),
            ("Geometry", "জ্যামিতি", ["shape_sides", "symmetry"]), ("Measurement", "মাপজোখ", ["measure", "rect", "time_add"]),
            ("Data handling", "তথ্য পরিচালনা", ["pictograph"]), ("Patterns", "নকশা", ["pattern_big"])],
        5: [("Numbers", "সংখ্যা", ["pv6", "rounding"]), ("Number operations", "সংখ্যার প্রক্রিয়া", ["mul32", "div_big", "bodmas"]),
            ("Fractions and decimals", "ভগ্নাংশ ও দশমিক", ["frac_unlike", "decimal"]),
            ("Playing with numbers (factors and multiples)", "সংখ্যার খেলা (গুণনীয়ক ও গুণিতক)", ["hcf", "lcm", "prime_pick"]),
            ("Introduction to negative numbers", "ঋণাত্মক সংখ্যার পরিচয়", ["integers"]), ("Geometry", "জ্যামিতি", ["angles", "symmetry"]),
            ("Measurement", "মাপজোখ", ["rect", "cuboid", "measure"]), ("Introduction to percentage", "শতকরার পরিচয়", ["percent_of", "frac_percent"]),
            ("Data handling", "তথ্য পরিচালনা", ["pictograph", "average"]), ("Patterns", "নকশা", ["pattern_big"])],
        6: [("Number system", "সংখ্যা পদ্ধতি", ["pv6"]), ("Estimation", "আনুমানিক মান", ["estimate", "rounding"]),
            ("Numbers in Indian and international system", "ভারতীয় ও আন্তর্জাতিক সংখ্যা পদ্ধতি", ["pv7"]), ("Place value", "স্থানীয় মান", ["pv6"]),
            ("Natural numbers and whole numbers", "স্বাভাবিক ও পূর্ণ সংখ্যা", ["count1000", "bodmas"]),
            ("Negative numbers and integers", "ঋণাত্মক সংখ্যা ও অখণ্ড সংখ্যা", ["integers"]), ("Number line", "সংখ্যারেখা", ["integers"]),
            ("HCF and LCM", "গ.সা.গু. ও ল.সা.গু.", ["hcf", "lcm"]), ("Playing with numbers", "সংখ্যার খেলা", ["divisibility"]),
            ("Sets", "সেট", ["sets"]), ("Ratio", "অনুপাত", ["ratio_share"]), ("Proportion", "সমানুপাত", ["proportion4"]),
            ("Unitary method", "ঐকিক নিয়ম", ["unitary"]), ("Fractions", "ভগ্নাংশ", ["frac_unlike", "frac_mul"]),
            ("Decimal fractions", "দশমিক ভগ্নাংশ", ["decimal", "dec_mul"]), ("Percent (percentage)", "শতকরা", ["percent_of", "frac_percent"]),
            ("Idea of speed, distance and time", "গতি, দূরত্ব ও সময়", ["speed"]), ("Fundamental concepts (algebra)", "বীজগণিতের মৌলিক ধারণা", ["alg_lin"]),
            ("Fundamental operations (algebra)", "বীজগণিতের মৌলিক প্রক্রিয়া", ["alg_eval"]), ("Substitution", "মান বসানো", ["alg_lin", "alg_eval"]),
            ("Framing algebraic expressions", "বীজগাণিতিক রাশি গঠন", ["alg_lin"]), ("Simple (linear) equations", "সরল সমীকরণ", ["lin_eq"]),
            ("Fundamental concepts (geometry)", "জ্যামিতির মৌলিক ধারণা", []), ("Angles", "কোণ", ["angles"]),
            ("Properties of angles and lines", "কোণ ও রেখার ধর্ম", ["transversal"]), ("Triangles", "ত্রিভুজ", ["angles", "exterior"]),
            ("Quadrilateral", "চতুর্ভুজ", ["quad_angle"]), ("Polygons", "বহুভুজ", ["polygon_angle"]), ("The circle", "বৃত্ত", ["circle_basic"]),
            ("Symmetry", "প্রতিসাম্য", ["symmetry"]), ("Recognition of solids", "ঘনবস্তু চেনা", ["solid_faces"]),
            ("Perimeter and area of plane figures", "সমতল চিত্রের পরিসীমা ও ক্ষেত্রফল", ["rect"]), ("Data handling", "তথ্য পরিচালনা", ["pictograph"]),
            ("Mean and median", "গড় ও মধ্যমা", ["average", "median"])],
        7: [("Integers", "অখণ্ড সংখ্যা", ["integers"]), ("Rational numbers", "মূলদ সংখ্যা", ["frac_unlike", "frac_compare"]),
            ("Fractions", "ভগ্নাংশ", ["frac_mul"]), ("Decimal fractions", "দশমিক ভগ্নাংশ", ["dec_mul"]),
            ("Exponents", "সূচক", ["power"]), ("Set concepts", "সেটের ধারণা", ["sets"]),
            ("Ratio and proportion", "অনুপাত ও সমানুপাত", ["ratio_share", "proportion4"]), ("Unitary method (including time and work)", "ঐকিক নিয়ম (সময় ও কার্য সহ)", ["unitary", "time_work"]),
            ("Percent and percentage", "শতকরা", ["percent_of"]), ("Profit, loss and discount", "লাভ, ক্ষতি ও ছাড়", ["profit_loss", "discount"]),
            ("Simple interest", "সরল সুদ", ["simple_interest"]), ("Speed, distance and time", "গতি, দূরত্ব ও সময়", ["speed"]),
            ("Fundamental concepts (algebra)", "বীজগণিতের মৌলিক ধারণা", ["alg_eval"]), ("Simple linear equations", "সরল রৈখিক সমীকরণ", ["lin_eq"]),
            ("Inequalities", "অসমতা", ["inequation"]), ("Lines and angles", "রেখা ও কোণ", ["angles", "transversal"]),
            ("Triangles", "ত্রিভুজ", ["angles", "exterior"]), ("Pythagoras theorem", "পিথাগোরাসের উপপাদ্য", ["pythagoras"]),
            ("Symmetry", "প্রতিসাম্য", ["symmetry"]), ("Recognition of solids", "ঘনবস্তু চেনা", ["solid_faces"]),
            ("Congruency: congruent triangles", "সর্বসমতা: সর্বসম ত্রিভুজ", ["congruence"]), ("Constructions", "অঙ্কন", []),
            ("Mensuration", "পরিমিতি", ["rect", "circle"]), ("Data handling", "তথ্য পরিচালনা", ["average", "median", "mode"]),
            ("Probability", "সম্ভাবনা", ["probability"])],
        8: [("Rational numbers", "মূলদ সংখ্যা", ["frac_unlike"]), ("Exponents", "সূচক", ["power"]),
            ("Squares and square roots", "বর্গ ও বর্গমূল", ["square_root"]), ("Cubes and cube roots", "ঘন ও ঘনমূল", ["cube_root"]),
            ("Playing with numbers", "সংখ্যার খেলা", ["divisibility"]), ("Sets", "সেট", ["sets"]), ("Percent and percentage", "শতকরা", ["percent_of"]),
            ("Profit, loss and discount", "লাভ, ক্ষতি ও ছাড়", ["profit_loss", "discount"]), ("Interest", "সুদ", ["simple_interest", "compound_interest"]),
            ("Direct and inverse variations", "সরল ও ব্যস্ত ভেদ", ["variation", "time_work"]), ("Algebraic expressions", "বীজগাণিতিক রাশি", ["alg_eval", "poly_mul"]),
            ("Identities", "অভেদ", ["identity"]), ("Factorisation", "উৎপাদকে বিশ্লেষণ", ["factorise"]),
            ("Linear equations in one variable", "একচলবিশিষ্ট রৈখিক সমীকরণ", ["lin_eq_neg"]), ("Linear inequations", "রৈখিক অসমীকরণ", ["inequation"]),
            ("Understanding shapes", "আকার বোঝা", ["polygon_angle", "quad_angle"]), ("Special types of quadrilaterals", "বিশেষ চতুর্ভুজ", ["parallelogram"]),
            ("Constructions", "অঙ্কন", []), ("Representing 3-D in 2-D", "ত্রিমাত্রিক বস্তুকে দ্বিমাত্রায়", ["solid_faces"]),
            ("Symmetry", "প্রতিসাম্য", ["symmetry"]), ("Circles", "বৃত্ত", ["circle"]),
            ("Area of a trapezium and a polygon", "ট্রাপিজিয়াম ও বহুভুজের ক্ষেত্রফল", ["trapezium"]),
            ("Surface area, volume and capacity", "পৃষ্ঠতল, আয়তন ও ধারকত্ব", ["cuboid", "cuboid_more", "solid"]),
            ("Data handling", "তথ্য পরিচালনা", ["pie_chart", "average", "median"]), ("Probability", "সম্ভাবনা", ["probability"])],
        9: [("Rational and irrational numbers", "মূলদ ও অমূলদ সংখ্যা", ["irrational", "surd"]),
            ("Compound interest (without formula)", "চক্রবৃদ্ধি সুদ (সূত্র ছাড়া)", ["compound_interest"]),
            ("Compound interest (using formula)", "চক্রবৃদ্ধি সুদ (সূত্র ব্যবহার করে)", ["compound_interest"]),
            ("Expansions", "বিস্তার", ["identity"]), ("Factorisation", "উৎপাদকে বিশ্লেষণ", ["factorise"]),
            ("Simultaneous linear equations", "রৈখিক সহসমীকরণ", ["simul"]), ("Indices (exponents)", "সূচক", ["power"]), ("Logarithms", "লগারিদম", ["log"]),
            ("Triangles (congruency)", "ত্রিভুজ (সর্বসমতা)", ["congruence"]), ("Isosceles triangles", "সমদ্বিবাহু ত্রিভুজ", ["angles"]),
            ("Inequalities", "অসমতা", ["side_angle"]), ("Mid-point and its converse; intercept theorem", "মধ্যবিন্দু উপপাদ্য ও তার বিপরীত; ছেদিতাংশ উপপাদ্য", ["midpoint_thm"]),
            ("Pythagoras theorem", "পিথাগোরাসের উপপাদ্য", ["pythagoras"]), ("Rectilinear figures", "সরলরৈখিক চিত্র", ["polygon_angle", "parallelogram"]),
            ("Construction of polygons", "বহুভুজ অঙ্কন", []), ("Area theorems", "ক্ষেত্রফল সংক্রান্ত উপপাদ্য", ["parallelogram"]),
            ("Circle", "বৃত্ত", ["circle_basic", "tangent"]), ("Statistics", "রাশিবিজ্ঞান", ["average", "mode"]), ("Mean and median", "গড় ও মধ্যমা", ["average", "median"]),
            ("Area and perimeter of plane figures", "সমতল চিত্রের পরিসীমা ও ক্ষেত্রফল", ["heron", "circle", "trapezium"]),
            ("Solids: surface area and volume of 3-D solids", "ঘনবস্তু: পৃষ্ঠতল ও আয়তন", ["cuboid", "cuboid_more"]),
            ("Trigonometrical ratios", "ত্রিকোণমিতিক অনুপাত", ["trig_value"]), ("Trigonometrical ratios of standard angles", "আদর্শ কোণের ত্রিকোণমিতিক অনুপাত", ["trig_value", "trig_eval"]),
            ("Solution of right triangles", "সমকোণী ত্রিভুজের সমাধান", ["height_distance", "pythagoras"]),
            ("Complementary angles", "পূরক কোণ", ["trig_comp"]), ("Co-ordinate geometry", "স্থানাঙ্ক জ্যামিতি", ["quadrant"]),
            ("Graphical solution", "লেখচিত্রের সাহায্যে সমাধান", ["simul"]), ("Distance formula", "দূরত্বের সূত্র", ["distance"])],
        10: [("Goods and Services Tax (GST)", "পণ্য ও পরিষেবা কর (GST)", ["gst"]), ("Banking (recurring deposit)", "ব্যাংকিং (রেকারিং ডিপোজিট)", ["rd"]),
             ("Shares and dividends", "শেয়ার ও লভ্যাংশ", ["shares"]), ("Linear inequations", "রৈখিক অসমীকরণ", ["inequation"]),
             ("Quadratic equations", "দ্বিঘাত সমীকরণ", ["quadratic"]), ("Solving problems (based on quadratic equations)", "দ্বিঘাত সমীকরণ-ভিত্তিক সমস্যা", ["quadratic"]),
             ("Ratio and proportion", "অনুপাত ও সমানুপাত", ["ratio_share", "proportion4", "mean_prop"]),
             ("Remainder and factor theorems", "ভাগশেষ ও উৎপাদক উপপাদ্য", ["poly_remainder"]), ("Matrices", "ম্যাট্রিক্স", ["matrix"]),
             ("Arithmetic progression", "সমান্তর প্রগতি", ["ap"]), ("Geometric progression", "গুণোত্তর প্রগতি", ["gp"]),
             ("Reflection", "প্রতিফলন", ["reflection"]), ("Section and mid-point formula", "বিভাজন ও মধ্যবিন্দু সূত্র", ["section", "midpoint"]),
             ("Equation of a line", "সরলরেখার সমীকরণ", ["slope"]), ("Similarity", "সদৃশতা", ["similarity"]), ("Loci", "সঞ্চারপথ", []),
             ("Circles", "বৃত্ত", ["circle_angle"]), ("Tangents and intersecting chords", "স্পর্শক ও ছেদী জ্যা", ["tangent"]),
             ("Constructions (circles)", "অঙ্কন (বৃত্ত)", []), ("Cylinder, cone and sphere", "চোঙ, শঙ্কু ও গোলক", ["solid"]),
             ("Trigonometrical identities", "ত্রিকোণমিতিক অভেদ", ["trig_identity", "trig_comp"]), ("Heights and distances", "উচ্চতা ও দূরত্ব", ["height_distance"]),
             ("Graphical representation (histograms and ogives)", "লেখচিত্র (হিস্টোগ্রাম ও ওজাইভ)", ["median"]),
             ("Measures of central tendency", "কেন্দ্রীয় প্রবণতার পরিমাপ", ["average", "median", "mode"]), ("Probability", "সম্ভাবনা", ["probability"])],
    },
}

SOURCES = [
    ("NCERT Joyful Mathematics 1-2, Maths Mela 3-5, Ganita Prakash 6-8 (chapter lists)", "https://www.teachoo.com/subjects/cbse-maths/class-8"),
    ("NCERT Ganita Manjari Class 9 (2026-27) chapters", "https://www.esaral.com/ncert-solutions/ncert-solutions-class-9-maths/"),
    ("CBSE Class 10 Maths syllabus 2026-27", "https://school.careers360.com/boards/cbse/cbse-class-10-maths-syllabus-2026-27"),
    ("WBBSE Ganitprabha 6-8 chapter lists", "https://www.embibe.com/books/West-Bengal-Board-Ganitprabha-%28MATHEMATICS-TEXT-BOOK%29-Class-8/607708b9af538c188978ea60"),
    ("WBBSE Class 9 syllabus", "https://cdn1.byjus.com/wp-content/uploads/2019/06/West-Bengal-Board-Class-9-Mathematics-Syllabus.pdf"),
    ("WBBSE Class 10 (Madhyamik) syllabus", "https://www.pw.live/wbbse/exams/wbbse-class-10-maths-syllabus"),
    ("CISCE ICSE Class 7 & 8 syllabus", "https://www.shaalaa.com/syllabus/cisce-icse-class-8-mathematics_8597"),
    ("CISCE ICSE Class 9 syllabus 2026-27", "https://oswalpublishers.com/syllabus/icse-class-9/mathematics/"),
    ("CISCE ICSE Class 10 syllabus 2026-27", "https://www.educart.co/icse-and-isc/icse-syllabus-class-10-mathematics"),
]


TOPIC_ICONS = {
    "Number": "🔢", "Numer": "🔢", "Large": "🔢", "Addition": "➕", "Subtraction": "➖", "Multipl": "✖️", "Division": "➗",
    "Four": "🧮", "Shape": "🔺", "Pattern": "🔁", "Money": "💰", "Time": "⏰", "Measure": "📏", "Roman": "🏛️",
    "Fraction": "🍕", "Decimal": "🔟", "Perimeter": "📐", "Area": "📐", "Volume": "📦", "Factor": "🧩", "HCF": "🧩",
    "Prime": "🧩", "Percent": "💯", "Profit": "💹", "Average": "📊", "Statistic": "📊", "Data": "📊", "Unitary": "🛒",
    "Integer": "±", "Ratio": "⚖️", "Angle": "📐", "Lines": "📐", "Algebra": "🔤", "Expan": "🔤", "Polynom": "🔤",
    "Remainder": "🔤", "Square": "⬛", "Cube": "🧊", "Triangle": "🔺", "Pythag": "🔺", "equation": "✏️", "Equation": "✏️",
    "Real": "♾️", "Rational": "♾️", "Surd": "√", "Indic": "ⁿ", "Expon": "ⁿ", "Coordinate": "📍", "Log": "📈",
    "interest": "🏦", "Interest": "🏦", "Banking": "🏦", "Partnership": "🤝", "Variation": "🔀", "proportion": "🔀",
    "Trig": "📐", "Solid": "🧊", "Surface": "🧊", "Mensuration": "🧊", "Circle": "⭕", "Probability": "🎲", "Sets": "🔵",
    "GST": "🧾", "Shares": "📈", "Matri": "🔢", "Arithmetic": "🪜", "Speed": "🚌", "Even": "⚖️", "Comparing": "💹",
}


def topic_icon(name):
    for k, v in TOPIC_ICONS.items():
        if k in name:
            return v
    return "📘"


def topics_for(board, cls):
    """[(name_en, name_bn, skills)] for one board and class, in textbook order."""
    return CURRICULUM[board][cls]


def make_question(skills, kind="mixed"):
    """A fresh question from one of the topic's skills.
    kind: 'mcq', 'int' or 'mixed'. Returns the question with 'type' set to 'mcq' or 'int'."""
    pool = [s for s in skills if s in INT_SKILLS] if kind == "int" else skills
    for _ in range(40):
        q = SKILLS[random.choice(pool or skills)]()
        whole = isinstance(q["ans"], int)
        if kind == "int" and not whole:
            continue
        if kind == "int" or (kind == "mixed" and whole and random.random() < .5):
            q["type"] = "int"
        else:
            q["type"] = "mcq"
            q["options"] = options_for(q)
        return q
    q["type"] = "mcq"
    q["options"] = options_for(q)
    return q


# Skills that can give whole-number answers (so the topic can be practised as integer-type)
INT_SKILLS = {k for k, f in SKILLS.items() if any(isinstance(f()["ans"], int) for _ in range(30))}


def topic_types(skills):
    """('MCQ', 'Integer') or ('MCQ',) for a topic."""
    if not skills:
        return ()
    return ("mcq", "int") if any(s in INT_SKILLS for s in skills) else ("mcq",)
