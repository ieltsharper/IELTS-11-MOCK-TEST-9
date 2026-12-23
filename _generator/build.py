"""Builds index.html, listening.html, reading.html and results.html from data/listening.json and data/reading.json.

Run from anywhere:  python -X utf8 -I _generator/build.py
Writing is sat in the Harper portal (Writing mock). The answer key is NOT part of this site: the portal marks it.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TITLE = "IELTS 11 | MOCK TEST 9"
TOTAL = 40
CSP = ("default-src 'self'; connect-src 'self' https://script.google.com https://script.googleusercontent.com; "
       "script-src 'self'; style-src 'self'; img-src 'self'; media-src 'self'; object-src 'none'; "
       "base-uri 'none'; form-action 'none'")


def esc(s):
    return html.escape(s, quote=True)


def rich(s):
    """Escape text, then turn **bold** into <strong>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(s))


def gap(n):
    return ('<span class="gap" id="item-q%d"><span class="qn">%d</span>'
            '<input type="text" id="q%d" data-q="%d" autocomplete="off" autocapitalize="off" '
            'autocorrect="off" spellcheck="false" maxlength="60" aria-label="Question %d"></span>') % (n, n, n, n, n)


def gap_select(n, letters):
    return ('<span class="gap" id="item-q%d"><span class="qn">%d</span>%s</span>' % (n, n, select(n, letters)))


def with_gaps(text, letters=None):
    """Put the answer boxes where the HTML fragment says [[n]]."""
    return re.sub(r"\[\[(\d+)\]\]", lambda m: gap_select(int(m.group(1)), letters) if letters else gap(int(m.group(1))), text)


def select(n, letters, label="Question"):
    opts = '<option value="">–</option>' + "".join('<option value="%s">%s</option>' % (esc(x), esc(x)) for x in letters)
    return '<select id="q%d" data-q="%d" aria-label="%s %d">%s</select>' % (n, n, label, n, opts)


def plain(s):
    return esc(html.unescape(s))


def option_list(title, options):
    rows = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (esc(k), v) for k, v in options.items())
    return '<div class="option-list">%s<dl>%s</dl></div>' % ('<p class="box-title"><strong>%s</strong></p>' % title if title else "", rows)


def figure(g):
    if not g.get("img"):
        return ""
    return '<figure class="plan-fig"><img class="plan-img" src="%s" alt="%s"></figure>' % (esc(g["img"]), plain(g.get("imgAlt", "")))


def group_open(g):
    ins = "".join("<p>%s</p>" % x for x in g.get("instr", []))
    return ('<section class="q-group" data-from="%d" data-to="%d"><h2>%s</h2><div class="instr">%s</div>'
            % (g["from"], g["to"], esc(g["head"]), ins))


def render_multi(g):
    """Choose TWO or THREE: one set of checkboxes that answers every number from a to b."""
    a, b = g["from"], g["to"]
    boxes = "".join(
        '<label class="choice"><input type="checkbox" data-multi="%d-%d" value="%s"><span><span class="opt-key">%s</span> %s</span></label>'
        % (a, b, esc(k), esc(k), v) for k, v in g["options"].items())
    nums = "".join('<span class="qn">%d</span>' % n for n in range(a, b + 1))
    anchors = "".join('<span id="item-q%d"></span>' % n for n in range(a + 1, b + 1))
    return (group_open(g) + '<div class="q mcq" id="item-q%d"><p>%s <span class="stem">%s</span></p>'
            '<div class="choices" role="group" aria-label="Questions %d to %d">%s</div>%s</div></section>'
            % (a, nums, g["prompt"], a, b, boxes, anchors))


def match_list(g, letters):
    out = ['<div class="match-list">']
    for it in g["items"]:
        n = it["n"]
        out.append('<div class="q match" id="item-q%d"><label class="match-row" for="q%d"><span class="qn">%d</span> <span class="stem">%s</span></label>'
                   '<span class="match-input">%s</span></div>' % (n, n, n, it["t"], select(n, letters)))
    out.append("</div>")
    return "".join(out)


def render_items_select(g, letters):
    box = option_list(g.get("boxTitle", ""), g["options"]) if g.get("options") else ""
    body = match_list(g, letters)
    return group_open(g) + figure(g) + (body + box if g.get("after") else box + body) + "</section>"


def render_tfng(g):
    legend = "".join("<p><strong>%s</strong> %s</p>" % (plain(a), plain(b)) for a, b in g["legend"])
    return (group_open(g) + '<div class="instr tf-legend">%s</div>' % legend
            + match_list(g, g.get("labels") or ["TRUE", "FALSE", "NOT GIVEN"]) + "</section>")


def render_mcq(g):
    out = [group_open(g)]
    if g.get("title"):
        out.append('<p class="box-title"><strong>%s</strong></p>' % g["title"])
    for it in g["items"]:
        n = it["n"]
        ch = "".join(
            '<label class="choice"><input type="radio" name="q%d" data-q="%d" value="%s"><span><span class="opt-key">%s</span> %s</span></label>'
            % (n, n, esc(k), esc(k), v) for k, v in it["options"].items())
        out.append('<div class="q mcq" id="item-q%d"><p><span class="qn">%d</span> <span class="stem">%s</span></p><div class="choices">%s</div></div>'
                   % (n, n, it["q"], ch))
    out.append("</section>")
    return "".join(out)


def render_html(g):
    """Notes, tables, flow charts, sentences, summaries, short answers and diagram labels."""
    box = option_list(g.get("boxTitle", ""), g["options"]) if g.get("options") else ""
    letters = g.get("letters") if g.get("options") else None
    body = '<div class="content">%s</div>' % with_gaps(g["html"], letters)
    return group_open(g) + figure(g) + (body + box if g.get("after") else box + body) + "</section>"


def render_group(g):
    t = g["type"]
    if t == "html":
        return render_html(g)
    if t == "multi":
        return render_multi(g)
    if t == "box":
        return render_items_select(g, list(g["options"].keys()))
    if t == "select":
        return render_items_select(g, g["letters"])
    if t == "tfng":
        return render_tfng(g)
    if t == "mcq":
        return render_mcq(g)
    raise SystemExit("unknown group type " + t)


def head(title, depth_assets="assets", annotate=False):
    extra = '<link rel="stylesheet" href="%s/ih-annotate.css">\n' % depth_assets if annotate else ""
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="robots" content="noindex, nofollow">\n<meta name="referrer" content="no-referrer">\n'
            '<meta http-equiv="Content-Security-Policy" content="%s">\n<title>%s</title>\n'
            '<link rel="stylesheet" href="%s/theme.css">\n<link rel="stylesheet" href="%s/mock.css">\n%s</head>\n'
            % (CSP, esc(title), depth_assets, depth_assets, extra))


TOPBAR = ('<header class="topbar"><div class="topbar-inner"><span class="brand"><span class="brand-mark" aria-hidden="true">IH</span>'
          '%s</span><span class="topbar-link test-badge">Test mode</span></div></header>\n')

RULES = """<ul class="rules">
<li>This is a <strong>real test</strong>. You can do it <strong>once</strong>, and you cannot go back after you submit.</li>
<li><strong>Do not leave this page</strong>: no other tab, window or app, no dictionary, no translator, no AI. If you leave, it is counted and your teacher is told. <strong>On the third time, your test is submitted automatically.</strong></li>
<li>Do not reload or close this page. You can select and highlight text in the test, and copy it into an answer box. Pasting anything that was not copied from the test does not work.</li>
<li>The test opens in <strong>full screen</strong>. Stay in full screen. If you leave full screen, press the button to go back.</li>
<li>Take the three parts in order: <strong>Listening, Reading, Writing</strong>. After the Reading test you have a <strong>short break of 2 minutes at most</strong>, then the Writing test starts (you may start earlier).</li>
<li>Your teacher gets your answers and your score. You see your Listening and Reading score and the answer key only when your teacher releases them, after the whole class has finished.</li>
</ul>"""


def build_index(lis, rea):
    return head(TITLE) + """<body class="mock-home">
""" + TOPBAR % "IELTS Harper Portal" + """<main class="container">
<h1>""" + TITLE + """</h1>
<p class="summary">Listening (about 30 minutes, 40 questions), Reading (60 minutes, 40 questions) and Writing (60 minutes, Task 1 and Task 2), taken in test mode, one after the other.</p>
<section class="q-group" id="rules-card">
<h2>Before you start</h2>
""" + RULES + """
<p class="note">Use a computer with headphones and a stable internet connection. Close every other tab and program first. You will need about 2 and a half hours in total. Sign in to the IELTS Harper Portal before you start: the Writing test is in the portal.</p>
</section>
<section class="q-group" id="name-card">
<h2>Your name</h2>
<p>Please type your name. Your teacher sees your results under this name.</p>
<form id="name-form" novalidate>
<label for="nm-input">Your full name</label>
<input id="nm-input" type="text" maxlength="40" autocomplete="name" spellcheck="false">
<p class="name-error" id="nm-error" role="alert"></p>
<button type="submit" class="btn btn-primary" id="nm-save">Save my name</button>
</form>
<p class="who" id="who" hidden></p>
</section>
<section class="q-group" id="tests-card">
<h2>Choose a test</h2>
<ul class="menu-list mock-menu">
<li><a href="listening.html" id="go-listening" class="locked-link"><span><span class="item-title">Listening</span><span class="item-note">4 parts · 40 questions · about 30 minutes · headphones needed</span></span><span class="state" id="st-listening">Not started</span></a></li>
<li><a href="reading.html" id="go-reading" class="locked-link"><span><span class="item-title">Reading</span><span class="item-note">3 passages · 40 questions · 60 minutes</span></span><span class="state" id="st-reading">Not started</span></a></li>
<li><a href="#" id="go-writing" class="locked-link"><span><span class="item-title">Writing</span><span class="item-note">Task 1 and Task 2 · 60 minutes · opens in the Harper portal after Reading</span></span><span class="state" id="st-writing">Do the Listening and Reading tests first</span></a></li>
</ul>
<p class="note" id="home-msg" role="status"></p>
</section>
<section class="q-group" id="results-card" hidden>
<h2>Your Listening and Reading results</h2>
<p>Your score and the correct answers appear here after the whole class has finished and your teacher releases them. Check back later.</p>
<a class="btn btn-primary" href="results.html" id="go-results">Check my results</a>
</section>
</main>
<script src="assets/mock.js" data-page="home"></script>
</body>
</html>
"""


def part_tabs(items, kind):
    return "".join('<button type="button" class="part-tab" data-part="%d">%s</button>' % (i + 1, esc(t)) for i, t in enumerate(items))


def nav_buttons():
    return "".join('<button type="button" class="nav-btn" data-nav="%d" aria-label="Question %d">%d</button>' % (n, n, n) for n in range(1, TOTAL + 1))


def pg_footer(kind, ranges):
    """Bottom bar: one group per passage or part. The open one shows its question chips, the others "x of n"
    and a progress segment (refresh() in mock.js fills them). Same markup as the IELTS 8 mock."""
    word = "Passage" if kind == "r" else "Part"
    groups = []
    for i, (a, b) in enumerate(ranges, 1):
        chips = "".join('<button type="button" class="nav-btn" data-nav="%d" aria-label="Question %d">%d</button>' % (n, n, n) for n in range(a, b + 1))
        groups.append(
            '<div class="pg" data-from="%d" data-to="%d"><div class="pg-seg" aria-hidden="true"><i></i></div>'
            '<div class="pg-row"><button type="button" class="part-tab pg-label" data-part="%d" aria-label="%s %d, questions %d to %d">%s %d</button>'
            '<span class="pg-count"><b>0</b> of %d</span>'
            '<div class="pg-chips" role="group" aria-label="%s %d questions, filled numbers are answered">%s</div></div></div>'
            % (a, b, i, word, i, a, b, word, i, b - a + 1, word, i, chips))
    return ('<footer class="progress-bar pg-bar" aria-label="%ss and progress">%s</footer>\n' % (word + "s", "".join(groups)))


GATE = """<div class="name-overlay" id="gate" role="dialog" aria-modal="true" aria-labelledby="gate-title">
<div class="name-box">
<h2 id="gate-title">%s</h2>
<p class="who-line" id="gate-who"></p>
%s
%s
<p class="name-error" id="gate-error" role="alert"></p>
<div class="name-actions"><button type="button" class="btn btn-primary" id="gate-start">%s</button><a class="btn" href="index.html" id="gate-back">Back</a></div>
</div>
</div>
"""

FOOT = """<div class="name-overlay" id="modal" hidden role="alertdialog" aria-modal="true" aria-labelledby="modal-title">
<div class="name-box"><h2 id="modal-title"></h2><p id="modal-text"></p><div class="name-actions" id="modal-actions"></div></div>
</div>
<div class="shield" id="shield" aria-hidden="true"></div>
"""


# Highlight and Note tool (same as the Listening tests): the areas that can be highlighted.
ANNOTATE = '<script src="assets/ih-annotate.js" data-roots="%s"></script>\n'


def build_listening(data):
    parts = data["parts"]
    bodies = []
    for p in parts:
        gs = "".join(render_group(g) for g in p["groups"])
        a, b = p["groups"][0]["from"], p["groups"][-1]["to"]
        bodies.append('<div class="part" data-part="%d" hidden><h2 class="part-h">Part %d <span class="part-q">Questions %d–%d</span></h2>%s</div>' % (p["n"], p["n"], a, b, gs))
    gate = GATE % ("Listening test",
                   '<p>You will hear four recordings. <strong>Each recording is played once only</strong> and you cannot pause it. Answer the questions while you listen. At the end you have 2 minutes to check your answers, then the test is submitted.</p>',
                   RULES + '<p class="sound-row"><button type="button" class="btn" id="sound-test">Test my sound</button> <span id="sound-msg" class="note"></span></p>',
                   "Start the Listening test")
    return (head(TITLE + " · Listening", annotate=True) + '<body class="reading mock locked" data-section="listening" data-total="40">\n' + TOPBAR % TITLE
            + '<div class="toolbar" role="region" aria-label="Test controls"><p class="toolbar-title">Listening</p>'
            '<p class="audio-state" id="audio-state" role="status">Part 1 of 4</p>'
            '<div class="timer-wrap" id="check-wrap" hidden><span class="timer" id="timer" role="timer">2:00</span></div>'
            '<p class="answered"><strong id="answered">0</strong> / 40 answered</p>'
            '<div class="actions"><button type="button" class="btn btn-primary" id="submit-btn">Submit</button></div></div>\n'
            '<audio id="aud" preload="auto" data-parts="' + ",".join(p["audio"] for p in parts) + '"></audio>\n'
            '<main class="split single"><section class="pane questions-pane" id="qpane" aria-label="Questions">' + "".join(bodies) + '</section></main>\n'
            + pg_footer("l", [(p["groups"][0]["from"], p["groups"][-1]["to"]) for p in parts])
            + gate + FOOT + ANNOTATE % ".q-group" + '<script src="assets/mock.js" data-page="test"></script>\n</body>\n</html>\n')


def build_reading(data):
    ps = data["passages"]
    panes = []
    for p in ps:
        paras = []
        for q in p["paras"]:
            letter = '<span class="p-letter">%s</span> ' % esc(q["l"]) if q.get("l") else ""
            paras.append('<p class="para">%s%s</p>' % (letter, q["t"]))
        first = p["groups"][0]["from"]
        last = p["groups"][-1]["to"]
        qs = "".join(render_group(g) for g in p["groups"])
        sub = ""
        if p.get("sub"):
            sub = '<p class="standfirst">%s</p>' % (p["sub"] if p["sub"].startswith("<em>") else "<em>%s</em>" % p["sub"])
        paras += ['<p class="para footnote">%s</p>' % f for f in p.get("foot") or []]
        panes.append(
            '<div class="part" data-part="%d" hidden><div class="split">'
            '<section class="pane passage-pane" tabindex="0" aria-label="Reading Passage %d"><article class="passage"><p class="part-q">Reading Passage %d</p><h1>%s</h1>%s%s</article></section>'
            '<div class="splitter" role="separator" aria-orientation="vertical" aria-label="Resize the passage and the questions" tabindex="0"></div>'
            '<section class="pane questions-pane" aria-label="Questions"><p class="spend">You should spend about 20 minutes on <strong>Questions %d–%d</strong>, which are based on Reading Passage %d.</p>%s</section></div></div>'
            % (p["n"], p["n"], p["n"], plain(p["title"]), sub, "".join(paras), first, last, p["n"], qs))
    gate = GATE % ("Reading test",
                   '<p>You have <strong>60 minutes</strong> to read three passages and answer 40 questions. There is no extra time to copy answers. When the time is up, your answers are submitted automatically.</p>',
                   RULES, "Start the Reading test")
    return (head(TITLE + " · Reading", annotate=True) + '<body class="reading mock locked" data-section="reading" data-total="40" data-minutes="60">\n' + TOPBAR % TITLE
            + '<div class="toolbar" role="region" aria-label="Test controls"><p class="toolbar-title">Reading</p>'
            '<div class="timer-wrap"><span class="timer" id="timer" role="timer" aria-label="Time left">60:00</span></div>'
            '<p class="answered"><strong id="answered">0</strong> / 40 answered</p>'
            '<div class="actions"><button type="button" class="btn btn-primary" id="submit-btn">Submit</button></div></div>\n'
            '<main class="parts" id="qpane">' + "".join(panes) + '</main>\n'
            + pg_footer("r", [(p["groups"][0]["from"], p["groups"][-1]["to"]) for p in ps])
            + gate + FOOT + ANNOTATE % ".passage, .q-group" + '<script src="assets/mock.js" data-page="test"></script>\n</body>\n</html>\n')


def build_results():
    return head(TITLE + " · Results") + """<body class="mock-home mock-results">
""" + TOPBAR % "IELTS Harper Portal" + """<main class="container">
<h1>Your results</h1>
<p class="summary" id="res-who"></p>
<p class="name-error" id="res-error" role="alert"></p>
<p class="note" id="res-wait" role="status">Loading your results…</p>
<div id="res-body"></div>
<p><a class="btn" href="index.html">Back to the start page</a></p>
</main>
<script src="assets/mock.js" data-page="results"></script>
</body>
</html>
"""


EXPL_NOTE = "Giải thích bằng tiếng Việt cho từng câu. Chỉ xem sau khi em đã nộp bài."


def main():
    lis = json.loads((ROOT / "data" / "listening.json").read_text(encoding="utf8"))
    rea = json.loads((ROOT / "data" / "reading.json").read_text(encoding="utf8"))
    files = {"index.html": build_index(lis, rea), "listening.html": build_listening(lis), "reading.html": build_reading(rea), "results.html": build_results()}
    for name, content in files.items():
        (ROOT / name).write_text(content, encoding="utf8")
        print(name, (ROOT / name).stat().st_size)


if __name__ == "__main__":
    main()
