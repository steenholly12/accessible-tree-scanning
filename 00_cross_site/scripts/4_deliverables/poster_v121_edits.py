"""Poster v1.21 ON v1.20. 2026-12-03.

  1  header: session date and time (Monday 7 December 2026, 14:15-17:15 PST) with B13B-2195 and the abstract ID
  2  title block = the submitted AGU title verbatim (main title + submitted subtitle), plus an extension line in
     italics that says how the work grew beyond the abstract (author's choice of the "extension line" option)
"""
import copy

from pptx import Presentation
from pptx.util import Inches, Pt

from poster_v117_edits import POSTER, runs_of

SRC, DST = POSTER / "AGU2026_poster_v1.20.pptx", POSTER / "AGU2026_poster_v1.21.pptx"
HEADER = "AGU FALL MEETING 2026  ·  B13B-2195  ·  ABSTRACT ID 2077808  ·  MONDAY 7 DECEMBER, 14:15–17:15 PST"
SUBMITTED_SUBTITLE = "What One Consumer Whole-Biome Scan Can and Cannot Measure in Rainforest Coffee Agroforestry"
EXTENSION = ("Extended from the Biosphere 2 rainforest to a lemon orchard and an arboretum, adding phone-app, "
             "backpack, drone and satellite lidar")

prs = Presentation(SRC); sh = prs.slides[0].shapes
by = {s.name: s for s in sh}

rs = runs_of(by["TextBox 18"]); rs[0].text = HEADER
for r in rs[1:]:
    r.text = ""

sub = by["Subtitle"]; rs = runs_of(sub); rs[0].text = SUBMITTED_SUBTITLE
for r in rs[1:]:
    r.text = ""

ext_el = copy.deepcopy(sub._element); sub._element.addnext(ext_el)
ext = next(s for s in sh if s._element is ext_el)
ext.name = "Title extension"; ext.top = sub.top + Inches(0.66); ext.height = Inches(0.5)
r = runs_of(ext)[0]; r.text = EXTENSION; r.font.size = Pt(30); r.font.italic = True
r.font.color.rgb = by["Affiliations"].text_frame.paragraphs[0].runs[1].font.color.rgb   # muted cream, like affiliations

for name in ("Authors", "Affiliations"):           # make room under the extension line
    by[name].top = by[name].top + Inches(0.16)

prs.save(DST); print("saved", DST)
