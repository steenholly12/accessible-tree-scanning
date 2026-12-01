"""Poster v1.5: simplified capability map (7 key rows, both Cal Poly sites side by side, large type),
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
DST = POSTER / "AGU2026_poster_v1.5.pptx"
QR = POSTER / "assets" / "qr_repo.png"
REPO_URL = "github.com/steenholly12/accessible-tree-scanning"

FONT = "Times New Roman"
C = {k: RGBColor.from_string(v) for k, v in dict(
    panel="2C3E33", dark="1B2620", box="22332A", border="5E7866", gold="E6D3A3", white="F1F3EC",
    muted="B4BDAF", pass_="A9CF8C", near="EBD07A", miss="D4A99C", info="DCE6EC", ink="1B2620").items()}
CLS = {"✓": C["pass_"], "~": C["near"], "✗": C["miss"]}

# 7 key measurements. Values are the ones already on poster v1.4 (class_table.csv / method_offsets.json).
ROWS = [
    ("Finding trees", "drone lidar", ("✓", "99%", "of 119 trees"), ("✗", "57%", "of 46 trees")),
    ("Tree height", "phone app", ("~", "+0.44 m", "± 0.30 m vs hypsometer"), ("✓", "+0.32 m", "± 0.48 m vs hypsometer")),
    ("Tree height", "drone lidar", ("~", "+0.50 m", "± 0.22 m vs hypsometer"), ("~", "+0.47 m", "± 1.58 m vs hypsometer")),
    ("Tree height", "GEDI satellite", ("✗", "r = 0.03", "vs drone height"), ("✗", "r = −0.35", "vs drone height")),
    ("Canopy cover", "backpack vs drone lidar", ("✓", "0.44 vs 0.38", "fraction covered"), ("✓", "0.57 vs 0.51", "fraction covered")),
    ("Crown width", "backpack vs drone lidar", ("✗", "21% apart", "crowns disagree"), ("✗", "20% apart", "crowns disagree")),
    ("Trunk diameter", "backpack lidar", ("✗", "+34 cm", "vs tape"), ("✗", "+27 cm", "vs tape")),
]
B2_ROWS = [
    ("✓", "Finding plants", "54 of 116 coffee plants, within 0.25 m"),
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

    # 3. grid: measurement | orchard | arboretum
    gx, gy = 1.5, 29.3
    wm, ws, gap = 6.15, 4.2, 0.08
    xo = gx + wm + gap; xa = xo + ws + gap
    hh = 0.95
    box(sh, gx, gy, wm, hh, fill=C["dark"], line=C["border"])
    text(sh, gx + 0.1, gy, wm - 0.2, hh, [[("MEASUREMENT (TOOL)", 20, C["gold"], True)]])
    for xx, head, sub in ((xo, "LEMON ORCHARD", "open · ~3 m trees"), (xa, "ARBORETUM", "dense · varied height")):
        box(sh, xx, gy, ws, hh, fill=C["dark"], line=C["border"])
        text(sh, xx, gy, ws, hh, [[(head, 22, C["gold"], True)], [(sub, 18, C["muted"], False)]],
             align=PP_ALIGN.CENTER)
    rh, rg = 1.52, 0.06
    y = gy + hh + rg
    for name, tool, orch, arb in ROWS:
        box(sh, gx, y, wm, rh, fill=None, line=C["border"])
        text(sh, gx + 0.15, y, wm - 0.25, rh, [[(name, 30, C["white"], True)], [(tool, 22, C["muted"], False)]])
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
        box(sh, bx, y, bw, 1.25, fill=None, line=C["border"])
        box(sh, bx + 0.15, y + 0.4, 0.45, 0.45, fill=CLS[sym], line=C["dark"])
        text(sh, bx + 0.7, y, bw - 0.8, 1.25, [[(f"{sym} {name}", 26, C["white"], True)], [(val, 19, C["muted"], False)]])
        y += 1.25 + rg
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

    prs.save(DST)
    print("saved", DST)


if __name__ == "__main__":
    main()
