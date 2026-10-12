"""Render an Arabic (RTL) Markdown report with tables and figures to PDF using PyMuPDF.

usage: python md2pdf.py <input.md> <output.pdf> [figures_dir]
"""
import re
import sys
from pathlib import Path

import fitz
import markdown

src, out = Path(sys.argv[1]), Path(sys.argv[2])
fig_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else None
md = src.read_text(encoding="utf-8")

# python-markdown needs a blank line before a list that follows a paragraph
LIST_RE = re.compile(r"^\s*([-*]|\d+\.)\s")
fixed = []
for line in md.split("\n"):
    if LIST_RE.match(line) and fixed and fixed[-1].strip() \
            and not LIST_RE.match(fixed[-1]) and not fixed[-1].lstrip().startswith("|"):
        fixed.append("")
    fixed.append(line)
md = "\n".join(fixed)
md = re.sub(r"\]\((?:\.\./)?outputs/figures/", "](", md)   # images resolved from the archive

body = markdown.markdown(md, extensions=["tables", "fenced_code"])
css = """
@font-face { font-family: ar; src: url(tahoma.ttf); }
@font-face { font-family: ar; src: url(tahomabd.ttf); font-weight: bold; }
* { font-family: ar; }
body { font-size: 9pt; line-height: 1.5; }
h1 { font-size: 16pt; color: #1f3b63; }
h2 { font-size: 13pt; color: #1f3b63; margin-top: 14pt; }
h3 { font-size: 11pt; color: #2d5a8c; }
li { margin-bottom: 2pt; }
table { border-collapse: collapse; width: 100%; font-size: 7.5pt; }
th, td { border: 0.5pt solid #999; padding: 2pt; vertical-align: top; }
th { background-color: #e8eef6; }
pre, code { font-family: monospace; font-size: 7pt; direction: ltr; text-align: left; }
pre { background-color: #f6f8fa; padding: 4pt; }
img { width: 100%; }
a { color: #1a5fb4; text-decoration: none; }
blockquote { color: #333; border-right: 2pt solid #9ecae1; padding-right: 6pt; }
"""
html = f'<html><body dir="rtl" style="direction: rtl; text-align: right;">{body}</body></html>'
arch = fitz.Archive("C:/Windows/Fonts")
if fig_dir:
    arch.add(str(fig_dir))
story = fitz.Story(html=html, user_css=css, archive=arch)
writer = fitz.DocumentWriter(str(out))
mediabox = fitz.paper_rect("a4")
where = mediabox + (40, 40, -40, -40)
more = 1
while more:
    dev = writer.begin_page(mediabox)
    more, _ = story.place(where)
    story.draw(dev)
    writer.end_page()
writer.close()
print("pages", fitz.open(str(out)).page_count)
