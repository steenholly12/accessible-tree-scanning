"""Poster v1.18: small edits ON v1.17 (keeps everything in it). 2026-12-03.

  1  header: final presentation number B13B-2195 and abstract ID 2077808
  2  difference-from-ground charts: one-sentence captions, full-height plots (poster_offset_chart.py --pct)
  3  tool guide: every card centred like the author's "Tape or phone app" card (text centred, box centred in the card)
  4  capability map: back to check / cross, drawn in a clean symbol font (Segoe UI Symbol, bold) instead of the
     Times fallback glyphs: ✓ meets, ~ near, ✕ misses

    py poster_v118_edits.py
"""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from poster_v117_edits import EMU, FIGS, GUIDE_CARD_NAMES, POSTER, geo, replace_picture, runs_of

SRC = POSTER / "AGU2026_poster_v1.17.pptx"
DST = POSTER / "AGU2026_poster_v1.18.pptx"
HEADER = "AGU FALL MEETING 2026  ·  B13B-2195  ·  ABSTRACT ID 2077808"
SYM = {"●": "✓", "◐": "~", "○": "✕"}
SYM_FONT = "Segoe UI Symbol"


def split_symbols(run):
    """Split a run so every symbol becomes its own bold run in SYM_FONT; returns the number of symbols."""
    t = run.text
    if not any(c in SYM for c in t):
        return 0
    parts, cur = [], ""
    for c in t:
        if c in SYM:
            if cur:
                parts.append((cur, False))
            parts.append((SYM[c], True)); cur = ""
        else:
            cur += c
    if cur:
        parts.append((cur, False))
    r_el = run._r
    for text, is_sym in parts:
        new = copy.deepcopy(r_el)
        r_el.addprevious(new)
        new_t = new.find("{http://schemas.openxmlformats.org/drawingml/2006/main}t")
        new_t.text = text
        if is_sym:
            rpr = new.get_or_add_rPr()
            rpr.set("b", "1")
            for tag in ("latin", "ea", "cs", "sym"):
                el = rpr.find(f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}")
                if el is None:
                    el = rpr.makeelement(f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}", {})
                    rpr.append(el)
                el.set("typeface", SYM_FONT)
    r_el.getparent().remove(r_el)
    return sum(1 for _, s in parts if s)


def main():
    prs = Presentation(SRC)
    sh = prs.slides[0].shapes
    text = lambda s: s.text_frame.text.strip() if s.has_text_frame else ""
    by_name = {}
    for s in sh:
        by_name.setdefault(s.name, s)

    # 1. header
    hdr = next(s for s in sh if text(s).startswith("AGU FALL MEETING 2026"))
    rs = runs_of(hdr); rs[0].text = HEADER
    for r in rs[1:]:
        r.text = ""

    # 2. charts
    for i in (1, 2, 3):
        replace_picture(sh, by_name[f"Offset panel {i}"], FIGS / f"method_offsets_pct_{i}.png", f"Offset panel {i}")

    # 3. tool guide cards centred, like the author's "Tape or phone app" card
    guide = by_name["Decision tree panel"]; gx, gy, gw, gh = geo(guide)
    cards = [s for s in sh if s.shape_type == 1 and s is not guide and s.fill.type == 1
             and str(s.fill.fore_color.rgb) == "D0E2C4" and gx <= s.left / EMU <= gx + gw and gy <= s.top / EMU <= gy + gh]
    n = 0
    for s in sh:
        rs = runs_of(s) if s.has_text_frame else []
        if len(rs) < 2 or rs[1].text.strip() not in GUIDE_CARD_NAMES:
            continue
        cx, cy = (s.left + s.width / 2) / EMU, (s.top + s.height / 2) / EMU
        if not (gx <= cx <= gx + gw and gy <= cy <= gy + gh):
            print("  skipped (outside the guide):", repr(s.text_frame.text[:40]), round(cx, 1), round(cy, 1))
            continue
        card = min(cards, key=lambda c: (geo(c)[0] + geo(c)[2] / 2 - cx) ** 2 + (geo(c)[1] + geo(c)[3] / 2 - cy) ** 2)
        tf = s.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in tf.paragraphs:
            p.alignment = PP_ALIGN.CENTER
        s.left = card.left + (card.width - s.width) // 2          # text box centred in its card
        s.top = card.top + (card.height - s.height) // 2
        n += 1
    print("guide cards centred:", n)

    # 4. symbols back to check / cross, in a clean symbol font
    panel = by_name["Maps panel"]; px, py, pw, ph = geo(panel)
    k = 0
    for s in sh:
        if not s.has_text_frame:
            continue
        x, y = s.left / EMU, s.top / EMU
        if px <= x <= px + pw and py <= y <= py + ph:
            for r in runs_of(s):
                k += split_symbols(r)
    print("symbols replaced:", k)

    prs.save(DST)
    print("saved", DST)


if __name__ == "__main__":
    main()
