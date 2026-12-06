"""Poster v1.22 ON v1.21: AGU's 24 pt minimum for the chart n= labels (poster_offset_chart.py --pct, values also
24 pt, off-scale counts moved to the captions) and for every second line ("sub-line") in the capability map grid and
the Biosphere 2 rows. Two sub-lines are shortened so they stay on one line at 24 pt. 2026-12-03.
"""
from pptx import Presentation
from pptx.util import Pt

from poster_v117_edits import EMU, FIGS, POSTER, geo, replace_picture

SRC, DST = POSTER / "AGU2026_poster_v1.21.pptx", POSTER / "AGU2026_poster_v1.22.pptx"
SHORTER = {"r = 0.03 with drone height": "r = 0.03 vs drone", "r = −0.35 with drone height": "r = −0.35 vs drone",
           "54 of 116 matched (47%) · mean offset 0.25 m": "54/116 matched (47%) · offset 0.25 m"}

prs = Presentation(SRC); sh = prs.slides[0].shapes
by = {}
for s in sh:
    by.setdefault(s.name, s)

for i in (1, 2, 3):
    replace_picture(sh, by[f"Offset panel {i}"], FIGS / f"method_offsets_pct_{i}.png", f"Offset panel {i}")

px, py, pw, ph = geo(by["Maps panel"])
n = 0
for s in sh:
    if not s.has_text_frame or s.top / EMU < 31.9 or not (px <= s.left / EMU <= px + pw and s.top / EMU <= py + ph):
        continue
    ps = s.text_frame.paragraphs
    if s.text_frame.text.startswith("Key Limit"):      # B2 body note, not a map sub-line
        continue
    if len(ps) < 2 or not ps[1].runs:
        continue
    if not all(r.font.size and r.font.size.pt <= 21 for r in ps[1].runs):
        continue
    for r in ps[1].runs:
        r.text = SHORTER.get(r.text, r.text); r.font.size = Pt(24)
    n += 1
print("map sub-lines set to 24 pt:", n)
prs.save(DST); print("saved", DST)
