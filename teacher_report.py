"""
MistakeMate - Teacher dashboard for "Practice by Class".

app.py calls   render(cp_rows, lang, fmt_time)   on the Teacher page.
cp_rows come from cp_report() in app.py: one row per student + board + class + chapter.

Also builds the Excel (.xlsx) class-wise report with Python's own zipfile,
so no extra package is needed (requirements.txt stays the same).
"""

import html
import io
import zipfile
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

import streamlit as st

from question_bank import BOARDS
from class_practice import icon

S = {
    "en": {
        "title": "Practice by Class · Class-wise report",
        "sub": "Every student who practised by board, class and chapter - scores, weak chapters and wrong answers.",
        "download": "Download Excel report", "empty": "No Practice by Class sets yet. Students must type their name and keep memory ON.",
        "k_students": "Students", "k_sets": "Sets completed", "k_answered": "Questions answered", "k_acc": "Average accuracy",
        "k_weak": "Needs most help", "f_board": "Board", "f_class": "Class", "f_search": "Search student", "all": "All",
        "tab_class": "Class-wise students", "tab_chapter": "Chapter performance", "tab_wrong": "Wrong answers",
        "tab_top": "Top performers", "student": "Student", "chapters": "Chapters", "sets": "Sets", "score": "Correct",
        "acc": "Accuracy", "weak": "Weakest chapter", "last": "Last active", "status": "Status", "class": "Class",
        "students": "students", "student_1": "student", "avg": "avg", "no_weak": "None 🎉", "chapter": "Chapter", "wrong": "Wrong answers", "board": "Board",
        "s_great": "Excellent", "s_ok": "On track", "s_help": "Needs help", "s_new": "Started",
        "no_rows": "No students match these filters.", "no_wrong": "No wrong answers saved for these students. 🎉",
        "x_summary": "Summary", "x_students": "Class-wise students", "x_chapters": "Chapters", "x_wrong": "Wrong answers",
        "x_title": "MistakeMate - Practice by Class report", "x_made": "Made on",
        "rank": "Rank", "attention": "⚠️ Needs attention first",
    },
    "bn": {
        "title": "শ্রেণি অনুযায়ী অনুশীলন · শ্রেণিভিত্তিক রিপোর্ট",
        "sub": "বোর্ড, শ্রেণি ও অধ্যায় ধরে যারা অনুশীলন করেছে - স্কোর, দুর্বল অধ্যায় আর ভুল উত্তর।",
        "download": "এক্সেল রিপোর্ট ডাউনলোড", "empty": "এখনও কোনো সেট নেই। ছাত্রছাত্রীদের নাম লিখতে হবে এবং মেমরি চালু রাখতে হবে।",
        "k_students": "ছাত্রছাত্রী", "k_sets": "সম্পূর্ণ সেট", "k_answered": "উত্তর দেওয়া প্রশ্ন", "k_acc": "গড় নির্ভুলতা",
        "k_weak": "সবচেয়ে বেশি সাহায্য দরকার", "f_board": "বোর্ড", "f_class": "শ্রেণি", "f_search": "ছাত্র/ছাত্রী খোঁজো", "all": "সব",
        "tab_class": "শ্রেণিভিত্তিক তালিকা", "tab_chapter": "অধ্যায়ভিত্তিক ফল", "tab_wrong": "ভুল উত্তর",
        "tab_top": "সেরা ছাত্রছাত্রী", "student": "ছাত্র/ছাত্রী", "chapters": "অধ্যায়", "sets": "সেট", "score": "ঠিক",
        "acc": "নির্ভুলতা", "weak": "দুর্বল অধ্যায়", "last": "শেষ অনুশীলন", "status": "অবস্থা", "class": "শ্রেণি",
        "students": "জন", "student_1": "জন", "avg": "গড়", "no_weak": "নেই 🎉", "chapter": "অধ্যায়", "wrong": "ভুল উত্তর", "board": "বোর্ড",
        "s_great": "অসাধারণ", "s_ok": "ঠিক পথে", "s_help": "সাহায্য দরকার", "s_new": "শুরু করেছে",
        "no_rows": "এই ফিল্টারে কেউ নেই।", "no_wrong": "এদের কোনো ভুল উত্তর নেই। 🎉",
        "x_summary": "সারাংশ", "x_students": "শ্রেণিভিত্তিক তালিকা", "x_chapters": "অধ্যায়", "x_wrong": "ভুল উত্তর",
        "x_title": "MistakeMate - শ্রেণি অনুযায়ী অনুশীলনের রিপোর্ট", "x_made": "তৈরির তারিখ",
        "rank": "ক্রম", "attention": "⚠️ আগে নজর দাও",
    },
}

CSS = """<style>
.tr-hero {background: white; color: #101828; border-radius: 16px; border: 1px solid #e6e8f2; border-left: 5px solid #4f46e5;
          padding: 16px 20px; margin: 8px 0 14px 0; box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 4px 12px rgba(16,24,40,.05);
          position: relative; overflow: hidden;}
.tr-hero:after {content: ""; position: absolute; right: 18px; top: 6px; font-size: 4.2rem; opacity: .18;}
.tr-hero h3 {color: #101828 !important; margin: 0; font-size: 1.35rem; font-weight: 800; padding: 0;}
.tr-hero p {margin: 4px 0 0 0; color: #475467; font-size: .92rem;}
.tr-kpis {display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 4px 0 14px 0;}
.tr-kpi {background: white; border-radius: 16px; padding: 14px 16px; box-shadow: 0 4px 14px rgba(30, 27, 75, .07);
         border-left: 5px solid var(--c); font-family: 'Poppins', sans-serif;}
.tr-kpi .ic {font-size: 1.2rem;} .tr-kpi .l {font-size: .7rem; color: #6b7280; font-weight: 700; text-transform: uppercase; letter-spacing: .5px;}
.tr-kpi .v {font-size: 1.65rem; font-weight: 800; color: #1e1b4b; line-height: 1.2;} .tr-kpi .v.sm {font-size: .95rem; padding-top: 6px; line-height: 1.3;}
.tr-group {display: flex; align-items: center; gap: 10px; margin: 16px 0 6px 0; font-family: 'Poppins', sans-serif;}
.tr-group .badge {background: var(--c); color: white; border-radius: 12px; padding: 6px 12px; font-weight: 800; font-size: .9rem;}
.tr-group .meta {color: #4b5563; font-size: .85rem; font-weight: 600;}
.tr-wrap {background: white; border-radius: 16px; overflow-x: auto; box-shadow: 0 4px 14px rgba(30, 27, 75, .07); margin-bottom: 8px;}
table.tr-t {border-collapse: collapse; width: 100%; font-family: 'Poppins', sans-serif; font-size: .84rem;}
.tr-t th {background: #f5f3ff; color: #4338ca; text-align: left; padding: 10px 12px; font-size: .72rem; text-transform: uppercase;
          letter-spacing: .5px; border-bottom: 2px solid #e0e7ff; white-space: nowrap;}
.tr-t td {padding: 10px 12px; border-bottom: 1px solid #f1f5f9; color: #1e1b4b; vertical-align: middle;}
.tr-t tr:hover td {background: #fafaff;}
.tr-who {display: flex; align-items: center; gap: 10px; font-weight: 700; white-space: nowrap;}
.tr-av {width: 32px; height: 32px; border-radius: 50%; background: var(--c); color: white; display: flex; align-items: center;
        justify-content: center; font-size: .75rem; font-weight: 800; flex: none;}
.tr-bar {display: flex; align-items: center; gap: 8px; min-width: 150px;}
.tr-bar .tk {flex: 1; height: 8px; background: #eef2ff; border-radius: 999px; overflow: hidden;}
.tr-bar .fl {height: 100%; border-radius: 999px; background: var(--c);}
.tr-bar b {font-size: .82rem; min-width: 38px; text-align: right;}
.tr-pill {display: inline-block; border-radius: 999px; padding: 3px 10px; font-size: .72rem; font-weight: 800; white-space: nowrap;}
.tr-pill.great {background: #dcfce7; color: #15803d;} .tr-pill.ok {background: #fef3c7; color: #92400e;}
.tr-pill.help {background: #fee2e2; color: #b91c1c;} .tr-pill.new {background: #e0e7ff; color: #4338ca;}
.tr-muted {color: #9ca3af; font-size: .78rem;}
.tr-wq {background: white; border-radius: 12px; padding: 10px 14px; margin: 6px 0; border-left: 4px solid #ef4444;
        font-family: 'Poppins', sans-serif; font-size: .86rem; color: #1e1b4b; box-shadow: 0 2px 8px rgba(30,27,75,.05);}
.tr-wq small {color: #6b7280;}
.tr-medal {font-size: 1.2rem;}
@media (max-width: 900px) {.tr-kpis {grid-template-columns: repeat(2, 1fr);}}
</style>"""


def _s(key):
    return S[st.session_state.get("lang", "en")][key]


BOARD_BY_NAME = {b["en"]: k for k, b in BOARDS.items()}


def board_label(name):
    k = BOARD_BY_NAME.get(name)
    return BOARDS[k][st.session_state.get("lang", "en")] if k else name


def board_colour(name):
    k = BOARD_BY_NAME.get(name)
    return "#4f46e5"   # one brand colour for every board (colour is kept for meaning: good / okay / needs help)


def acc_colour(p):
    return "#10b981" if p is not None and p >= 80 else "#f59e0b" if p is not None and p >= 50 else "#ef4444" if p is not None else "#a5b4fc"


def status_of(p):
    if p is None:
        return "new", _s("s_new")
    return ("great", _s("s_great")) if p >= 80 else ("ok", _s("s_ok")) if p >= 50 else ("help", _s("s_help"))


WEAK_BELOW = 60   # a chapter counts as "weak" only when accuracy there is below this (%)


def wrong_count(r):
    """Wrong answers in a chapter row: from the set scores (10 asked, 8 right -> 2), or the saved mistakes if more."""
    return max(len(r["wrong_qs"]), r["answered"] - r["right"])


def is_weak(c):
    return c["acc"] is not None and c["acc"] < WEAK_BELOW


def initials(name):
    name = name.split(" (MM-")[0]
    return "".join(w[0] for w in name.split()[:2]).upper() or "?"


def students_by_class(cp_rows):
    """Group chapter rows into one row per student + board + class."""
    out = {}
    for r in cp_rows:
        key = (r["board"], str(r["cls"]), r["name"].lower())
        s = out.setdefault(key, {"name": r["name"], "board": r["board"], "cls": str(r["cls"]), "chapters": [],
                                 "sets": 0, "right": 0, "answered": 0, "wrong": 0, "last": ""})
        s["chapters"].append(r)
        s["sets"] += r["sets"]
        s["right"] += r["right"]
        s["answered"] += r["answered"]
        s["wrong"] += wrong_count(r)
        s["last"] = max(s["last"], r["last"])
    for s in out.values():
        s["acc"] = round(100 * s["right"] / s["answered"]) if s["answered"] else None
        # weakest chapter = the lowest score, and only if the student really struggled there (below WEAK_BELOW %)
        weak = [c for c in s["chapters"] if is_weak(c)]
        s["weak"] = min(weak, key=lambda c: (c["acc"], -wrong_count(c)))["topic"] if weak else _s("no_weak")
    return sorted(out.values(), key=lambda s: (s["board"], int(s["cls"]) if s["cls"].isdigit() else 0,
                                               -(s["acc"] if s["acc"] is not None else -1), s["name"].lower()))


def chapters_summary(cp_rows):
    out = {}
    for r in cp_rows:
        key = (r["board"], str(r["cls"]), r["topic"])
        c = out.setdefault(key, {"board": r["board"], "cls": str(r["cls"]), "topic": r["topic"], "students": set(),
                                 "sets": 0, "right": 0, "answered": 0, "wrong": 0})
        c["students"].add(r["name"].lower())
        c["sets"] += r["sets"]
        c["right"] += r["right"]
        c["answered"] += r["answered"]
        c["wrong"] += wrong_count(r)
    for c in out.values():
        c["acc"] = round(100 * c["right"] / c["answered"]) if c["answered"] else None
        c["n"] = len(c["students"])
    return sorted(out.values(), key=lambda c: (c["acc"] if c["acc"] is not None else 101, -c["wrong"]))


# ---------------------------------------------------------------------------
# HTML pieces
# ---------------------------------------------------------------------------
def bar(p):
    if p is None:
        return '<span class="tr-muted">-</span>'
    return (f'<div class="tr-bar" style="--c:{acc_colour(p)}"><div class="tk"><div class="fl" style="width:{max(p, 3)}%">'
            f'</div></div><b>{p}%</b></div>')


def pill(p):
    cls, label = status_of(p)
    return f'<span class="tr-pill {cls}">{label}</span>'


def table(head, rows):
    return (f'<div class="tr-wrap"><table class="tr-t"><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def kpis(items):
    return '<div class="tr-kpis">' + "".join(
        f'<div class="tr-kpi" style="--c:{c}"><div class="ic">{ic}</div><div class="l">{html.escape(l)}</div>'
        f'<div class="v{" sm" if len(str(v)) > 8 else ""}">{html.escape(str(v))}</div></div>' for ic, l, v, c in items) + "</div>"


# ---------------------------------------------------------------------------
# Excel (.xlsx) without extra packages
# ---------------------------------------------------------------------------
def _col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _sheet_xml(rows, widths, header_row=1):
    """rows: list of lists; cells are str, int/float, or ("pct", 0.73). Row header_row is styled as a header."""
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
           f'<sheetViews><sheetView workbookViewId="0"><pane ySplit="{header_row}" topLeftCell="A{header_row + 1}" '
           'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>']
    out += [f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths, 1)]
    out.append("</cols><sheetData>")
    for ri, row in enumerate(rows, 1):
        out.append(f'<row r="{ri}">')
        for ci, v in enumerate(row, 1):
            ref = f"{_col(ci)}{ri}"
            style = 1 if ri == header_row else 3 if ri < header_row else 0
            if isinstance(v, tuple) and v[0] == "pct":
                out.append(f'<c r="{ref}" s="2"><v>{v[1]}</v></c>')
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append(f'<c r="{ref}" s="{style}"><v>{v}</v></c>')
            elif v not in (None, ""):
                out.append(f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>')
        out.append("</row>")
    out.append("</sheetData>")
    if len(rows) > header_row:
        out.append(f'<autoFilter ref="A{header_row}:{_col(len(rows[header_row - 1]))}{len(rows)}"/>')
    out.append("</worksheet>")
    return "".join(out)


def build_xlsx(sheets):
    """sheets: [(name, rows, widths, header_row)] -> .xlsx bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-'
                             f'officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(sheets) + 1)) + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{escape(n[:31])}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, *_) in enumerate(sheets, 1))
                   + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                             f'relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
                   + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                     f'relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<fonts count="3"><font><sz val="11"/><name val="Calibri"/></font>'
                   '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
                   '<font><b/><sz val="14"/><color rgb="FF1E1B4B"/><name val="Calibri"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
                   '<fill><patternFill patternType="solid"><fgColor rgb="FF4338CA"/><bgColor indexed="64"/></patternFill></fill></fills>'
                   '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
                   '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                   '<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
                   '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
                   '<xf numFmtId="9" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
                   '<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
                   '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
                   '</styleSheet>')
        for i, (_, rows, widths, header_row) in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", _sheet_xml(rows, widths, header_row))
    return buf.getvalue()


def excel_report(cp_rows, fmt_time):
    pct = lambda p: ("pct", round(p / 100, 4)) if p is not None else "-"
    studs, chaps = students_by_class(cp_rows), chapters_summary(cp_rows)
    made = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p")
    # Summary: one line per board + class
    groups = {}
    for s in studs:
        g = groups.setdefault((s["board"], s["cls"]), {"n": 0, "sets": 0, "right": 0, "answered": 0, "wrong": 0})
        g["n"] += 1
        g["sets"] += s["sets"]
        g["right"] += s["right"]
        g["answered"] += s["answered"]
        g["wrong"] += s["wrong"]
    summary = [[_s("x_title")], [f'{_s("x_made")}: {made}'], [],
               [_s("board"), _s("class"), _s("k_students"), _s("k_sets"), _s("k_answered"), _s("score"), _s("acc"), _s("wrong")]]
    for (b, c), g in groups.items():
        summary.append([b, int(c) if c.isdigit() else c, g["n"], g["sets"], g["answered"], g["right"],
                        pct(round(100 * g["right"] / g["answered"]) if g["answered"] else None), g["wrong"]])
    students = [[_s("board"), _s("class"), _s("student"), _s("chapters"), _s("sets"), _s("score"), _s("k_answered"),
                 _s("acc"), _s("status"), _s("weak"), _s("wrong"), _s("last")]]
    for s in studs:
        students.append([s["board"], int(s["cls"]) if s["cls"].isdigit() else s["cls"], s["name"], len(s["chapters"]), s["sets"],
                         s["right"], s["answered"], pct(s["acc"]), status_of(s["acc"])[1], s["weak"], s["wrong"], fmt_time(s["last"])])
    chapters = [[_s("board"), _s("class"), _s("chapter"), _s("k_students"), _s("sets"), _s("score"), _s("k_answered"), _s("acc"), _s("wrong")]]
    for c in chaps:
        chapters.append([c["board"], int(c["cls"]) if c["cls"].isdigit() else c["cls"], c["topic"], c["n"], c["sets"], c["right"],
                         c["answered"], pct(c["acc"]), c["wrong"]])
    wrong = [[_s("board"), _s("class"), _s("student"), _s("chapter"), _s("wrong")]]
    for r in cp_rows:
        for q in r["wrong_qs"]:
            wrong.append([r["board"], int(r["cls"]) if str(r["cls"]).isdigit() else r["cls"], r["name"], r["topic"], q])
    return build_xlsx([
        (_s("x_summary"), summary, [22, 8, 11, 14, 18, 10, 11, 14], 4),
        (_s("x_students"), students, [20, 8, 20, 10, 8, 9, 18, 11, 13, 34, 14, 22], 1),
        (_s("x_chapters"), chapters, [20, 8, 40, 10, 8, 9, 18, 11, 14], 1),
        (_s("x_wrong"), wrong, [20, 8, 20, 36, 90], 1),
    ])


# ---------------------------------------------------------------------------
# The dashboard
# ---------------------------------------------------------------------------
def render(cp_rows, lang="en", fmt_time=str):
    st.session_state.lang = lang
    st.markdown(CSS, unsafe_allow_html=True)
    # one name per board, even if an older note saved the short key ("wb" -> "West Bengal Board")
    cp_rows = [dict(r, board=BOARDS[r["board"]]["en"]) if r["board"] in BOARDS else r for r in cp_rows]
    c_head, c_dl = st.columns([3, 1], vertical_alignment="center")
    c_head.markdown(f'<div class="tr-hero"><h3>{_s("title")}</h3><p>{_s("sub")}</p></div>', unsafe_allow_html=True)
    if not cp_rows:
        st.info(_s("empty"))
        return
    c_dl.download_button(_s("download"), excel_report(cp_rows, fmt_time), type="primary", width="stretch",
                         file_name=f"mistakemate_classwise_report_{datetime.now():%Y-%m-%d}.xlsx",
                         mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="tr_xlsx")

    # Filters
    boards = sorted({r["board"] for r in cp_rows})
    f1, f2, f3 = st.columns([2, 1, 2])
    fb = f1.selectbox(_s("f_board"), [_s("all")] + boards, key="tr_board",
                      format_func=lambda b: b if b == _s("all") else board_label(b))
    classes = sorted({str(r["cls"]) for r in cp_rows if fb == _s("all") or r["board"] == fb},
                     key=lambda c: int(c) if c.isdigit() else 0)
    fc = f2.selectbox(_s("f_class"), [_s("all")] + classes, key="tr_class")
    q = f3.text_input(_s("f_search"), key="tr_search", placeholder="🔍").strip().lower()
    rows = [r for r in cp_rows if (fb == _s("all") or r["board"] == fb) and (fc == _s("all") or str(r["cls"]) == fc)
            and (not q or q in r["name"].lower())]
    if not rows:
        st.warning(_s("no_rows"))
        return

    studs, chaps = students_by_class(rows), chapters_summary(rows)
    right, answered = sum(r["right"] for r in rows), sum(r["answered"] for r in rows)
    avg = round(100 * right / answered) if answered else None
    weak = next((c for c in chaps if is_weak(c)), None)
    st.markdown(kpis([
        (icon("users", 22, "#4f46e5"), _s("k_students"), len({s["name"].lower() for s in studs}), "#4f46e5"),
        (icon("check", 22, "#4f46e5"), _s("k_sets"), sum(r["sets"] for r in rows), "#4f46e5"),
        (icon("file", 22, "#4f46e5"), _s("k_answered"), answered, "#4f46e5"),
        (icon("target", 22, acc_colour(avg)), _s("k_acc"), f"{avg}%" if avg is not None else "-", acc_colour(avg)),
        (icon("alert", 22, "#ef4444" if weak else "#10b981"), _s("k_weak"), weak["topic"] if weak else _s("no_weak"), "#ef4444" if weak else "#10b981"),
    ]), unsafe_allow_html=True)

    t1, t2, t3, t4 = st.tabs([_s("tab_class"), _s("tab_chapter"), _s("tab_top"), _s("tab_wrong")])
    with t1:   # class-wise student list
        groups = {}
        for s in studs:
            groups.setdefault((s["board"], s["cls"]), []).append(s)
        for (b, c), members in groups.items():
            g_right, g_ans = sum(m["right"] for m in members), sum(m["answered"] for m in members)
            g_avg = round(100 * g_right / g_ans) if g_ans else None
            st.markdown(f'<div class="tr-group" style="--c:{board_colour(b)}"><span class="badge">{board_label(b)} · '
                        f'{_s("class")} {html.escape(c)}</span><span class="meta">{len(members)} {_s("student_1") if len(members) == 1 else _s("students")} · '
                        f'{_s("avg")} {f"{g_avg}%" if g_avg is not None else "-"}</span></div>', unsafe_allow_html=True)
            body = []
            for m in members:
                body.append(
                    f'<tr><td><div class="tr-who"><span class="tr-av" style="--c:{board_colour(b)}">{html.escape(initials(m["name"]))}'
                    f'</span>{html.escape(m["name"])}</div></td><td>{len(m["chapters"])}</td><td>{m["sets"]}</td>'
                    f'<td>{m["right"]}/{m["answered"]}</td><td>{bar(m["acc"])}</td><td>{pill(m["acc"])}</td>'
                    f'<td>{html.escape(m["weak"])}</td><td>{m["wrong"]}</td><td class="tr-muted">{html.escape(fmt_time(m["last"]))}</td></tr>')
            st.markdown(table([_s("student"), _s("chapters"), _s("sets"), _s("score"), _s("acc"), _s("status"), _s("weak"),
                               _s("wrong"), _s("last")], body), unsafe_allow_html=True)
    with t2:   # chapter performance, weakest first
        st.caption(_s("attention"))
        body = [f'<tr><td><b>{html.escape(c["topic"])}</b></td><td>{board_label(c["board"])}</td><td>{html.escape(c["cls"])}</td>'
                f'<td>{c["n"]}</td><td>{c["sets"]}</td><td>{bar(c["acc"])}</td><td>{c["wrong"]}</td></tr>' for c in chaps]
        st.markdown(table([_s("chapter"), _s("board"), _s("class"), _s("k_students"), _s("sets"), _s("acc"), _s("wrong")], body),
                    unsafe_allow_html=True)
    with t3:   # top performers
        ranked = sorted([s for s in studs if s["acc"] is not None], key=lambda s: (-s["acc"], -s["answered"]))[:10]
        medals = ["🥇", "🥈", "🥉"]
        body = [f'<tr><td><span class="tr-medal">{medals[i] if i < 3 else i + 1}</span></td>'
                f'<td><div class="tr-who"><span class="tr-av" style="--c:{board_colour(s["board"])}">{html.escape(initials(s["name"]))}'
                f'</span>{html.escape(s["name"])}</div></td><td>{board_label(s["board"])} · {_s("class")} {html.escape(s["cls"])}</td>'
                f'<td>{s["answered"]}</td><td>{bar(s["acc"])}</td></tr>' for i, s in enumerate(ranked)]
        st.markdown(table([_s("rank"), _s("student"), _s("class"), _s("k_answered"), _s("acc")], body), unsafe_allow_html=True)
    with t4:   # wrong answers by student
        any_wrong = False
        for s in studs:
            qs = [(c["topic"], w) for c in s["chapters"] for w in c["wrong_qs"]]
            if not qs:
                continue
            any_wrong = True
            with st.expander(f"{s['name']} · {board_label(s['board'])} · {_s('class')} {s['cls']} ({len(qs)})"):
                st.markdown("".join(f'<div class="tr-wq"><small>📖 {html.escape(tp)}</small><br>{html.escape(w)}</div>'
                                    for tp, w in qs[:20]), unsafe_allow_html=True)
        if not any_wrong:
            st.success(_s("no_wrong"))
