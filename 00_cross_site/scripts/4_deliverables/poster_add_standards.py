"""Draft 2 (v18): add the pre-registered standards block to the author's hand-edited poster. 2026-11-17.

WHY: the author edits the poster by hand in PowerPoint between builds, so this works ON the edited file (every hand
edit is kept) instead of regenerating the slide with build_poster_pptx.py. It
  1. removes the one-line "Field standard = ..." note under the capability-map legend,
  2. moves everything in the capability-map panel below that note down by SHIFT inches (free space at the bottom),
  3. adds the standards block (thresholds + what each is based on) in the freed space,
  4. drops the remaining "app†" marks (the author removed two by hand); the post hoc note moves into the block,
  5. adds the standards' sources to the references line.
Thresholds and sources: docs/1_plan/PREREGISTRATION.md sections 3, 4.3, 5, 6, 8, 9 and the 2026-10-21 canopy-cover
row of section 13 (frozen 19 Oct 2026). No number here is computed.

USAGE: py poster_add_standards.py IN.pptx OUT.pptx
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

E = 914400
FONT = "Times New Roman"
TXT, TXT2, SAND, MUTED = "F1F3EC", "B4BDAF", "E6D3A3", "8A9587"
PANEL_RIGHT = 24.6            # capability-map panel is left of the decision-tree panel
TOP_CUT = 29.6                # everything at or below this (inside the panel) moves down
SHIFT = 1.6

# (measurement, meets, near, misses, based on)
STANDARDS_A = [
    ("Height vs hypsometer", "✓ ≤ 10% rel. RMSE", "~ 10–20%", "✗ > 20%", "USDA Forest Service field tolerance"),
    ("Position of walk", "✓ ≤ 0.60 m", "~ ≤ ½ crown radius", "✗ beyond", "GNSS receiver spec; tree spacing"),
    ("Finding trees", "✓ ≥ 90%", "~ 70–90%", "✗ < 70%", "Hadas et al. 2018; Eysn et al. 2015"),
    ("Trunk diameter vs tape", "✓ ≤ 2 cm RMSE", "~ 2–4 cm", "✗ > 4 cm", "Liang et al. 2018; Bauwens et al. 2016"),
]
STANDARDS_B = [
    ("Crown width, volume*", "✓ ≤ 10% & CCC ≥ 0.95", "~ ≤ 22% & ≥ 0.90", "✗ beyond", "McBride 2005"),
    ("Canopy cover*", "✓ ≤ 0.10", "~ ≤ 0.20", "✗ > 0.20", "project 10% rule"),
    ("GEDI height vs drone", "same rule as height", "", "", ""),
    ("Near ground*", "descriptive, no pass line", "", "", ""),
]
NOTE = ("Fixed 19 Oct 2026, before results. Published standards were used where they exist; otherwise standard field "
        "practice and receiver / tree-spacing limits. * backpack vs drone. Phone app results were added after the "
        "lidar results (post hoc).")
REFS_ADD = (" Standards: USDA Forest Service, FSVeg Common Stand Exam, Appendix L (10% height tolerance) · Eos "
            "Positioning, Arrow 100 specifications · Hadas et al. 2018, ISPRS Arch. XLII-2:407 · Eysn et al. 2015, "
            "Forests 6:1721 · Bauwens et al. 2016, Forests 7:127 · McBride 2005, NIWA report HAM2005-062.")


def tb(sl, x, y, w, h, paras, size):
    box = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        for t, o in runs:
            r = p.add_run(); r.text = t; f = r.font
            f.name = FONT; f.size = Pt(o.get("size", size)); f.bold = o.get("bold", False)
            f.italic = o.get("italic", False); f.color.rgb = RGBColor.from_string(o.get("color", TXT2))
            if o.get("spacing"):
                r._r.get_or_add_rPr().set("spc", str(int(o["spacing"] * 100)))
    return box


def row_runs(m, a, b, c, basis):
    runs = [(m + "   ", {"bold": True, "color": TXT}), (a, {"color": TXT})]
    if b:
        runs += [("    " + b, {"color": TXT}), ("    " + c, {"color": TXT})]
    if basis:
        runs += [("    · " + basis, {"italic": True, "color": SAND})]
    return [runs]


def main(src, out):
    prs = Presentation(src); sl = prs.slides[0]
    note = [s for s in sl.shapes if s.has_text_frame and s.text_frame.text.startswith("Field standard =")]
    assert len(note) == 1, "expected exactly one 'Field standard' note"
    ny = note[0].top / E
    note[0]._element.getparent().remove(note[0]._element)

    moved = 0
    for s in sl.shapes:
        if s.left / E < PANEL_RIGHT - 0.3 and TOP_CUT - 0.1 <= s.top / E < 41.5 and s.name != "Maps panel":
            s.top = s.top + Inches(SHIFT); moved += 1
    bottom = max((s.top + s.height) / E for s in sl.shapes
                 if s.left / E < PANEL_RIGHT - 0.3 and TOP_CUT + SHIFT - 0.1 <= s.top / E < 43 and s.name != "Maps panel"
                 and not s.name.startswith(("Bottom band", "Logo", "Rectangle 287")) and s.top / E < 41.6)
    assert bottom <= 41.45, f"content would overflow the panel: {bottom:.2f}"

    for s in sl.shapes:                              # app† -> app (author removed two by hand)
        if s.has_text_frame and "(app†)" in s.text_frame.text:
            for p in s.text_frame.paragraphs:
                for r in p.runs:
                    r.text = r.text.replace("(app†)", "(app)")

    x0, y0, W = 1.5, ny, 22.5
    tb(sl, x0, y0, W, 0.38, [[("STANDARDS USED FOR THE CAPABILITY MAP", {"bold": True, "color": SAND, "spacing": 2}),
                              ("   meets · near · misses · based on", {"italic": True, "color": TXT2})]], 16).name = "Standards head"
    rh, cw = 0.36, (W - 0.4) / 2
    for k, rows in enumerate((STANDARDS_A, STANDARDS_B)):
        for i, r in enumerate(rows):
            tb(sl, x0 + k * (cw + 0.4), y0 + 0.42 + i * rh, cw, rh, row_runs(*r), 16).name = f"Standard {k}{i}"
    tb(sl, x0, y0 + 0.42 + 4 * rh, W, 0.28, [[(NOTE, {"italic": True, "color": TXT2})]], 14).name = "Standards note"

    refs = [s for s in sl.shapes if s.has_text_frame and "Nosek et al. 2018, PNAS 115:2600." in s.text_frame.text]
    assert len(refs) == 1
    for p in refs[0].text_frame.paragraphs:
        for r in p.runs:
            if "Nosek et al. 2018, PNAS 115:2600." in r.text:
                r.text = r.text.replace("Nosek et al. 2018, PNAS 115:2600.", "Nosek et al. 2018, PNAS 115:2600." + REFS_ADD)
    prs.save(out)
    print(f"moved {moved} shapes down {SHIFT} in; panel content bottom {bottom:.2f} in -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
