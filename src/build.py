#!/usr/bin/env python3
"""Build the static Tamil Bible site from tamil.db.  Usage: python3 build.py [path/to/tamil.db]"""
import sqlite3, re, html, shutil, sys, os, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads/tamil.db"
OUT = HERE / "site"

c = sqlite3.connect(DB)
c.text_factory = lambda b: b.decode("utf-8", "replace")
cfg = c.execute("select booknames from configuration").fetchone()[0]
BOOKS = re.findall(r"'([^']+)'", cfg)
assert len(BOOKS) == 66, len(BOOKS)

CONS = "க-ஹ"
MARKS = "ஂா-ௌௗ"  # vowel signs (not virama)


def clean(t):
    t = html.unescape(t)               # &quot; &#39;  -> " '
    t = t.replace('"', "“", 1) if False else t
    t = re.sub(r"\s+", " ", t).strip()   # double spaces / stray whitespace
    return t


def smart_quotes(t):
    # curly double quotes: alternate open/close within a verse by position
    out, open_ = [], True
    for i, ch in enumerate(t):
        if ch == '"':
            prev = t[i - 1] if i else " "
            is_open = prev in " (‘[" or i == 0
            out.append("“" if is_open else "”")
        else:
            out.append(ch)
    return "".join(out)


def first_grapheme(s):
    """Return (first Tamil letter incl. its vowel sign / conjunct, rest)."""
    m = re.match(rf"[அ-ஹ](?:்[{CONS}])*[{MARKS}்]*", s)
    if m and not s.startswith(("(", "“")):
        return m.group(0), s[m.end():]
    return None, s


data = collections.OrderedDict()
for b, ch, v, w in c.execute("select bookNum,chNum,verseNum,word from words order by bookNum,chNum,verseNum"):
    data.setdefault(b, collections.OrderedDict()).setdefault(ch, []).append((v, smart_quotes(clean(w))))

if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "fonts").mkdir(parents=True)
for f in (HERE / "fonts").glob("*.woff2"):
    shutil.copy(f, OUT / "fonts" / f.name)

OT, NT = range(1, 40), range(40, 67)
esc = html.escape


def page(title, body, root, extra_cls="", desc=""):
    return f"""<!doctype html>
<html lang="ta">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc or title)}">
<link rel="preload" href="{root}fonts/MuktaMalar-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}style.css">
</head>
<body class="{extra_cls}">
<header class="top">
  <a class="brand" href="{root}index.html">வேதாகமம்</a>
  <nav><a href="{root}index.html#ot">பழைய ஏற்பாடு</a><a href="{root}index.html#nt">புதிய ஏற்பாடு</a>
  <span id="fs"><button type="button" data-fs="-1" aria-label="Smaller">A−</button><button type="button" data-fs="1" aria-label="Larger">A+</button></span>
  <button id="theme" type="button" aria-label="Theme">◐</button></nav>
</header>
{body}
<div id="ascroll" hidden></div>
<script src="{root}app.js"></script>
</body></html>"""


def bookgrid(rng):
    return "<ul class='books'>" + "".join(
        f"<li><a href='b/{n:02d}/1.html'><span class='n'>{n}</span>{esc(BOOKS[n-1])}</a></li>" for n in rng) + "</ul>"


# ---------- index ----------
body = f"""<main class="home">
<h1>வேதாகமம்</h1><p class="sub">பரிசுத்த வேதாகமம் · தமிழ்</p>
<h2 id="ot">பழைய ஏற்பாடு</h2>{bookgrid(OT)}
<h2 id="nt">புதிய ஏற்பாடு</h2>{bookgrid(NT)}
</main>"""
(OUT / "index.html").write_text(page("வேதாகமம் – தமிழ் பரிசுத்த வேதாகமம்", body, ""), "utf-8")

# ---------- chapters ----------
flat = [(b, ch) for b in data for ch in data[b]]
idx = {k: i for i, k in enumerate(flat)}
count = 0
for b, chs in data.items():
    d = OUT / "b" / f"{b:02d}"
    d.mkdir(parents=True)
    name = BOOKS[b - 1]
    for ch, verses in chs.items():
        strip = "".join(
            f"<span class='cur'>{n}</span>" if n == ch else f"<a href='{n}.html'>{n}</a>" for n in chs)
        ps = []
        for i, (v, t) in enumerate(verses):
            t = re.sub(r"\((\d+)\)", r"<sup class='v'>\1</sup>", esc(t, quote=False))
            if True:
                ps.append(f"<b class='vn'>{v}</b><span class='vt'>{t}</span>")
        # one flowing paragraph like a newspaper column, verses inline
        text = "".join(f"<p id='v{v}'>{p}</p>" for (v, _), p in zip(verses, ps))
        i = idx[(b, ch)]
        def href(k):
            kb, kc = flat[k]
            return f"../{kb:02d}/{kc}.html" if kb != b else f"{kc}.html"
        prev = f"<a class='pn prev' rel='prev' href='{href(i-1)}' aria-label='முந்தையது'>‹</a>" if i else ""
        nxt = f"<a class='pn next' rel='next' href='{href(i+1)}' aria-label='அடுத்தது'>›</a>" if i < len(flat) - 1 else ""
        opts = "".join(
            f"<option value='../{n:02d}/1.html'{' selected' if n == b else ''}>{esc(BOOKS[n-1])}</option>"
            for n in range(1, 67))
        body = f"""<div class="ctx"><span>{esc(name)}</span> <b>{ch}</b></div>{prev}{nxt}
<main class="read">
<div class="head"><select id="bookpick" aria-label="புத்தகம்">{opts}</select>
<h1>{esc(name)}</h1><p class="chnum">அதிகாரம் {ch}</p></div>
<nav class="chaps" aria-label="அதிகாரங்கள்">{strip}</nav>
<article id="text">{text}</article>
<nav class="chaps bottom">{strip}</nav>
</main>"""
        (d / f"{ch}.html").write_text(
            page(f"{name} {ch} – தமிழ் வேதாகமம்", body, "../../", "chapter", verses[0][1][:140]), "utf-8")
        count += 1

(OUT / "style.css").write_text((HERE / "style.css").read_text("utf-8"), "utf-8")
(OUT / "app.js").write_text((HERE / "app.js").read_text("utf-8"), "utf-8")
print("built", count, "chapters,", sum(len(v) for c_ in data.values() for v in c_.values()), "verses ->", OUT)
