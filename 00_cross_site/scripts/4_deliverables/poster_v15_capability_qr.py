"""Poster v1.6 (v1.5 + pass lines in each map row + tinted results cards): simplified capability map (7 key rows,
Biosphere 2 box cut to its 3 key rows, and a QR code to the public repository in the footer.

Applied ON the hand-edited v1.4 file (keeps every other hand edit). The detailed map rows and the
standards box move to the public repository (README, full capability table and standards table).

    py poster_v15_capability_qr.py            # v1.4 -> v1.5 in results/cross_site/poster/
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

POSTER = Path(__file__).resolve().parents[2] / "results" / "cross_site" / "poster"
SRC = POSTER / "AGU2026_poster_v1.4.pptx"
DST = POSTER / "AGU2026_poster_v1.16.pptx"   # v1.16: all light-green boxes beige ivory (v1.5-v1.15 = earlier runs)
QR = POSTER / "assets" / "qr_repo.png"
REPO_URL = "github.com/steenholly12/accessible-tree-scanning"

FONT = "Times New Roman"
C = {k: RGBColor.from_string(v) for k, v in dict(
    panel="2C3E33", dark="1B2620", box="22332A", border="5E7866", gold="E6D3A3", white="F1F3EC",
    muted="B4BDAF", pass_="A9CF8C", near="EBD07A", miss="D4A99C", info="DCE6EC", ink="1B2620").items()}
CLS = {"✓": C["pass_"], "~": C["near"], "✗": C["miss"]}

# 7 key measurements. Values from class_table.csv / method_offsets.json (relative RMSE = "% error").
# Each row carries its own pass line (docs/STANDARDS.md in the public repository; ERROR_THRESHOLDS.md).
H_RULE = "✓ ≤ 10% error   ✗ > 20%"
ROWS = [
    ("Finding trees", "drone lidar", "✓ ≥ 90% found   ✗ < 70%",
     ("✓", "99%", "of 119 trees"), ("✗", "57%", "of 46 trees")),
    ("Tree height", "phone app", H_RULE,
     ("~", "+0.44 m", "19% error · SD 0.30 m"), ("✓", "+0.32 m", "6% error · SD 0.48 m")),
    ("Tree height", "drone lidar", H_RULE,
     ("~", "+0.50 m", "19% error · SD 0.22 m"), ("~", "+0.47 m", "16% error · SD 1.58 m")),
    ("Tree height", "GEDI satellite", H_RULE,
     ("✗", "67% error", "r = 0.03 with drone height"), ("✗", "49% error", "r = −0.35 with drone height")),
    ("Canopy cover", "backpack vs drone lidar", "✓ within 0.10   ✗ > 0.20",
     ("✓", "0.44 vs 0.38", "fraction covered"), ("✓", "0.57 vs 0.51", "fraction covered")),
    ("Crown width", "backpack vs drone lidar", "✓ ≤ 10% apart   ✗ > 22%",
     ("✗", "21% apart", "crowns disagree"), ("✗", "20% apart", "crowns disagree")),
    ("Trunk diameter", "backpack lidar vs tape", "✓ ≤ 2 cm   ✗ > 4 cm",
     ("✗", "+34 cm", "too wide"), ("✗", "+27 cm", "too wide")),
]
B2_RH = 0.9
# pass-line key (ERROR_THRESHOLDS.md / poster v1.4 standards box), only rows that grade something on the map
STANDARDS = [
    ("Tree height vs hypsometer", "✓ ≤ 10% error   ~ 10–20%   ✗ > 20%", "USDA Forest Service field tolerance"),
    ("Finding trees", "✓ ≥ 90% found   ~ 70–90%   ✗ < 70%", "Hadas et al. 2018; Eysn et al. 2015"),
    ("Trunk diameter vs tape", "✓ ≤ 2 cm   ~ 2–4 cm   ✗ > 4 cm", "Liang et al. 2018; Bauwens et al. 2016"),
    ("GEDI height vs drone lidar", "same pass line as tree height", "USDA Forest Service field tolerance"),
    ("Canopy cover, backpack vs drone", "✓ ≤ 0.10 apart   ~ ≤ 0.20   ✗ > 0.20", "project 10% rule"),
    ("Crown width, backpack vs drone", "✓ ≤ 10% & CCC ≥ 0.95   ~ ≤ 22% & ≥ 0.90", "McBride 2005"),
]
OFFSET_PANELS = [Path(__file__).resolve().parents[2] / "results" / "cross_site" / "poster_figures" /
                 f"method_offsets_light_{i}.png" for i in (1, 2, 3)]   # poster_offset_chart.py --light
CHART_PANEL = "F4EFE0"   # v1.15: beige-white chart panel inside the light-green frame
CHART_BG, CHART_LINE = "F4EFE0", "16241B"   # v1.16: light-green boxes -> beige ivory   # v1.14: ~65% DCE6DA + 35% hero-tree green B9DC9C   # chart boxes = bottom-strip colour, dark forest-green 2.5 pt border (v1.8)
# light-card scheme shared by the chart boxes, the pass-line key and the tool-guide recommendations (v1.10)
L = {k: RGBColor.from_string(v) for k, v in dict(bg="F4EFE0", line="16241B", ink="1B2620", ink2="3F4A41",
                                                  accent="7A5C0C", dim="A3AE9F", tested="356B22").items()}
ON_LIGHT = {"F1F3EC": "1B2620", "B4BDAF": "3F4A41", "E6D3A3": "7A5C0C", "46574A": "8E9B8A",
            "A9D18E": "356B22", "E8CF7A": "7A5C0C"}          # dark-panel text colour -> light-card equivalent
GUIDE_NOTES = {   # v1.15: one short phrase per tool-guide card (the full wording is in the repository)
    "Tape or phone app": "within 2 cm of the tape", "Backpack or drone lidar": "agree within 0.06",
    "GEDI satellite": "built for tall forest", "Phone app": "about 0.4 m high", "Backpack lidar": "within 0.2 m of drone",
    "Drone lidar": "whole site in one flight", "All trees: ground methods or app": "lidar finds only about half",
    "Canopy trees only: lidar": "± 1.6 m", "Plot structure: 3-D camera": "records canopy layers",
    "Individual plants: close-range photos": "not yet tested"}
GUIDE_HEADS = {"What do you need to measure?": 28, "Tree height: how open is the stand?": 26, "Trunk diameter": 24,
               "Canopy cover": 24, "Tree height": 24, "Height across a region": 24, "Open stand, separate crowns": 22,
               "Tall stand, overlapping crowns": 22, "Closed, layered canopy": 22}
SECTION_LABELS = {"ABSTRACT", "INTRODUCTION", "METHODS · TOOLS COMPARED", "RESULTS", "RESULTS · CAPABILITY MAPS", "DISCUSSION"}
SECTION_TITLES = {"Above- and Below-Canopy Views", "Difference from Ground Measurements", "Key Measurement Capability by Site",
                  "Tool Selection Guide"}
METHODS_SIZES = {22.0: 28, 17.0: 21, 19.0: 24, 18.0: 22}   # tool name, description, rating, cost / legend
RESULTS_TINT, RESULTS_LINE = "36503F", "7C9784"   # results cards: one step lighter than the 2C3E33 panels
B2_ROWS = [
    ("✓", "Plant identity", "54 of 116 matched, within 0.25 m"),
    ("✓", "Plot structure", "canopy layering recorded"),
    ("✗", "Plant size", "height off by 71%"),
]


def box(sh, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, lw=1.0):
    s = sh.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.shadow.inherit = False
    return s


TEXTURES = POSTER / "assets" / "card_textures"


def texture_behind(sh, shape, vignette=0.5, stipple=1.0):
    """Put a hero-tree-style texture (poster_card_texture.py) exactly under `shape`; the shape keeps only its border."""
    from poster_card_texture import card_texture
    png = card_texture(shape.width / 914400, shape.height / 914400, TEXTURES, vignette=vignette, stipple=stipple)
    pic = sh.add_picture(str(png), shape.left, shape.top, shape.width, shape.height)
    pic.name = f"Texture {shape.name}"
    tree = shape._element.getparent()
    tree.remove(pic._element); tree.insert(tree.index(shape._element), pic._element)
    shape.fill.background()
    return pic


def text(sh, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE):
    """paras = [[(text, size, color, bold), ...], ...]"""
    t = sh.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for s, size, color, bold in runs:
            r = p.add_run(); r.text = s; f = r.font
            f.name = FONT; f.size = Pt(size); f.color.rgb = color; f.bold = bold
    return t


def main():
    prs = Presentation(SRC)
    slide = prs.slides[0]; sh = slide.shapes
    shapes = list(sh)
    by_name = {s.name: s for s in shapes}
    panel = by_name["Maps panel"]; b2 = by_name["Biosphere 2 box"]
    assert abs(panel.top / 914400 - 27.1) < 0.05, "Maps panel moved; check the layout before running"

    # 1. remove the old ranked rows, legend, standards box and the B2 rows (inside the panel, below the title)
    def inside(s, x0, y0, x1, y1):
        cx = (s.left + s.width / 2) / 914400; cy = (s.top + s.height / 2) / 914400
        return x0 <= cx <= x1 and y0 <= cy <= y1
    keep = {"Maps panel", "Biosphere 2 box", "B2 whole-biome coffee", "B2 close-range coffee"}
    drop = []
    for s in shapes:
        if s.name in keep:
            continue
        if inside(s, 1.2, 28.3, 24.3, 41.5):
            t = s.text_frame.text if s.has_text_frame else ""
            if t.startswith("Point Cloud Rendering") or t.startswith("Close-range Photo") or t.startswith("Key Limit"):
                continue
            drop.append(s)
    for s in drop:
        s._element.getparent().remove(s._element)
    print(f"removed {len(drop)} shapes from the capability map")

    # title
    for s in sh:
        if s.has_text_frame and s.text_frame.text.startswith("Ranked Measurement Capability"):
            r = s.text_frame.paragraphs[0].runs
            r[0].text = "Key Measurement Capability by Site"
            for extra in r[1:]:
                extra.text = ""

    # 2. legend (one line, large)
    for x, w, sym, label, col in ((1.5, 4.6, "✓", "meets the field standard", C["pass_"]),
                                  (6.4, 2.1, "~", "near it", C["near"]), (8.8, 2.4, "✗", "misses it", C["miss"])):
        box(sh, x, 28.55, 0.42, 0.42, fill=col, line=C["dark"])
        text(sh, x + 0.47, 28.45, w, 0.62, [[(f"{sym} {label}", 22, C["white"], False)]])
    x = 11.9
    text(sh, x, 28.45, 24.3 - x, 0.62,
         [[("Full results + standards: scan the QR code", 22, C["gold"], False)]])

    # 3a. pass-line key with sources, only for the measurements on the map (full table: QR / docs/STANDARDS.md)
    kx, ky, kw, kh = 1.38, 29.2, 22.74, 2.8
    box(sh, kx, ky, kw, kh, fill=L["bg"], line=L["line"], lw=3.5)
    text(sh, kx + 0.15, ky + 0.05, kw - 0.3, 0.5,
         [[("PASS LINES USED ON THIS MAP", 22, L["accent"], True), ("    ✓ meets  ·  ~ near  ·  ✗ misses  ·  source in ochre",
                                                                19, L["ink2"], False)]], anchor=MSO_ANCHOR.TOP)
    cw = (kw - 0.3) / 3
    for i, (name, rule, src) in enumerate(STANDARDS):
        bx_, by_ = kx + 0.15 + (i % 3) * cw, ky + 0.6 + (i // 3) * 1.08
        text(sh, bx_, by_, cw - 0.1, 1.04, [[(name, 22, L["ink"], True)], [(rule, 21, L["ink"], False)],
                                            [(src, 19, L["accent"], False)]], anchor=MSO_ANCHOR.TOP)

    # 3b. grid: measurement | orchard | arboretum
    gx, gy = 1.5, ky + kh + 0.15
    wm, ws, gap = 6.15, 4.2, 0.08
    xo = gx + wm + gap; xa = xo + ws + gap
    hh = 0.95
    box(sh, gx, gy, wm, hh, fill=C["dark"], line=C["border"])
    text(sh, gx + 0.1, gy, wm - 0.2, hh, [[("MEASUREMENT (TOOL)", 20, C["gold"], True)]])
    for xx, head, sub in ((xo, "LEMON ORCHARD", "open · ~3 m trees"), (xa, "ARBORETUM", "dense · varied height")):
        box(sh, xx, gy, ws, hh, fill=C["dark"], line=C["border"])
        text(sh, xx, gy, ws, hh, [[(head, 22, C["gold"], True)], [(sub, 18, C["muted"], False)]],
             align=PP_ALIGN.CENTER)
    rh, rg = 1.11, 0.06
    y = gy + hh + rg
    for name, tool, rule, orch, arb in ROWS:
        box(sh, gx, y, wm, rh, fill=None, line=C["border"])
        text(sh, gx + 0.15, y, wm - 0.25, rh, [[(name, 28, C["white"], True)], [(tool, 21, C["muted"], False)]])
        for xx, (sym, big, small) in ((xo, orch), (xa, arb)):
            box(sh, xx, y, ws, rh, fill=CLS[sym], line=C["dark"])
            text(sh, xx, y, ws, rh, [[(f"{sym} {big}", 32, C["ink"], True)], [(small, 18, C["ink"], False)]],
                 align=PP_ALIGN.CENTER)
        y += rh + rg
    print(f"grid ends at y = {y - rg:.2f} in (panel bottom 41.50)")

    # 4. Biosphere 2 box: header + 3 key rows, then the two images and the key-limit note
    bx, bw = b2.left / 914400 + 0.12, b2.width / 914400 - 0.24
    b2.top = Inches(gy - 0.12); b2.height = Inches(41.35 - (gy - 0.12))
    box(sh, bx, gy, bw, hh, fill=C["dark"], line=C["border"])
    text(sh, bx, gy, bw, hh, [[("BIOSPHERE 2 RAINFOREST", 22, C["gold"], True)],
                              [("separate study · 3-D camera", 18, C["muted"], False)]], align=PP_ALIGN.CENTER)
    y = gy + hh + rg
    for sym, name, val in B2_ROWS:
        box(sh, bx, y, bw, B2_RH, fill=None, line=C["border"])
        box(sh, bx + 0.15, y + (B2_RH - 0.45) / 2, 0.45, 0.45, fill=CLS[sym], line=C["dark"])
        text(sh, bx + 0.7, y, bw - 0.8, B2_RH, [[(f"{sym} {name}", 26, C["white"], True)], [(val, 19, C["muted"], False)]])
        y += B2_RH + rg
    # move images + captions + key limit up under the rows
    dy = None
    for s in list(sh):
        nm = s.name; t = s.text_frame.text if s.has_text_frame else ""
        if nm in ("B2 whole-biome coffee", "B2 close-range coffee") or t.startswith(("Point Cloud Rendering", "Close-range Photo", "Key Limit")):
            if dy is None:
                dy = (y + 0.15) - 36.0   # images sat at y = 36.0 in v1.4
            s.top = Inches(s.top / 914400 + dy)
    print(f"B2 rows end at {y:.2f}; images moved by {dy:+.2f} in")

    # 5. footer: replace the QR placeholder with the real code + a short caption
    for s in list(sh):
        t = s.text_frame.text if s.has_text_frame else ""
        if t.startswith("QR code:") or (s.name == "Rectangle 290"):
            s._element.getparent().remove(s._element)
    q = 2.05
    sh.add_picture(str(QR), Inches(44.0 - q - 0.12), Inches(41.65 + (2.35 - q) / 2), Inches(q), Inches(q)).name = "QR repository"
    text(sh, 40.45, 41.75, 1.35, 2.15, [[("Scan for", 15, C["ink"], True)], [("scripts,", 15, C["ink"], False)],
                                        [("data and", 15, C["ink"], False)], [("more", 15, C["ink"], False)],
                                        [("graphics", 15, C["ink"], False)]], align=PP_ALIGN.RIGHT)

    # 6. references: say where the standards went and credit Claude Code
    for s in sh:
        if s.has_text_frame and s.text_frame.text.startswith("Acknowledgments"):
            paras = s.text_frame.paragraphs
            last = paras[-1].runs[-1]
            if "Claude Code" not in s.text_frame.text:
                r = paras[-1].add_run()
                r.text = (" Analysis scripts written with assistance from Claude Code (Anthropic). Full standards table, "
                          f"scripts and data: {REPO_URL}.")
                f = r.font; f.name = FONT; f.size = last.font.size; f.color.rgb = last.font.color.rgb
            s.width = Inches(40.35 - s.left / 914400)

    # 7. results cards (above/below-canopy views + difference from ground): own tint to break up the poster
    n = 0
    for s in sh:
        if s.name == "Card Results":
            s.fill.solid(); s.fill.fore_color.rgb = RGBColor.from_string(RESULTS_TINT)
            s.line.color.rgb = RGBColor.from_string(RESULTS_LINE); n += 1
    assert n == 2, f"expected 2 results cards, found {n}"
    panel.fill.solid(); panel.fill.fore_color.rgb = RGBColor.from_string(RESULTS_TINT)   # all three results panels match
    panel.line.color.rgb = RGBColor.from_string(RESULTS_LINE)

    # 9. tool selection guide: recommendation boxes become light cards (tested = solid dark green, predicted = dashed ochre)
    from pptx.enum.dml import MSO_LINE_DASH_STYLE
    guide = by_name["Decision tree panel"]
    gx0, gy0 = guide.left / 914400, guide.top / 914400
    gx1, gy1 = gx0 + guide.width / 914400, gy0 + guide.height / 914400
    cards, card_shapes = [], []
    for s in sh:
        x, y = s.left / 914400, s.top / 914400
        if s.shape_type == 1 and s is not guide and gx0 <= x <= gx1 and gy0 <= y <= gy1 and s.fill.type == 1                 and str(s.fill.fore_color.rgb) == "1B2620":
            predicted = str(s.line.color.rgb) == "E8CF7A"
            s.fill.fore_color.rgb = L["bg"]
            s.line.color.rgb = L["accent"] if predicted else L["line"]; s.line.width = Pt(3.5)
            if predicted:
                s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            cards.append((x, y, x + s.width / 914400, y + s.height / 914400)); card_shapes.append(s)
    for s in sh:   # recolour the text sitting on those cards
        if not s.has_text_frame:
            continue
        cx, cy = (s.left + s.width / 2) / 914400, (s.top + s.height / 2) / 914400
        if any(a <= cx <= c and b <= cy <= d for a, b, c, d in cards):
            for p in s.text_frame.paragraphs:
                for r in p.runs:
                    try:
                        old_c = str(r.font.color.rgb)
                    except AttributeError:
                        continue
                    if old_c in ON_LIGHT:
                        r.font.color.rgb = RGBColor.from_string(ON_LIGHT[old_c])
    print(f"tool guide: {len(cards)} recommendation boxes recoloured")



    # 8. difference-from-ground: three light "spreadsheet" panels, one box each, replacing the single dark chart
    old = [s for s in sh if s.name in ("Offset chart", "Offset legend colours")]
    assert len(old) == 2, "offset chart / colour legend not found"
    ox, oy = next(s for s in old if s.name == "Offset chart").left / 914400, 19.45
    for s in old:
        s._element.getparent().remove(s._element)
    pw, ph, pg = 9.17, 7.0, 0.3
    for i, png in enumerate(OFFSET_PANELS):
        x0 = ox + i * (pw + pg)
        box(sh, x0, oy, pw, ph, fill=RGBColor.from_string(CHART_BG), line=RGBColor.from_string(CHART_LINE), lw=5)
        fr = 0.3   # light-green frame width; the chart itself sits on beige-white
        box(sh, x0 + fr, oy + fr, pw - 2 * fr, ph - 2 * fr, fill=RGBColor.from_string(CHART_PANEL), line=None)
        sh.add_picture(str(png), Inches(x0 + fr + 0.08), Inches(oy + fr + 0.08), Inches(pw - 2 * fr - 0.16),
                       Inches(ph - 2 * fr - 0.16)).name = f"Offset panel {i + 1}"
    for s in sh:   # symbol legend: the band glyph takes the band colour now drawn on the light panels
        if s.name == "Offset legend symbols":
            for p in s.text_frame.paragraphs:
                for r in p.runs:
                    if r.text == "▌":
                        r.font.color.rgb = RGBColor.from_string("A9BC9C")

    # 9b. tool guide cards: tool name, ratings, one short phrase; much larger type (v1.15)
    for s in sh:
        if not s.has_text_frame:
            continue
        cx, cy = (s.left + s.width / 2) / 914400, (s.top + s.height / 2) / 914400
        if not any(a <= cx <= c and b <= cy <= d for a, b, c, d in cards):
            continue
        runs = [r for p in s.text_frame.paragraphs for r in p.runs]
        if len(runs) < 3:
            continue
        glyph, name = runs[0], runs[1]
        key = name.text.strip()
        note = GUIDE_NOTES.get(key)
        assert note, f"no short note for tool-guide card {key!r}"
        rating = [(r.text, r.font.color.rgb, r.font.bold) for r in runs[2:] if not r.text.startswith("\n")]
        gcol = glyph.font.color.rgb
        tf = s.text_frame
        for p in list(tf.paragraphs)[1:]:
            p._p.getparent().remove(p._p)
        p0 = tf.paragraphs[0]
        for r in list(p0.runs):
            r._r.getparent().remove(r._r)
        def add(p, t, size, col, bold=False):
            r = p.add_run(); r.text = t; f = r.font; f.name = FONT; f.size = Pt(size); f.color.rgb = col; f.bold = bold
        add(p0, glyph.text, 24, gcol); add(p0, key, 26, L["ink"], True)
        p1 = tf.add_paragraph()
        for t, col, b in rating:
            add(p1, t, 24, col, bool(b))
        p2 = tf.add_paragraph(); add(p2, note, 22, L["ink2"])
    # question / category boxes of the guide: larger type
    for s in sh:
        if s.has_text_frame and s.text_frame.text.strip() in GUIDE_HEADS:
            for r in (r for p in s.text_frame.paragraphs for r in p.runs):
                r.font.size = Pt(GUIDE_HEADS[s.text_frame.text.strip()])

    # 11. larger type across the board (v1.15): section labels, section titles, methods band, legends
    for s in sh:
        if not s.has_text_frame:
            continue
        t = s.text_frame.text.strip()
        rs = [r for p in s.text_frame.paragraphs for r in p.runs]
        top = s.top / 914400
        if t in SECTION_LABELS:
            for r in rs: r.font.size = Pt(26)
            s.top = Inches(top - 0.05)
        elif t in SECTION_TITLES:
            for r in rs: r.font.size = Pt(36)
        elif 14.0 <= top <= 17.2 and 1.2 <= s.left / 914400 <= 42.8:      # methods · tools compared band
            for r in rs:
                if r.font.size is None:
                    continue
                old = r.font.size.pt
                r.font.size = Pt(METHODS_SIZES.get(old, old))
            if s.name == "Tools legend":
                pass
            elif t.startswith(("$", "free")) and "●" in t:      # rating line
                s.top = Inches(16.05)
            elif rs and rs[0].font.size and rs[0].font.size.pt == 22 and top > 16.5:   # cost line
                s.top = Inches(16.55)
        elif s.name in ("Offset legend symbols", "Figure 1 caption") or t.startswith(("■ tested at these sites", "■ ")) and 28.3 < top < 28.7:
            for r in rs:
                if r.font.size and r.font.size.pt < 19:
                    r.font.size = Pt(r.font.size.pt + 3)
            if 28.3 < top < 28.7:
                s.top = Inches(28.55)
            if s.name == "Offset legend symbols":      # larger legend: start further left so it ends inside the card
                s.left = Inches(24.0)

    prs.save(DST)
    print("saved", DST)


if __name__ == "__main__":
    main()
