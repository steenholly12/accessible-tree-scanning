"""Poster v1.17: edits applied ON the author's hand-edited v1.16 (AGU2026_poster_v1.16_hand.pptx), keeping every hand
edit (title 95 pt, subtitle 40, ABSTRACT 40, METHODS label 45, guide title 60 + legend 25, Ground Methods 35/28/25,
"Tape or phone app" 35, abstract box, authors 1,2, STUDY GOAL ...). 2026-12-03.

  1  pass-line key: numbered citations [n] instead of source lines; larger type; formal symbols
  2  map: legend moved beside the title; title 60 pt (= Tool Selection Guide); symbols ● ◐ ○; crown "difference"
  3  tool guide: every card name 35 pt (as the author's "Tape or phone app"); question boxes ivory, cards light green
  4  charts: percent of the ground value, shared height scale, title case, captions (poster_offset_chart.py --pct)
  5  Figure 1 redrawn with title-case labels (poster_figures_print.py)
  6  methods band: every tool uses the author's Ground Methods sizes (name 35, description 28, cost 25), title case
  7  hero tree caption (Figure 2)
  8  references numbered; [1]-[6] are the pass-line sources

    py poster_v117_edits.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

RES = Path(__file__).resolve().parents[2] / "results" / "cross_site"
POSTER = RES / "poster"
SRC = POSTER / "AGU2026_poster_v1.16_hand.pptx"
DST = POSTER / "AGU2026_poster_v1.17.pptx"
FIGS = RES / "poster_figures"
FONT = "Times New Roman"
EMU = 914400
rgb = RGBColor.from_string
INK, INK2, ACCENT, IVORY, LGREEN, DARK = rgb("1B2620"), rgb("3F4A41"), rgb("7A5C0C"), rgb("F4EFE0"), rgb("D0E2C4"), rgb("16241B")
WHITE, MUTED, GOLD = rgb("F1F3EC"), rgb("B4BDAF"), rgb("E6D3A3")
PASS, NEAR, MISS = rgb("A9CF8C"), rgb("EBD07A"), rgb("D4A99C")
SYM = {"✓": "●", "~": "◐", "✗": "○"}          # formal symbols: meets / near / misses

KEY = [  # (name, citation, rule)
    ("Tree Height vs Hypsometer", "[1]", "● ≤ 10% error   ◐ 10–20%   ○ > 20%"),
    ("Finding Trees", "[2, 3]", "● ≥ 90% found   ◐ 70–90%   ○ < 70%"),
    ("Trunk Diameter vs Tape", "[4, 5]", "● ≤ 2 cm   ◐ 2–4 cm   ○ > 4 cm"),
    ("GEDI Height vs Drone Lidar", "[1]", "same pass line as tree height"),
    ("Canopy Cover, Backpack vs Drone", "", "● ≤ 0.10 apart   ◐ ≤ 0.20   ○ > 0.20 (project rule)"),
    ("Crown Width, Backpack vs Drone", "[6]", "● ≤ 10% & CCC ≥ 0.95   ◐ ≤ 22% & ≥ 0.90"),
]
REFERENCES = (
    "[1] USDA Forest Service, FSVeg Common Stand Exam, Appendix L (10% height tolerance) · [2] Hadas et al. 2018, "
    "ISPRS Arch. XLII-2:407 · [3] Eysn et al. 2015, Forests 6:1721 · [4] Liang et al. 2018, ISPRS J. 144:137 · "
    "[5] Bauwens et al. 2016, Forests 7:127 · [6] McBride 2005, NIWA report HAM2005-062 · [7] Hyyppä et al. 2020, "
    "Remote Sens. 12:3327 · [8] Wang et al. 2019, ISPRS J. 147:132 · [9] Sibona et al. 2017, Forests 8:7 · "
    "[10] Larjavaara & Muller-Landau 2013, Methods Ecol. Evol. 4:793 · [11] Hancock et al. 2019, Earth Space Sci. 6:294 · "
    "[12] Roy et al. 2021, Sci. Remote Sens. 4:100024 · [13] Lin 1989, Biometrics 45:255 · [14] Nosek et al. 2018, "
    "PNAS 115:2600 · [15] Eos Positioning, Arrow 100 specifications. Hypsometer image: Nikon Forestry Pro II "
    "(manufacturer photo). *Drone price: YellowScan quote YS2758 (2021, education price $160,960) + Inspired Flight "
    "quote Q024-299 (2024, $55,200). Analysis scripts written with assistance from Claude Code (Anthropic). Full "
    "standards table, scripts and data: github.com/steenholly12/accessible-tree-scanning.")
TOOL_NAMES = {"Phone app": "Phone App", "3-D camera": "3-D Camera", "Walked lidar": "Walked Lidar",
              "Drone lidar": "Drone Lidar", "GEDI": "GEDI"}
GUIDE_CARD_NAMES = {"Tape or phone app", "Backpack or drone lidar", "GEDI satellite", "Phone app", "Backpack lidar",
                    "Drone lidar", "All trees: ground methods or app", "Canopy trees only: lidar",
                    "Plot structure: 3-D camera", "Individual plants: close-range photos"}


def geo(s):
    return s.left / EMU, s.top / EMU, s.width / EMU, s.height / EMU


def add_text(sh, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    t = sh.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for s, size, color, bold in runs:
            r = p.add_run(); r.text = s; f = r.font; f.name = FONT; f.size = Pt(size); f.color.rgb = color; f.bold = bold
    return t


def remove(s):
    s._element.getparent().remove(s._element)


def replace_picture(sh, pic, png, name):
    x, y, w, h = pic.left, pic.top, pic.width, pic.height
    new = sh.add_picture(str(png), x, y, w, h); new.name = name
    tree = pic._element.getparent(); tree.remove(new._element); tree.insert(tree.index(pic._element), new._element)
    remove(pic)


def runs_of(s):
    return [r for p in s.text_frame.paragraphs for r in p.runs]


def main():
    prs = Presentation(SRC)
    sh = prs.slides[0].shapes
    by_name = {}
    for s in sh:
        by_name.setdefault(s.name, s)
    text = lambda s: s.text_frame.text.strip() if s.has_text_frame else ""

    # ---- 2. map: legend beside the title, title 60 pt -------------------------------------------------------
    panel = by_name["Maps panel"]; px, py, pw, ph = geo(panel)
    legend_texts = ("✓ meets the field standard", "~ near it", "✗ misses it", "Full results + standards: scan the QR code")
    old_leg = [s for s in sh if text(s) in legend_texts]
    old_sq = [s for s in sh if s.shape_type == 1 and abs(s.top / EMU - 28.55) < 0.03 and s.left / EMU < 12
              and abs(s.width / EMU - 0.42) < 0.02]
    assert len(old_leg) == 4 and len(old_sq) == 3, (len(old_leg), len(old_sq))
    for s in old_leg + old_sq:
        remove(s)
    title = next(s for s in sh if text(s).startswith("Key Measurement Capability by Site"))
    for r in runs_of(title):
        r.font.size = Pt(60)
    title.top = Inches(27.72)
    add_text(sh, 15.6, 27.3, 8.6, 1.65, [
        [("■ ", 26, PASS, False), ("● meets the field standard", 24, WHITE, False)],
        [("■ ", 26, NEAR, False), ("◐ near it      ", 24, WHITE, False), ("■ ", 26, MISS, False), ("○ misses it", 24, WHITE, False)],
        [("Full results + standards: scan the QR code", 22, GOLD, False)]]).name = "Map legend"

    # ---- 1. pass-line key: numbered citations, larger type ----------------------------------------------------
    key_box = next(s for s in sh if s.shape_type == 1 and abs(s.left / EMU - 1.38) < 0.02 and abs(s.top / EMU - 29.2) < 0.02)
    kx, _, kw, kh = geo(key_box)
    old = [s for s in sh if s.has_text_frame and s.top / EMU < 32.0 and (text(s).startswith("PASS LINES USED ON THIS MAP")
                                                   or text(s).split("\n")[0] in {
        "Tree height vs hypsometer", "Finding trees", "Trunk diameter vs tape", "GEDI height vs drone lidar",
        "Canopy cover, backpack vs drone", "Crown width, backpack vs drone"})]
    assert len(old) == 7, len(old)
    for s in old:
        remove(s)
    ky = 28.98; kh = 32.0 - ky
    key_box.top = Inches(ky); key_box.height = Inches(kh)
    add_text(sh, kx + 0.15, ky + 0.06, kw - 0.3, 0.5,
             [[("PASS LINES USED ON THIS MAP", 24, ACCENT, True),
               ("     ● meets  ·  ◐ near  ·  ○ misses  ·  [n] = reference number", 21, INK2, False)]]).name = "Key head"
    cw = (kw - 0.3) / 3
    for i, (name, cite, rule) in enumerate(KEY):
        bx, by = kx + 0.15 + (i % 3) * cw, ky + 0.68 + (i // 3) * 1.12
        runs = [(name, 27, INK, True)] + ([(" " + cite, 22, ACCENT, True)] if cite else [])
        add_text(sh, bx, by, cw - 0.1, 1.05, [runs, [(rule, 24, INK, False)]]).name = f"Key {i + 1}"

    # ---- 2b. formal symbols in the map grid and B2 rows; crown wording -----------------------------------------
    n_sym = 0
    for s in sh:
        if not s.has_text_frame:
            continue
        x, y = s.left / EMU, s.top / EMU
        if not (px <= x <= px + pw and 31.5 <= y <= py + ph):
            continue
        for r in runs_of(s):
            if r.text[:1] in SYM and r.text[1:2] == " ":
                r.text = SYM[r.text[0]] + r.text[1:]; n_sym += 1
            r.text = r.text.replace("% apart", "% difference").replace("crowns disagree", "backpack vs drone")
    print("map symbols replaced:", n_sym)

    # ---- 3. tool guide -------------------------------------------------------------------------------------------
    guide = by_name["Decision tree panel"]; gx, gy, gw, gh = geo(guide)
    inside = lambda s: gx <= s.left / EMU <= gx + gw and gy <= s.top / EMU <= gy + gh
    n_card = n_q = 0
    question_boxes = []
    for s in sh:
        if s.shape_type != 1 or s is guide or not inside(s) or s.fill.type != 1:
            continue
        f = str(s.fill.fore_color.rgb)
        if f == "F4EFE0":           # recommendation card -> light green (the colour before ivory)
            s.fill.fore_color.rgb = LGREEN; n_card += 1
        elif f == "3A5143":         # question / category box -> ivory
            s.fill.fore_color.rgb = IVORY; s.line.color.rgb = DARK; s.line.width = Pt(2.5)
            question_boxes.append(geo(s)); n_q += 1
    for s in sh:
        if not s.has_text_frame or not inside(s):
            continue
        rs = runs_of(s)
        if len(rs) >= 2 and rs[1].text.strip() in GUIDE_CARD_NAMES:
            rs[0].font.size = Pt(35); rs[1].font.size = Pt(35)
        cx, cy = (s.left + s.width / 2) / EMU, (s.top + s.height / 2) / EMU
        if any(a <= cx <= a + w and b <= cy <= b + h for a, b, w, h in question_boxes):
            for r in rs:
                r.font.color.rgb = INK
    print(f"guide: {n_card} cards light green, {n_q} question boxes ivory")

    # ---- 4. charts + legend wording ------------------------------------------------------------------------------
    for i in (1, 2, 3):
        replace_picture(sh, by_name[f"Offset panel {i}"], FIGS / f"method_offsets_pct_{i}.png", f"Offset panel {i}")
    for r in runs_of(by_name["Offset legend symbols"]):
        if "shaded band" in r.text:
            r.text = " shaded band = ±10% of the ground value      0% = matches the ground measurement"

    # ---- 5. Figure 1 redrawn (title-case labels) -----------------------------------------------------------------
    replace_picture(sh, by_name["Side views"], FIGS / "side_views_print.png", "Side views")
    for s in sh:
        for r in (runs_of(s) if s.has_text_frame else []):
            r.text = r.text.replace("Close-range Photo", "Close-Range Photo")

    # ---- 6. methods band: author's Ground Methods sizes for every tool ---------------------------------------------
    gname = next(s for s in sh if text(s) == "Ground Methods")
    gdesc = next(s for s in sh if text(s) == "hypsometer height · DBH tape")
    n_tool = 0
    for s in sh:
        t = text(s)
        if t in TOOL_NAMES and 14.4 < s.top / EMU < 14.8:
            rs = runs_of(s); rs[0].text = TOOL_NAMES[t]
            for r in rs[1:]:
                r.text = ""
            for r in rs:
                r.font.size = Pt(35); r.font.bold = True
            s.top, s.width, s.height = gname.top, gname.width, gname.height; n_tool += 1
        elif s.has_text_frame and 15.0 < s.top / EMU < 15.2 and s is not gdesc and 8 < s.left / EMU < 42:
            for r in runs_of(s):
                r.font.size = Pt(28)
            s.top, s.height = gdesc.top, gdesc.height
        elif s.has_text_frame and 16.5 < s.top / EMU < 16.6 and 8 < s.left / EMU < 42:
            for r in runs_of(s):
                r.font.size = Pt(25)
    print("methods tools resized:", n_tool)

    # ---- 7. hero tree caption --------------------------------------------------------------------------------
    add_text(sh, 21.9, 12.08, 7.15, 1.15, [   # open dark area left of the tree (tree spans x 29.2-41.2 in)
        [("Figure 2. ", 19, WHITE, True),
         ("Drone and backpack lidar point clouds of the same tree overlaid (2 m-wide slice). Green = drone lidar, "
          "seen from above; cream = backpack lidar, seen from below.", 19, MUTED, False)]]).name = "Hero caption"

    # ---- 8. numbered references ------------------------------------------------------------------------------
    ack = next(s for s in sh if text(s).startswith("Acknowledgments"))
    p = ack.text_frame.paragraphs[-1]; rs = p.runs
    assert rs[0].text.startswith("References"), rs[0].text
    rs[1].text = REFERENCES
    for r in rs[2:]:
        r.text = ""

    prs.save(DST)
    print("saved", DST)


if __name__ == "__main__":
    main()
