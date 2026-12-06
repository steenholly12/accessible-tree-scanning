"""Poster v1.23 ON v1.22_hand (author's unsaved v1.22 edits, saved by SaveCopyAs). 2026-12-03.

Title block: the author's own subtitle (as in v1.16-v1.20) goes back under the main title, and the italic line under
it becomes a note giving the subtitle submitted to AGU, so the abstract listing still matches.
"""
from pptx import Presentation

from poster_v117_edits import POSTER, runs_of

SRC, DST = POSTER / "AGU2026_poster_v1.22_hand.pptx", POSTER / "AGU2026_poster_v1.23.pptx"
SUBTITLE = "What Accessible Scanning Technology Can and Cannot Measure in Rainforest, Orchard, and Arboretum Settings"
FORMERLY = "(formerly: What One Consumer Whole-Biome Scan Can and Cannot Measure in Rainforest Coffee Agroforestry)"

prs = Presentation(SRC); sh = prs.slides[0].shapes
by = {s.name: s for s in sh}
for name, text in (("Subtitle", SUBTITLE), ("Title extension", FORMERLY)):
    rs = runs_of(by[name]); rs[0].text = text
    for r in rs[1:]:
        r.text = ""
prs.save(DST); print("saved", DST)
