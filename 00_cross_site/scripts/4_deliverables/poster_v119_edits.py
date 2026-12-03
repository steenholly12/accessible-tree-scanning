"""Poster v1.19 ON v1.18: chart tool colours varied more (poster_offset_chart.py --pct). 2026-12-03."""
from pptx import Presentation

from poster_v117_edits import FIGS, POSTER, replace_picture

SRC, DST = POSTER / "AGU2026_poster_v1.18.pptx", POSTER / "AGU2026_poster_v1.19.pptx"

prs = Presentation(SRC); sh = prs.slides[0].shapes
by_name = {s.name: s for s in sh}
for i in (1, 2, 3):
    replace_picture(sh, by_name[f"Offset panel {i}"], FIGS / f"method_offsets_pct_{i}.png", f"Offset panel {i}")
prs.save(DST); print("saved", DST)
