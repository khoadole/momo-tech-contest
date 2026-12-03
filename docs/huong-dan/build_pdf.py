"""docs/HUONG_DAN_SU_DUNG.md -> docs/HUONG_DAN_SU_DUNG.pdf, in the pitch deck's brown and gold.

Each screenshot and the ①②③ list right under it become one <figure> that never breaks across pages.
Run from the repo root:
  uv run --no-project --with markdown --with playwright python docs/huong-dan/build_pdf.py
(needs Chrome at /usr/bin/google-chrome, or set CHROME_PATH)
"""
import os
import re
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent.parent
SRC, OUT = DOCS / "HUONG_DAN_SU_DUNG.md", DOCS / "HUONG_DAN_SU_DUNG.pdf"
FONTS = DOCS / "pitch" / "fonts"   # the static fonts made for the deck (they embed as real fonts, not Type3)
LOGO = DOCS / "pitch" / "veribuy-pitch-assets" / "logo.png"

body = markdown.markdown(SRC.read_text(encoding="utf-8"), extensions=["tables", "sane_lists"])
# a screenshot paragraph and the list right after it: one unbreakable figure
# the list may hold one nested list (the colour labels), so match balanced <ul>…</ul>
LIST = r"<ul>(?:<ul>.*?</ul>|(?!</?ul>).)*?</ul>"
body = re.sub(rf"<p>(<img [^>]+>)</p>\s*({LIST})", r'<figure class="shot">\1\2</figure>', body, flags=re.S)
body = re.sub(r"<p>(<img [^>]+>)</p>", r'<figure class="shot">\1</figure>', body)
# the first h1 and its intro go on the cover
title_end = body.index("<hr")
intro, body = body[:title_end], body[title_end:].split(">", 1)[1]

font = lambda fam, f, w, s="normal": f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{s};src:url('{(FONTS / f).as_uri()}')}}"
css = "\n".join([
    font("Fraunces", "Fraunces-Regular.ttf", 400), font("Fraunces", "Fraunces-Bold.ttf", 600),
    font("Fraunces", "Fraunces-Italic.ttf", 400, "italic"),
    font("Be Vietnam Pro", "BeVietnamPro-Regular.ttf", 400), font("Be Vietnam Pro", "BeVietnamPro-Bold.ttf", 600),
    font("Be Vietnam Pro", "BeVietnamPro-Italic.ttf", 400, "italic"),
    font("JetBrains Mono", "JetBrainsMono-Regular.ttf", 400), font("JetBrains Mono", "JetBrainsMono-Bold.ttf", 700),
]) + """
/* the page margin is main's padding, repeated on every page, so the cream reaches the paper's edge */
@page{size:A4;margin:0}
main{padding:20mm 17mm;box-decoration-break:clone;-webkit-box-decoration-break:clone}
:root{--paper:#FBF4E4;--ink:#2a1a10;--brown:#4b2f1f;--gold:#C98A2B;--muted:#6b5a3e;--rule:#e4d6bb}
html{background:var(--paper)}
body{margin:0;font:400 11.5pt/1.5 'Be Vietnam Pro',sans-serif;color:var(--ink)}
/* cover: the deck's leather, stitch and logo */
.cover{height:297mm;box-sizing:border-box;padding:34mm 24mm;position:relative;break-after:page;color:#F3E6C9;
  background:radial-gradient(700px 520px at 15% 8%,rgba(227,163,62,.12),transparent 60%),radial-gradient(800px 640px at 92% 105%,#4a2714,transparent 65%),#2b170d}
.cover::before{content:'';position:absolute;inset:10mm;border:2px dashed rgba(227,163,62,.45);border-radius:22px}
.cover img{width:30mm;height:30mm;border-radius:7mm}
.cover h1{font:400 44pt/1.05 'Fraunces',serif;margin:16mm 0 6mm;letter-spacing:-1px}
.cover h1 em{color:#E3A33E;font-style:italic}
.cover .kicker{font:400 10pt 'JetBrains Mono',monospace;letter-spacing:4px;color:#E3A33E;text-transform:uppercase}
.cover p,.cover li{color:#d8c6a4;font-size:12pt}
.cover strong{color:#F3E6C9}
.cover ul{padding-left:5mm}
.cover .foot{position:absolute;left:24mm;bottom:22mm;font:400 9pt 'JetBrains Mono',monospace;letter-spacing:4px;color:#E3A33E}
/* content */
h2{font:400 22pt/1.15 'Fraunces',serif;color:var(--brown);margin:7mm 0 2.5mm;padding-top:2.5mm;border-top:2px dashed var(--rule);break-after:avoid;page-break-after:avoid}
h2:first-child{margin-top:0}
h3{font:600 13pt 'Fraunces',serif;color:var(--brown);margin:6mm 0 2mm;break-after:avoid;page-break-after:avoid}
p{margin:0 0 2.6mm}
strong{font-weight:600}
code{font:400 9pt 'JetBrains Mono',monospace;background:#f1e5cc;border-radius:4px;padding:.5px 4px}
ul{margin:0 0 3mm;padding-left:5mm}
li{margin:.6mm 0}
li::marker{color:var(--gold)}
hr{display:none}
figure.shot{margin:2mm 0 4mm;break-inside:avoid;page-break-inside:avoid}
/* a lead-in line ending in ':' stays with the figure after it */
p:has(+ figure.shot){break-after:avoid;page-break-after:avoid}
figure.shot img{display:block;width:auto;max-width:100%;max-height:115mm;margin:0 auto 2.5mm;border-radius:8px;border:1px solid var(--rule);box-shadow:0 3px 10px rgba(43,23,13,.12)}
figure.shot ul{list-style:none;padding:0;margin:0}
figure.shot li{margin:.5mm 0;font-size:11pt;line-height:1.45}
figure.shot ul ul{list-style:disc;padding-left:5mm}
table{border-collapse:collapse;width:100%;font-size:10pt;line-height:1.4;margin:2mm 0 5mm;break-inside:avoid;page-break-inside:avoid}
tr{break-inside:avoid}
thead{display:table-header-group}
th{font:700 8.5pt 'JetBrains Mono',monospace;letter-spacing:1px;text-transform:uppercase;color:var(--muted);text-align:left;border-bottom:2px solid var(--brown);padding:1.5mm 2mm}
td{border-bottom:1px dashed var(--rule);padding:1.3mm 2mm;vertical-align:top}
td:first-child{width:48%}
"""

html = f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><base href="{DOCS.as_uri()}/"><title>Hướng dẫn sử dụng Veribuy</title><style>{css}</style></head><body>
<section class="cover"><img src="{LOGO.as_uri()}" alt=""><div class="kicker" style="margin-top:12mm">Hướng dẫn sử dụng</div>
<h1>Veribuy<br><em>Kiểm trước, mua sau.</em></h1>{re.sub(r'<h1>.*?</h1>|<em>Kiểm trước, mua sau.</em>\s*', '', intro, flags=re.S)}
<div class="foot">MOMO TECH DAY 2026</div></section>
<main>{body}</main></body></html>"""
tmp = DOCS / "huong-dan" / ".print.html"
tmp.write_text(html, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH", "/usr/bin/google-chrome"))
    pg = b.new_page()
    pg.goto(tmp.as_uri()); pg.wait_for_load_state("networkidle"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
    pg.pdf(path=str(OUT), format="A4", print_background=True, prefer_css_page_size=True)
    b.close()
tmp.unlink()
print("wrote", OUT)
