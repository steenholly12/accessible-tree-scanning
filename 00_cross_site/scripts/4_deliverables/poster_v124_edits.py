"""Poster v1.24 ON v1.23_hand (author's unsaved v1.23 edits, saved by SaveCopyAs). 2026-12-03.

Difference-from-ground charts: captions at 25 pt (poster_offset_chart.py --pct), shortened to two lines each; the
off-scale note now reads e.g. "Off scale: 5 backpack trees (1 orchard, 4 arboretum)."
"""
from pptx import Presentation

from poster_v117_edits import FIGS, POSTER, replace_picture

SRC, DST = POSTER / "AGU2026_poster_v1.23_hand.pptx", POSTER / "AGU2026_poster_v1.24.pptx"
prs = Presentation(SRC); sh = prs.slides[0].shapes
by = {}
for s in sh:
    by.setdefault(s.name, s)
for i in (1, 2, 3):
    replace_picture(sh, by[f"Offset panel {i}"], FIGS / f"method_offsets_pct_{i}.png", f"Offset panel {i}")
prs.save(DST); print("saved", DST)
