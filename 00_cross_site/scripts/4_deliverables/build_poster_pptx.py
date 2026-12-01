"""AGU 2026 poster as an editable PowerPoint file (44 x 44 in, one slide). v5, 2026-11-17.

WHY (author requests):
  v1  editable PowerPoint, styled after the author's Pinterest board (poster references: https://pin.it/1vI63g2tO).
  v2  one palette, tool pictures, Times New Roman, introduction, clearer sections.
  v3  finding-style title, no rounded corners, slow gradient, no numbered headings, no giant word, real tool photos,
      Biosphere 2 results, capability map by stand type, more results and discussion.
  v4  the board's look: dark forest field, big hero tree, white type, lime / cream / soft yellow (not orange/teal),
      method as a list, Biosphere 2 point clouds, question title.
  v5  the independent audit of 2026-11-16 (docs/3_tasks/session_notes/2026-11-16_independent_audit.md):
      - wording corrections F1 F2 F4 F5 F8 F9 (GEDI r and constant-predictor RMSE are now COMPUTED here from
        gedi_shots.csv, not typed);
      - body text >= 24 pt, captions >= 18 pt, section labels >= 20 pt (was 13-22 pt on a 44 in board);
      - less near-black: charcoal-green field, edged cards, a cream band behind the capability map, a site photo;
      - the capability map larger, FAIL in a visible colour, the height row shows offset +/- scatter instead of a
        class word (one shared offset decides every height class at the orchard: audit F3), plus the offset chart;
      - the Working Trees phone app as a fifth tool and a map column (EXPLORATORY, post hoc: PREREGISTRATION s13
        2026-11-16; numbers from results/cross_site/method_offsets.json, 14_app_vs_field.py);
      - the two "found" numbers explained; foliage-height diversity explained; pictures over text.
      Still: no rounded corners anywhere.

Numbers: capability-map classes from results/cross_site/class_table.csv (a missing row stops the build); app and
height offsets from method_offsets.json; Biosphere 2 from 01_rainforest_B2/9_slo_extension/b2_summary.json; GEDI from
each site's gedi_shots.csv; the own-crown numbers from the Arboretum result files (pilot plot 5 excluded).
Pictures: poster_figures_print.py and poster_offset_chart.py (run both first).

USAGE: py build_poster_pptx.py   -> 00_cross_site/results/cross_site/poster/AGU2026_poster_v14.pptx (draft 2b)
"""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.chart.data import XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]                                   # BiosphereProj_Steen
RES = ROOT / "00_cross_site" / "results" / "cross_site"
FIG = RES / "poster_figures"
OUTD = RES / "poster"
ASSETS = OUTD / "assets"
ARB = ROOT / "03_arboretum" / "results" / "2_analysis"
GEDI = {"Bartleson": ROOT / "02_orchard_Bartleson" / "results" / "2_analysis" / "gedi" / "gedi_shots.csv",
        "Arboretum": ARB / "gedi" / "gedi_shots.csv"}
CLASS_TABLE = RES / "class_table.csv"
OFFSETS = RES / "method_offsets.json"
B2 = ROOT / "01_rainforest_B2" / "9_slo_extension" / "b2_summary.json"
PILOT = {"5"}
# Biosphere 2 Fig 5 (01_rainforest_B2 Poster_Captions_FINAL_2026-07-30.md): near-canopy foliage fraction 1-8 m above
# each 1 m light sensor (scan) and measured understory PAR (umol m-2 s-1), 3 clean towers, June-July 2026
B2_LIGHT = [("Northeast", 0.22, 99.5), ("Northwest", 0.34, 16.5), ("South", 0.52, 5.1)]

# ---------------------------------------------------------------- palette (v5: lighter charcoal-green)
BG_TOP, BG_BOT = "1B2722", "2B4535"                      # charcoal -> forest green (mean luminance up from v4)
CARD, EDGE = "2C3E33", "5E7866"                          # cards with a visible edge
TXT, TXT2, MUTED, HAIR = "F1F3EC", "B4BDAF", "8A9587", "46574A"
LIME, CREAM, YELLOW, SAGE = "A9D18E", "EDE3C4", "E8CF7A", "8FA58C"
SAND = "E6D3A3"                                          # headings
BAND, BAND_INK, BAND_INK2 = "EAE2C8", "1B231E", "4D5A50"  # cream band behind the capability map
M_PASS, M_MARG, M_FAIL, M_DESC, M_NUM = "A9CF8C", "EBD07A", "D4A99C", "DDD6C1", "F7F3E7"
FONT = "Times New Roman"


def rgb(h):
    return RGBColor.from_string(h)


# ---------------------------------------------------------------- helpers (every shape is square-cornered)
def text(sl, x, y, w, h, runs, size=24, color=TXT, bold=False, italic=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=None, line=1.0, after=0, name=None):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {overrides})."""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = line; p.space_after = Pt(after)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run(); r.text = t; f = r.font
            f.size = Pt(o.get("size", size)); f.name = FONT; f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic); f.color.rgb = rgb(o.get("color", color))
            sp = o.get("spacing", spacing)
            if sp is not None:
                r._r.get_or_add_rPr().set("spc", str(int(sp * 100)))
            if o.get("sup"):
                r._r.get_or_add_rPr().set("baseline", "30000")
    return tb


# ---------------------------------------------------------------- draft 2: cost / access / skill ratings
# Our rating, not a measured result: access = how easy the tool is to get and use on site (more = easier);
# skill = training needed to collect and process the data (more = more training).
RATE = {"Phone app": (1, 3, 1), "3-D camera": (2, 2, 2), "Walked lidar": (2, 1, 3), "Drone lidar": (3, 1, 3),
        "GEDI": (0, 2, 2), "By hand": (1, 3, 2), "Ground methods": (1, 3, 2),
        "Close-range photos": (1, 3, 2)}
COST = {0: "free", 1: "$", 2: "$$", 3: "$$$"}


def rating_runs(name, size=None, on=None, off=None):
    """[(text, overrides)] for '$$  ●●○  ▲▲▲': filled marks bright, empty marks dim."""
    c, a, s = RATE[name]; on = on or TXT; off = off or HAIR
    o = lambda col, b=False: dict(color=col, bold=b, **({"size": size} if size else {}))
    return [(COST[c] + "   ", o(SAND, True)), ("●" * a, o(on)), ("●" * (3 - a), o(off)), ("   ", o(on)),
            ("▲" * s, o(on)), ("▲" * (3 - s), o(off))]


def box(sl, x, y, w, h, fill=None, line=None, lw=1.0, dash=False, alpha=None, name=None):
    shp = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            clr = shp.fill._xPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
            clr.append(clr.makeelement(qn("a:alpha"), {"val": str(int(alpha * 1000))}))
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line); shp.line.width = Pt(lw)
        if dash:
            shp.line.dash_style = MSO_LINE.DASH
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    if name:
        shp.name = name
    return shp


def key(sl, x, y, d, col):
    return box(sl, x, y, d, d, fill=col)


def connector(sl, x1, y1, x2, y2, color, w=1.0):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(w)
    return c


def label(sl, x, y, w, s, title=None, tsize=32, col=SAND, tcol=TXT):
    """Section head: spaced label (20 pt) then a title line. No numbers."""
    text(sl, x, y, w, 0.4, s.upper(), size=20, color=col, bold=True, spacing=3)
    if title:
        text(sl, x, y + 0.45, w, 0.7, title, size=tsize, color=tcol)
        return y + 0.45 + tsize / 72 * 1.2 + 0.15
    return y + 0.55


def card(sl, x, y, w, h, s, title=None, name=None, tsize=32):
    box(sl, x, y, w, h, fill=CARD, line=EDGE, lw=1.0, name=name or f"Card {s}")
    return label(sl, x + 0.4, y + 0.3, w - 0.8, s, title, tsize=tsize)


def picture(sl, path, x, y, w=None, h=None, crop_to=None, focus=(0.5, 0.5), name=None):
    pic = sl.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if crop_to:                                          # crop to aspect w/h around a focus point (fractions)
        W, H = Image.open(path).size; have = W / H
        if have > crop_to:
            keep = crop_to / have; l = min(max(focus[0] - keep / 2, 0), 1 - keep)
            pic.crop_left = l; pic.crop_right = 1 - keep - l
        else:
            keep = have / crop_to; t = min(max(focus[1] - keep / 2, 0), 1 - keep)
            pic.crop_top = t; pic.crop_bottom = 1 - keep - t
    if name:
        pic.name = name
    return pic


def fit(path, w=None, h=None):
    W, H = Image.open(path).size
    return (w, w * H / W) if w else (h * W / H, h)


def table(sl, x, y, widths, heights, name):
    t = sl.shapes.add_table(len(heights), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights)))
    t.name = name; tb = t.table
    for j, wd in enumerate(widths):
        tb.columns[j].width = Inches(wd)
    for i, h in enumerate(heights):
        tb.rows[i].height = Inches(h)
    tp = tb._tbl.tblPr; tp.set("firstRow", "0"); tp.set("bandRow", "0")
    return tb


def cell(tb, i, j, runs, size=18, fill=BAND, color=BAND_INK, align=PP_ALIGN.CENTER, bold=False, italic=False,
         border=BAND, bw=3.0):
    c = tb.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = rgb(fill)
    c.margin_left = c.margin_right = Inches(0.06); c.margin_top = c.margin_bottom = Inches(0.0)
    c.vertical_anchor = MSO_ANCHOR.MIDDLE
    tcPr = c._tc.get_or_add_tcPr()                       # thick borders in the band colour = square gaps
    for k, tag_ in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):   # schema order: lnL, lnR, lnT, lnB, then fill
        old = tcPr.find(qn(tag_))
        if old is not None:
            tcPr.remove(old)
        ln = tcPr.makeelement(qn(tag_), {"w": str(int(Pt(bw))), "cmpd": "sng"})
        sf = ln.makeelement(qn("a:solidFill"), {}); sf.append(sf.makeelement(qn("a:srgbClr"), {"val": border}))
        ln.append(sf); tcPr.insert(k, ln)
    p = c.text_frame.paragraphs[0]; p.alignment = align
    for t, o in ([(runs, {})] if isinstance(runs, str) else runs):
        r = p.add_run(); r.text = t; f = r.font
        f.size = Pt(o.get("size", size)); f.name = FONT; f.bold = o.get("bold", bold)
        f.italic = o.get("italic", italic); f.color.rgb = rgb(o.get("color", color))
    return c


def square_chart(chart):
    """OOXML defaults a chart to rounded corners when <c:roundedCorners> is absent: force square."""
    cs = chart._chartSpace
    rc = cs.find(qn("c:roundedCorners"))
    if rc is None:
        rc = cs.makeelement(qn("c:roundedCorners"), {})
        anchor = cs.find(qn("c:lang")) if cs.find(qn("c:lang")) is not None else cs.find(qn("c:date1904"))
        if anchor is not None:
            anchor.addnext(rc)
        else:
            cs.insert(0, rc)
    rc.set("val", "0")


def tree_species(label):
    """Species of a surveyed Arboretum tree from the frozen field list (common name for the poster)."""
    common = {"Pinus canariensis": "Canary Island pine"}
    f = ROOT / "00_cross_site" / "results" / "0_setup" / "field_trees_arboretum_frozen.csv"
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r["label"] == label:
            sp = r["species"].strip()
            return f"{common.get(sp, sp)} ({sp})" if sp in common else sp
    return ""


def background(path, n=1600):
    """Charcoal at the top easing into forest green, with a faint green light behind the hero tree."""
    a = np.array([int(BG_TOP[i:i + 2], 16) for i in (0, 2, 4)], float)
    b = np.array([int(BG_BOT[i:i + 2], 16) for i in (0, 2, 4)], float)
    s = np.linspace(0, 1, n); s = (0.5 - 0.5 * np.cos(np.pi * s)) ** 0.9
    col = a[None, :] * (1 - s[:, None]) + b[None, :] * s[:, None]
    img = np.repeat(col[:, None, :], n, axis=1)
    yy, xx = np.mgrid[0:n, 0:n] / n
    glow = np.exp(-(((xx - 0.79) / 0.20) ** 2 + ((yy - 0.20) / 0.20) ** 2))[..., None]
    img = img + glow * np.array([12, 26, 14])
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path)


def own_crown_values():
    h = {r["label"]: r for r in csv.DictReader(open(ARB / "all_trees" / "height_per_tree.csv"))}
    o = {r["label"]: r for r in csv.DictReader(open(ARB / "own_crown" / "own_crown_per_tree.csv"))}
    ok = lambda v: v not in ("", "nan", None) and np.isfinite(float(v))
    use = [k for k, r in h.items() if r["footprint"] not in PILOT and ok(r["h_drone"]) and ok(r["h_field"])]
    own = [k for k in use if k in o and o[k]["status"] == "own crown" and ok(o[k]["h_drone_own"])]
    hid = [k for k in use if k not in own]
    err = lambda ks, col, src: float(np.mean([float(src[k][col]) - float(h[k]["h_field"]) for k in ks]))
    v = dict(n_all=len(use), n_hidden=len(hid), hidden_circle=err(hid, "h_drone", h),
             n_own=len(own), own_circle=err(own, "h_drone", h), own_owncrown=err(own, "h_drone_own", o))
    print("own crown:", {k: round(x, 2) if isinstance(x, float) else x for k, x in v.items()})
    return v


def gedi_stats(site):
    """Audit F1: RH98 vs drone P98 on the quality power-beam shots (tall shots excluded, as in 07), plus the RMSE a
    constant (mean RH98 for every shot) would get. Bartleson: power beams; Arboretum (5 shots): all non-tall shots."""
    rows = [r for r in csv.DictReader(open(GEDI[site])) if r["quality"] == "True" and r["tall_shot"] == "False"
            and r["drone_p98"] not in ("", "nan")]
    if site == "Bartleson":
        rows = [r for r in rows if r["beam_type"] == "power"]
    a = np.array([float(r["rh98"]) for r in rows]); b = np.array([float(r["drone_p98"]) for r in rows])
    v = dict(n=len(rows), r=float(np.corrcoef(a, b)[0, 1]), rmse=float(np.sqrt(np.mean((a - b) ** 2))),
             const=float(np.sqrt(np.mean((a.mean() - b) ** 2))))
    print("GEDI", site, {k: round(x, 3) if isinstance(x, float) else x for k, x in v.items()})
    return v


# ---------------------------------------------------------------- capability map
APP = "Working Trees app"
MAP_COLS = [("LEMON ORCHARD · OPEN", "Bartleson", [("App†", APP), ("Drone", "Drone lidar"), ("Backpack", "Ouster backpack"),
                                                  ("Backpack vs drone", "Ouster vs drone"), ("GEDI", "GEDI")]),
            ("ARBORETUM · TALL, MIXED", "Arboretum", [("App†", APP), ("Drone", "Drone lidar"),
                                                      ("Backpack", "Ouster backpack"),
                                                      ("Backpack vs drone", "Ouster vs drone"), ("GEDI", "GEDI")]),
            ("BIOSPHERE 2", "Biosphere 2", [("3-D camera", "Matterport (photogrammetry)")])]
MAP_ROWS = [("Placement", "Placement"), ("Detection", "Finding the tree"), ("Height", "Height: offset ± scatter"),
            ("Crown width", "Crown width"), ("Crown volume", "Crown volume"), ("Canopy cover", "Canopy cover"),
            ("Near-ground (0.3-0.5 m)", "Near-ground, 0.3–0.5 m"), ("Stem DBH", "Trunk diameter"),
            ("Crown base", "Crown base")]
SHORT = {  # (site, sensor, metric) -> number shown with the class (from the class_table 'result' column)
    ("Bartleson", "Ouster backpack", "Placement"): "0.28 m",
    ("Bartleson", "Drone lidar", "Detection"): "99%",
    ("Bartleson", "Ouster backpack", "Detection"): "98%",
    ("Bartleson", "Ouster vs drone", "Crown width"): "21%",
    ("Bartleson", "Ouster vs drone", "Crown volume"): "29 vs 24 m³",
    ("Bartleson", "Ouster vs drone", "Canopy cover"): "0.44 vs 0.38",
    ("Bartleson", "Ouster vs drone", "Near-ground (0.3-0.5 m)"): "0.30 vs 0.20",
    ("Bartleson", "Ouster backpack", "Stem DBH"): "+34 cm",
    ("Bartleson", "Ouster vs drone", "Crown base"): "",
    ("Arboretum", "Ouster backpack", "Placement"): "≤ 0.72 m",
    ("Arboretum", "Drone lidar", "Detection"): "57%",
    ("Arboretum", "Ouster backpack", "Detection"): "48%",
    ("Arboretum", "Ouster vs drone", "Crown width"): "20%",
    ("Arboretum", "Ouster vs drone", "Crown volume"): "352 vs 255 m³",
    ("Arboretum", "Ouster vs drone", "Canopy cover"): "0.57 vs 0.51",
    ("Arboretum", "Ouster backpack", "Stem DBH"): "+27 cm",
    ("Biosphere 2", "Matterport (photogrammetry)", "Placement"): "0.25 m",
    ("Biosphere 2", "Matterport (photogrammetry)", "Detection"): "47%",
    ("Biosphere 2", "Matterport (photogrammetry)", "Crown width"): "flat",
    ("Biosphere 2", "Matterport (photogrammetry)", "Crown volume"): "r = 0.52",
    ("Biosphere 2", "Matterport (photogrammetry)", "Stem DBH"): "r = −0.37",
}
CLASS_LABEL = {"MARGINAL (uncertain)": "MARGINAL*", "FAIL (uncertain)": "FAIL*", "PASS (uncertain)": "PASS*",
               "Ouster sees more": "backpack more", "As-is": "reported", "Not recoverable": "no signal",
               "FAIL (exploratory)": "FAIL"}


def class_fill(cls):
    if cls.startswith("PASS"):
        return M_PASS
    if cls.startswith("MARGINAL"):
        return M_MARG
    if cls.startswith("FAIL") or cls == "Not recoverable":
        return M_FAIL
    return M_DESC


def load_classes():
    out = {}
    for r in csv.DictReader(open(CLASS_TABLE, encoding="utf-8")):
        out.setdefault((r["site"].split(" (")[0], r["sensor"], r["metric"]), r["class"])
    missing = [k for k in SHORT if k not in out]
    if missing:
        raise SystemExit(f"class_table.csv has no row for {missing}")
    return out


def height_cells(off, gedi, b2):
    """Height row: offset +/- scatter (m), never a class word (audit F3)."""
    s = lambda d: f"{d['bias']:+.2f} ± {d['sd']:.2f} m"
    bh, ah = off["bartleson"]["height"], off["arboretum"]["height"]
    return {("Bartleson", APP): s(bh["app_all_trees"]), ("Bartleson", "Drone lidar"): s(bh["drone_lidar_own_crown_trees"]),
            ("Bartleson", "Ouster backpack"): s(bh["walked_lidar_own_crown_trees"]),
            ("Bartleson", "Ouster vs drone"): "+0.18 m · RMSE 0.23 m",
            ("Bartleson", "GEDI"): f"r = {gedi['Bartleson']['r']:.2f} ({gedi['Bartleson']['n']} shots)",
            ("Arboretum", APP): s(ah["app_all_trees"]), ("Arboretum", "Drone lidar"): s(ah["drone_lidar_own_crown_trees"]),
            ("Arboretum", "Ouster backpack"): s(ah["walked_lidar_own_crown_trees"]),
            ("Arboretum", "Ouster vs drone"): "+0.17 m · RMSE 1.71 m",
            ("Arboretum", "GEDI"): f"r = {gedi['Arboretum']['r']:.2f} ({gedi['Arboretum']['n']} shots)",
            ("Biosphere 2", "Matterport (photogrammetry)"): f"{b2['height_coffee']['rel_rmse_pct']:.0f}% error"}


# ---------------------------------------------------------------- v6 per-site maps, triangle, decision tree
SITE_MAPS = [  # (title, class_table site, offsets key, columns [(label, sensor)], rows [(metric, label)])
    ("Lemon orchard · open, ~3 m trees", "Bartleson", "bartleson",
     [("App†", APP), ("Drone", "Drone lidar"), ("Backpack", "Ouster backpack"), ("Pack vs drone", "Ouster vs drone"),
      ("GEDI", "GEDI")],
     [("Placement", "Placement"), ("Detection", "Finding trees"), ("Height", "Height offset"),
      ("Crown width", "Crown width"), ("Crown volume", "Crown volume"), ("Canopy cover", "Canopy cover"),
      ("Near-ground (0.3-0.5 m)", "Near ground"), ("Stem DBH", "Trunk"), ("Crown base", "Crown base")]),
    ("Arboretum · tall, mixed, to 24 m", "Arboretum", "arboretum",
     [("App†", APP), ("Drone", "Drone lidar"), ("Backpack", "Ouster backpack"), ("Pack vs drone", "Ouster vs drone"),
      ("GEDI", "GEDI")],
     [("Placement", "Placement"), ("Detection", "Finding trees"), ("Height", "Height offset"),
      ("Crown width", "Crown width"), ("Crown volume", "Crown volume"), ("Canopy cover", "Canopy cover"),
      ("Stem DBH", "Trunk")]),
    ("Biosphere 2 · closed rainforest", "Biosphere 2", None,
     [("3-D camera", "Matterport (photogrammetry)")],
     [("Placement", "Placement"), ("Detection", "Finding plants"), ("Height", "Height error"),
      ("Crown width", "Crown width"), ("Crown volume", "Crown volume"), ("Stem DBH", "Trunk")]),
]


def pair_stats(site="bartleson"):
    """Triangle: tool-vs-tool and tool-vs-hypsometer mean difference and RMSE on the same own-crown trees."""
    rows = [r for r in csv.DictReader(open(RES / "method_offsets_per_tree.csv"))
            if r["site"] == site and r["own_crown"] == "True"]
    num = lambda v: float(v) if v not in ("", None) else float("nan")
    col = {"Drone lidar": "h_drone", "Backpack": "h_ouster", "Phone app": "h_app", "Hypsometer": "h_field"}

    def st(a, b):
        d = np.array([num(r[col[a]]) - num(r[col[b]]) for r in rows])
        d = d[np.isfinite(d)]
        return dict(n=len(d), bias=float(d.mean()), rmse=float(np.sqrt(np.mean(d ** 2))))
    out = {(a, b): st(a, b) for a, b in [("Backpack", "Drone lidar"), ("Phone app", "Drone lidar"),
                                         ("Backpack", "Phone app"), ("Drone lidar", "Hypsometer"),
                                         ("Backpack", "Hypsometer"), ("Phone app", "Hypsometer")]}
    print("triangle:", {f"{a}-{b}": (v["n"], round(v["bias"], 2), round(v["rmse"], 2)) for (a, b), v in out.items()})
    return out


MAP_WORD = {"PASS": "meets", "MARGINAL": "near", "FAIL": "misses"}
MAP_BORDER = "8E8770"


def map_word(cls):
    base = cls.split(" (")[0]
    star = "*" if "uncertain" in cls else ""
    if base in MAP_WORD:
        return {"PASS": "✓ ", "MARGINAL": "~ ", "FAIL": "✗ "}[base] + MAP_WORD[base] + star
    return {"Ouster sees more": "pack sees more", "As-is": "reported", "Not recoverable": "no signal"}.get(cls, cls)


def map_cell(tb, i, j, site, sensor, metric, classes, hcells, off, okey):
    kw = dict(border=MAP_BORDER, bw=1.25)
    if metric == "Height" and (site, sensor) in hcells:
        cell(tb, i, j, hcells[(site, sensor)].replace(" ± ", " ± ").replace(" · RMSE ", ", RMSE "), size=14,
             fill=M_NUM, bold=True, **kw)
        return
    if sensor == APP and metric == "Stem DBH" and okey:
        t_ = off[okey]["trunk"]["app"]
        cls, num = t_["cls"], f"{t_['bias']:+.1f} cm"
    else:
        cls = classes.get((site, sensor, metric)); num = SHORT.get((site, sensor, metric), "")
    if cls is None:
        cell(tb, i, j, "", fill="F3EEDF", **kw)
        return
    runs = [(map_word(cls), {"bold": True})] + ([("   " + num, {"size": 13})] if num else [])
    cell(tb, i, j, runs, size=15, fill=class_fill(cls), **kw)


def agreement(sl, x, y, w, h, P):
    """Orchard, same own-crown trees: tools side by side with tool-to-tool differences; hypsometer below."""
    text(sl, x, y, w, 0.4, "DO THE TOOLS AGREE?", size=20, color="6B5A2A", bold=True, spacing=3)
    text(sl, x, y + 0.42, w, 0.9, "At the orchard the tools agree with each other better than with the "
         "hypsometer. Is part of the error in the field reference?", size=15, color=BAND_INK, line=1.0)
    tools = ["Backpack", "Drone lidar", "Phone app"]
    bw_, bh_ = 2.3, 0.48; ty = y + 1.75; hy = y + h - bh_ - 0.05
    xs = [x + 0.2, x + (w - bw_) / 2, x + w - bw_ - 0.2]
    fill = {"Drone lidar": LIME, "Backpack": CREAM, "Phone app": YELLOW}
    hx = x + (w - bw_) / 2
    for k, nm in enumerate(tools):
        c = connector(sl, xs[k] + bw_ / 2, ty + bh_, hx + bw_ / 2, hy, BAND_INK2, 1.25)
        c.line.dash_style = MSO_LINE.DASH
        d = P[(nm, "Hypsometer")]["bias"]
        text(sl, (xs[k] + bw_ / 2 + hx + bw_ / 2) / 2 - 0.6 + (0.55 if k == 2 else -0.15 if k == 0 else 0.35),
             (ty + bh_ + hy) / 2 - 0.2, 1.3, 0.4, f"{d:+.2f}", size=15, color=BAND_INK2, bold=True)
    for k in range(2):
        a_, b_ = tools[k], tools[k + 1]
        key_ = (a_, b_) if (a_, b_) in P else (b_, a_)
        connector(sl, xs[k] + bw_, ty + bh_ / 2, xs[k + 1], ty + bh_ / 2, "6E8F52", 3.0)
        v = P[key_]
        text(sl, xs[k] + bw_, ty - 0.42, xs[k + 1] - xs[k] - bw_, 0.4, f"{v['bias']:+.2f} ({v['rmse']:.2f})", size=15,
             color="3D5A26", bold=True, align=PP_ALIGN.CENTER)
    for k, nm in enumerate(tools):
        box(sl, xs[k], ty, bw_, bh_, fill=fill[nm], line=BAND_INK, lw=1.0)
        text(sl, xs[k], ty, bw_, bh_, nm, size=16, bold=True, color=BAND_INK, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
    box(sl, hx, hy, bw_, bh_, fill="C9C1A8", line=BAND_INK, lw=1.0)
    text(sl, hx, hy, bw_, bh_, "Hypsometer", size=16, bold=True, color=BAND_INK, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    v = P[("Backpack", "Phone app")]
    text(sl, x, hy - 0.05, hx - x - 0.2, 0.6, ["mean difference (RMSE), m;", f"backpack vs app {v['bias']:+.2f} "
         f"({v['rmse']:.2f})"], size=13, color=BAND_INK2, italic=True, line=0.95)


CHIP = {"pass": M_PASS, "near": M_MARG, "miss": M_FAIL, "info": "DCE6EC", "num": M_NUM, "none": "3A4A3F"}
CHIP_MARK = {"pass": "✓ ", "near": "~ ", "miss": "✗ ", "info": "", "num": "", "none": ""}


def pair_grid(sl, x, y, w, tools, rows, orch, arbo, entry, first=3.0, rh=0.74):
    """Draft 2 capability map (author's whiteboard, 11/17): one column per tool, one row per measurement, each cell
    split into an orchard half and an arboretum half, coloured by result. Returns the bottom y."""
    cw = (w - first) / len(tools); hw = (cw - 0.12) / 2
    box(sl, x, y, w, 0.5, fill="1B2620", line=EDGE, lw=1.0)
    text(sl, x + 0.12, y, first - 0.2, 0.5, "Measurement", size=17, bold=True, color=SAND, anchor=MSO_ANCHOR.MIDDLE)
    for k, (nm, _, col) in enumerate(tools):
        cx = x + first + k * cw
        key(sl, cx + 0.12, y + 0.14, 0.22, col)
        text(sl, cx + 0.45, y, cw - 0.5, 0.5, nm, size=19, bold=True, color=TXT, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.5
    for k in range(len(tools)):
        cx = x + first + k * cw
        for j, s in enumerate(("Orchard", "Arboretum")):
            text(sl, cx + 0.04 + j * (hw + 0.04), y + 0.02, hw, 0.36, s, size=15, color=TXT2, italic=True,
                 align=PP_ALIGN.CENTER)
    y += 0.4
    for lab, src, over in rows:
        text(sl, x + 0.1, y, first - 0.15, rh - 0.04, lab.split("\n"), size=17, bold=True, color=TXT,
             anchor=MSO_ANCHOR.MIDDLE, line=0.9)
        for k, (_, short, _) in enumerate(tools):
            name = over if (over and short == "Backpack") else short
            cx = x + first + k * cw
            for j, rows_ in enumerate((orch, arbo)):
                e = entry(rows_, src, name)
                st, txt = e if e else ("none", "—")
                hx = cx + 0.04 + j * (hw + 0.04)
                box(sl, hx, y + 0.04, hw, rh - 0.08, fill=CHIP[st], line="1B2620", lw=1.0)
                text(sl, hx + 0.05, y + 0.04, hw - 0.1, rh - 0.08, txt, size=16, bold=st != "none",
                     color=MUTED if st == "none" else BAND_INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
                     line=0.9)
        y += rh
    return y


def status_of(cls):
    if cls.startswith("PASS"):
        return "pass"
    if cls.startswith("MARGINAL"):
        return "near"
    if cls.startswith("FAIL") or cls == "Not recoverable":
        return "miss"
    return "info"


def chip(sl, x, y, w, h, tool, status, txt, size=16):
    box(sl, x, y, w, h, fill=CHIP[status], line="1B2620", lw=1.0)
    star = ""
    text(sl, x + 0.12, y, w - 0.2, h, [[(CHIP_MARK[status] + tool + "  ", {"bold": True}), (txt, {})]], size=size,
         color=BAND_INK, anchor=MSO_ANCHOR.MIDDLE, line=0.95)


def chip_card(sl, x, y, w, title, rows, rh=0.5, first=3.0, cw=3.45, gap=0.12):
    """Site card: dark title bar, then one row per measurement with a chip per tool that measured it (no blanks)."""
    box(sl, x, y, w, 0.46, fill="1B2620", line=EDGE, lw=1.0)
    text(sl, x + 0.15, y, w - 0.3, 0.46, title, size=16, bold=True, color=SAND, anchor=MSO_ANCHOR.MIDDLE, spacing=1)
    yy = y + 0.46 + 0.06
    for lab, chips in rows:
        text(sl, x + 0.1, yy, first - 0.15, rh - 0.06, lab, size=17, bold=True, color=TXT, anchor=MSO_ANCHOR.MIDDLE,
             line=0.92)
        cx_ = x + first
        for c in chips:
            ww = c[3] if len(c) > 3 else cw
            chip(sl, cx_, yy + 0.03, ww, rh - 0.1, c[0], c[1], c[2])
            cx_ += ww + gap
        yy += rh
    return yy


def decision_tree(sl, x, y, w, h, gedi):
    """Discussion: which tool should you use? Draft 2 (11/17 meeting): plainer wording, and every leaf carries the
    cost / access / skill rating (rating_runs). Tested leaves (green edge) vs predictions (yellow edge)."""
    y0 = label(sl, x, y, w, "Discussion", "Tool Selection Guide", tsize=30)
    text(sl, x, y0 - 0.05, w, 0.85, [[("■ ", {"color": LIME}), ("tested at these sites    ", {}),
                                      ("◆ ", {"color": YELLOW}), ("predicted, not tested", {})],
                                     [("$ ", {"bold": True, "color": SAND}), ("cost    ", {}),
                                      ("● ", {"color": TXT}), ("access (more = easier)    ", {}),
                                      ("▲ ", {"color": TXT}), ("skill (more = more training)", {})]],
         size=17, color=TXT2, line=1.0)
    y1 = y0 + 0.95
    NODE, LEAF = "3A5143", "1B2620"

    def B(tool, rate, body):
        """Leaf text: tool name, its rating, then one plain sentence."""
        return [(tool + "  ", {"bold": True, "color": TXT})] + rating_runs(rate) + [("\n" + body, {"color": TXT2})]

    def node(nx, ny, nw, nh, s_, size=19):
        box(sl, nx, ny, nw, nh, fill=NODE, line=EDGE, lw=1.0)
        text(sl, nx + 0.1, ny, nw - 0.2, nh, s_, size=size, bold=True, color=TXT, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE, line=0.95)

    def leaf(nx, ny, nw, nh, parts, tested=True):
        box(sl, nx, ny, nw, nh, fill=LEAF, line=LIME if tested else YELLOW, lw=1.5)
        text(sl, nx + 0.15, ny + 0.08, nw - 0.3, nh - 0.16, [[("■ " if tested else "◆ ",
                                                               {"color": LIME if tested else YELLOW})] + parts],
             size=18, color=TXT, anchor=MSO_ANCHOR.MIDDLE, line=0.96)

    def down(x_, ya, yb):
        connector(sl, x_, ya, x_, yb, TXT2, 1.5)

    # level 1: the question
    qw, qh = 9.0, 0.8; qx = x + (w - qw) / 2
    node(qx, y1, qw, qh, "What do you need to measure?", size=21)
    # level 2: four needs
    n4 = 4; gw = 0.3; cw = (w - (n4 - 1) * gw) / n4; y2 = y1 + qh + 0.55; nh = 0.85
    cx = [x + k * (cw + gw) for k in range(n4)]
    bus = y2 - 0.28
    down(x + w / 2, y1 + qh, bus); connector(sl, cx[0] + cw / 2, bus, cx[-1] + cw / 2, bus, TXT2, 1.5)
    for k, s_ in enumerate(["Trunk diameter", "Canopy cover", "Tree height", "Height across a region"]):
        down(cx[k] + cw / 2, bus, y2); node(cx[k], y2, cw, nh, s_, size=18)
    # level 3: leaves for trunk, cover, region; height goes on
    y3 = y2 + nh + 0.35; lh = 2.05
    for k in (0, 1, 3):
        down(cx[k] + cw / 2, y2 + nh, y3)
    leaf(cx[0], y3, cw, lh, B("Tape or phone app", "By hand", "Phone app within about 2 cm of the tape; "
                              "backpack lidar 27–34 cm high."))
    leaf(cx[1], y3, cw, lh, B("Backpack or drone lidar", "Walked lidar", "Canopy cover agreed within 0.06 at both "
                              "Cal Poly sites."))
    leaf(cx[3], y3, cw, lh, B("GEDI satellite", "GEDI", f"Suited to tall forest; no correlation with drone heights "
                              f"in the 3 m orchard (r = {gedi['Bartleson']['r']:.2f})."), tested=False)
    # level 4: how open is the stand (spans the width under the tree-height branch)
    y4 = y3 + lh + 0.35
    down(cx[2] + cw / 2, y2 + nh, y4)
    sw_ = 9.0; sx_ = cx[2] + cw / 2 - sw_ / 2
    sx_ = min(max(sx_, x), x + w - sw_)
    node(sx_, y4, sw_, 0.75, "Tree height: how open is the stand?", size=19)
    # level 5: three stands
    n3 = 3; cw3 = (w - (n3 - 1) * gw) / n3; y5 = y4 + 0.75 + 0.55
    c3 = [x + k * (cw3 + gw) for k in range(n3)]
    bus2 = y5 - 0.28
    down(cx[2] + cw / 2, y4 + 0.75, bus2); connector(sl, c3[0] + cw3 / 2, bus2, c3[-1] + cw3 / 2, bus2, TXT2, 1.5)
    for k, s_ in enumerate(["Open stand, separate crowns", "Tall stand, overlapping crowns", "Closed, layered canopy"]):
        down(c3[k] + cw3 / 2, bus2, y5); node(c3[k], y5, cw3, 0.75, s_, size=18)
    # level 6: leaves under each stand
    y6 = y5 + 0.75 + 0.3; avail = y + h - y6
    for k in range(3):
        down(c3[k] + cw3 / 2, y5 + 0.75, y6)
    g6 = 0.2
    open_ = [B("Phone app", "Phone app", "About 0.4 m above the hypsometer (SD 0.3 m)."),
             B("Backpack lidar", "Walked lidar", "Within 0.2 m of drone lidar (mean +0.18 m)."),
             B("Drone lidar", "Drone lidar", "Full site coverage in one flight.")]
    hh3 = (avail - 2 * g6) / 3
    for k, parts in enumerate(open_):
        leaf(c3[0], y6 + k * (hh3 + g6), cw3, hh3, parts)
    hh2 = (avail - g6) / 2
    leaf(c3[1], y6, cw3, hh2, B("All trees: ground methods or app", "By hand", "Lidar detected 48–57% of trees. "
                                "Ground survey: 2–3 person-hours per plot."))
    leaf(c3[1], y6 + hh2 + g6, cw3, hh2, B("Canopy trees only: lidar", "Walked lidar", "Height from each tree's own "
                                           "crown (±1.6 m)."))
    leaf(c3[2], y6, cw3, hh2, B("Plot structure: 3-D camera", "3-D camera", "Recorded rainforest structure "
                                "(~$6k, ~$100 per export)."))
    leaf(c3[2], y6 + hh2 + g6, cw3, hh2, B("Individual plants: close-range photos", "Close-range photos", "Not yet "
                                           "tested."), tested=False)


# ---------------------------------------------------------------- build
def main():
    need = ["tool_photo_backpack.jpg", "tool_photo_drone.jpg", "tool_photo_gedi.jpg", "tool_photo_app.png",
            "b2_wholebiome_coffee.png", "b2_closerange_coffee.png", "arboretum_site.jpg", "logo_biosphere2.png",
            "logo_calpoly_cafes_white.png", "logo_gsrl.png"]
    for f in need:
        if not (ASSETS / f).exists():
            raise SystemExit(f"missing {ASSETS / f}")
    if not (FIG / "method_offsets.png").exists():
        raise SystemExit("run poster_offset_chart.py first")
    meta = json.loads((FIG / "pack" / "hero_slice.json").read_text())
    b2 = json.loads(B2.read_text())
    off = json.loads(OFFSETS.read_text())["sites"]
    gedi = {s: gedi_stats(s) for s in GEDI}
    classes = load_classes()
    hcells = height_cells(off, gedi, b2)
    P = pair_stats()

    prs = Presentation(); prs.slide_width = Inches(44); prs.slide_height = Inches(44)
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    bg = ASSETS / "background_v5.png"; background(bg)
    picture(sl, bg, 0, -0.37, 44, 44, name="Background")   # author nudge (v16 edits)
    L, R, G = 1.5, 42.5, 0.6
    LW = 23.6

    # ================= hero tree (draft 2b: shorter so the tools band can move up)
    hero = FIG / "hero_slice_glow.png"; hw, hh = fit(hero, h=13.3)
    hx, hy = 35.2 - hw / 2, 0.25
    picture(sl, hero, hx, hy, hw, hh, name="Hero tree 23.1")
    half, ztop = meta["slice_half_width_m"], meta["top_m"] + 0.5
    hp = lambda xm, hm: (hx + hw * (xm + half) / (2 * half), hy + hh * (1 - hm / ztop))

    def note(x, y, head, body, col, tx, ty, w=6.2, right=False, bw=None, tw=None, th=1.0):
        connector(sl, tx, ty, x + (w if right else 0), y + 0.3, TXT2, 1.0)
        box(sl, x - 0.15, y - 0.12, bw or w + 0.3, 1.05, fill=BG_TOP, alpha=82)
        key(sl, x + w - 0.28 if right else x, y + 0.14, 0.28, col)
        text(sl, x if right else x + 0.42, y, tw or w - 0.42, th, [[(head, {"bold": True, "color": TXT})], body], size=20,
             color=TXT2, align=PP_ALIGN.RIGHT if right else PP_ALIGN.LEFT, line=0.98)

    note(36.3, 0.55, f"Drone lidar · top {meta['h_drone_own_m']:.1f} m", "crown surface from above", LIME,
         *hp(0.0, meta["top_m"] - 0.3), bw=5.79, tw=4.88, th=0.66)          # author resize (v16 edits)
    note(36.3, 8.6, f"Walked backpack · top {meta['h_ouster_own_m']:.1f} m", "trunk and understory", CREAM,
         *hp(0.15, 4.5))
    note(21.9, 11.0, f"Hypsometer · {meta['h_field_m']:.1f} m",
         f"{tree_species(meta['label'])}, tree {meta['label']}, Cal Poly Arboretum", TXT2, *hp(-0.1, 1.0), w=9.9,
         right=True)
    # a photo of each tool inside its label, at the author's hand placement (draft 2 edits, 11/17 evening)
    for img, xx, yy, nm, foc in (("tool_photo_drone.jpg", 40.89, 0.43, "drone", (0.5, 0.55)),
                                 ("tool_photo_backpack.jpg", 41.6, 8.47, "backpack", (0.5, 0.33))):
        picture(sl, ASSETS / img, xx, yy, 1.05, 1.05, crop_to=1.0, focus=foc, name=f"Hero photo {nm}")
    hyp = ASSETS / "tool_photo_hypsometer.jpg"
    if hyp.exists():
        picture(sl, hyp, 21.9, 10.9, 1.05, 1.05, crop_to=1.0, name="Hero photo hypsometer")
    else:
        box(sl, 21.9, 10.9, 1.05, 1.05, line=MUTED, lw=1.0, dash=True, name="Hero photo hypsometer (pending)")
        text(sl, 21.9, 10.9, 1.05, 1.05, "hypso-\nmeter\nphoto", size=11, color=YELLOW, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)

    # ================= title block
    text(sl, L, 0.6, LW, 0.4, "AGU FALL MEETING 2026  ·  SESSION B006  ·  [PAPER NUMBER]", size=18, color=TXT2,
         spacing=3)
    # the submitted AGU title (01_rainforest_B2/2_abstracts/AGU, commit d1ffb9a; option A in every abstract file)
    text(sl, L, 1.1, 26.0, 1.9, "An Accessible Ground-Reference Envelope for Ecosystem Remote Sensing", size=72,
         color=TXT, line=0.9, name="Title")
    text(sl, L, 3.3, 26.0, 0.6, "Accuracy and Limits of Low-Cost Tree Measurement Methods in a Rainforest, an Orchard "
         "and a Mixed Arboretum", size=34, color=SAND, line=0.95, name="Subtitle")
    sup = lambda s: (s, {"sup": True})
    text(sl, L, 4.25, LW, 0.5, [[("Holly Steen", {}), sup("1"), ("  ·  Kara Davis", {}), sup("2"),
                                ("  ·  Ash Black", {}), sup("1"), ("  ·  Aakash Ahamed", {}), sup("2")]],
         size=28, color=TXT, name="Authors")
    text(sl, L, 4.85, LW, 0.45, [[sup("1"), ("Biosphere 2, University of Arizona    ", {}), sup("2"),
                                  ("California Polytechnic State University, San Luis Obispo", {})]], size=21,
         color=TXT2, italic=True, name="Affiliations")
    by = 5.74; bh = 3.61                                     # author's placement (draft 2 edits)
    box(sl, L, by, LW, bh, fill=CARD, line=EDGE, lw=1.0, name="Abstract box")
    text(sl, L + 0.35, by + 0.2, LW - 0.7, 0.4, "ABSTRACT", size=20, color=SAND, bold=True, spacing=3)
    text(sl, L + 0.35, by + 0.65, LW - 0.7, 3.3,
         "Satellite missions such as GEDI map forest structure globally but depend on ground reference data, and "
         "survey-grade instruments and field crews are not available at most sites. We compared five scanning "
         "methods with conventional ground measurements (hypsometer height and tape diameter): the Working Trees "
         "phone application (iPhone lidar), a Matterport 3-D camera, a walked Ouster backpack lidar, a YellowScan "
         "drone lidar and GEDI satellite lidar. Three stand types were sampled: closed rainforest at Biosphere 2, an "
         "open lemon orchard at Bartleson Ranch and a tall, mixed stand at the Cal Poly Arboretum. At each site, "
         "trees were measured by hand, scanned with each method and matched by position, and height, crown size, "
         "canopy cover and trunk diameter were compared with the ground values. Lidar recorded stand structure at "
         "every site, from 3 m lemon trees to 24 m arboretum crowns. Backpack and drone lidar agreed on canopy cover "
         "and on the height of trees with separate crowns. Overlapping crowns could not be reliably separated into "
         "individual trees, and neither lidar measured trunk diameter accurately. Results are reported as ranked "
         "capability maps and a tool-selection guide that state the accuracy, limitations, cost and skill required "
         "for each method.", size=22, color=TXT, line=1.0, name="Abstract")
    label(sl, L, 9.83, LW, "Introduction")
    text(sl, 1.48, 10.34, 19.74, 2.49,
         ["GEDI and other satellite missions estimate forest height worldwide, but their products are validated "
          "against trees measured on the ground, and one plot measured by hand requires 2–3 person-hours. This study "
          "builds on work at Biosphere 2, where one whole-biome 3-D camera scan defined what an accessible scan can "
          "and cannot measure. Drone and backpack lidar were added at two Cal Poly sites to test whether that "
          "envelope holds in other stand types.",
          "",
          [("Study goal: ", {"bold": True, "color": SAND}),
           ("to compare tree height, crown size, canopy cover and trunk diameter measured by each method across the "
            "three sites, and to quantify the accuracy and error of each method relative to ground measurements.",
            {})]],
         size=23, color=TXT, line=1.0, name="Introduction text")

    # ================= tools (draft 2b: moved up; ground methods added; legend beside the heading)
    TY = 14.05
    box(sl, L - 0.3, TY - 0.2, R - L + 0.6, 3.55, fill="1B2821", line=EDGE, lw=1.0, name="Tools band")
    y = label(sl, L, TY, 7.6, "Methods · tools compared")
    text(sl, L + 7.7, TY - 0.03, R - L - 7.7, 0.45,
         [[("$ ", {"bold": True, "color": SAND}), ("cost      ", {}), ("● ", {"color": TXT}),
           ("access (more = easier to obtain and use)      ", {}), ("▲ ", {"color": TXT}),
           ("skill (more = more training required)      ", {}), ("ratings: authors' assessment", {"italic": True})]],
         size=18, color=TXT2, name="Tools legend")
    cam = ASSETS / "tool_photo_camera.jpg"
    tools = [(hyp if hyp.exists() else None, "Ground methods", "hypsometer height · DBH tape", "2–3 person-hours/plot",
              "C9C1A8", "hypsometer + DBH tape"),
             (ASSETS / "tool_photo_app.png", "Phone app", "Working Trees · iPhone lidar", "phone + free app",
              YELLOW, None),
             (cam if cam.exists() else None, "3-D camera", "Matterport · Biosphere 2", "~$6k + ~$100/export", SAGE,
              "photo of the 3-D camera"),
             (ASSETS / "tool_photo_backpack.jpg", "Walked lidar", "Ouster backpack · 20–40 min/plot",
              "about $10k", CREAM, None),
             (ASSETS / "tool_photo_drone.jpg", "Drone lidar", "YellowScan on IF1200 drone", "about $215k*", LIME, None),
             (ASSETS / "tool_photo_gedi.jpg", "GEDI", "satellite lidar · 25 m shots", "free data", TXT2, None)]
    gap_t = 0.4; slot = (R - L - 5 * gap_t) / 6; ps = 2.45
    focus = {"Walked lidar": (0.5, 0.33), "Drone lidar": (0.5, 0.55), "GEDI": (0.42, 0.5), "3-D camera": (0.47, 0.55)}
    for k, (img, nm, view, cost, col, pend) in enumerate(tools):
        xx = L + k * (slot + gap_t)
        if img:
            picture(sl, img, xx, y, ps, ps, crop_to=1.0, focus=focus.get(nm, (0.5, 0.5)), name=f"Tool photo {nm}")
        else:
            box(sl, xx, y, ps, ps, line=MUTED, lw=1.0, dash=True, name=f"Tool photo {nm} (pending)")
            text(sl, xx + 0.1, y, ps - 0.2, ps, ["PHOTO:", pend], size=16, color=YELLOW, align=PP_ALIGN.CENTER,
                 anchor=MSO_ANCHOR.MIDDLE)
        tx = xx + ps + 0.2; tw = slot - ps - 0.2
        key(sl, tx, y + 0.1, 0.22, col)
        text(sl, tx + 0.32, y, tw - 0.32, 0.5, nm, size=22, bold=True, color=TXT)
        text(sl, tx, y + 0.5, tw, 1.0, view, size=17, color=TXT2, italic=True, line=0.95)
        text(sl, tx, y + ps - 0.9, tw, 0.45, [rating_runs(nm)], size=19, color=TXT, name=f"Rating {nm}")
        text(sl, tx, y + ps - 0.42, tw, 0.45, cost, size=18, bold=True, color=TXT)

    # ================= row A: above/below views | offsets (draft 2b: both larger; author's outer edges 1.2 / 42.8)
    YA = TY - 0.2 + 3.55 + 0.35; HA = 9.0; YAe = YA + HA
    CAP = 1.15
    AL, AR = 1.2, 42.8
    sv = FIG / "side_views_print.png"
    y0 = YA + 0.3 + 0.45 + 30 / 72 * 1.2 + 0.15              # where card() puts the figure (label + 30 pt title)
    sw, sh = fit(sv, h=YAe - 0.25 - CAP - y0)
    w1 = sw + 0.6
    x1, x3 = AL, AL + w1 + 0.5; w3 = AR - x3
    y = card(sl, x1, YA, w1, HA, "Results", "Above- and Below-Canopy Views", tsize=30)
    picture(sl, sv, x1 + 0.3, y, sw, sh, name="Side views")
    # draft 2c: short captions in separate lines (what it shows / colour key / data), not one block
    text(sl, x1 + 0.3, y + sh + 0.1, w1 - 0.6, CAP,
         [[("Figure 1. ", {"bold": True, "color": TXT}),
           ("Side view of a 2 m-wide strip: orchard (left, plot 10) and Arboretum (right, tree 5.6, plot 2).", {})],
          [("■ ", {"color": LIME, "size": 20}), ("Drone lidar: crown tops from above      ", {"color": TXT}),
           ("■ ", {"color": CREAM, "size": 20}), ("Backpack lidar: trunks and understory", {"color": TXT})],
          [("Data: Cal Poly GSRL drone lidar; Ouster backpack surveys, Oct 2026.", {"italic": True})]],
         size=17, color=TXT2, line=1.0, after=3, name="Figure 1 caption")

    y = card(sl, x3, YA, w3, HA, "Results", "Difference from Ground Measurements", tsize=30)
    # colour legend for the chart (same hex as poster_offset_chart.COL)
    OC = {"Phone app": "E2CC6A", "Drone photos": "8FA58C", "Drone lidar": "A9D18E", "Backpack lidar": "EDE3C4"}
    leg = []
    for nm_, col_ in OC.items():
        leg += [("■ ", {"color": col_, "size": 26}), (nm_ + "        ", {"color": TXT, "bold": True})]
    text(sl, x3 + 0.4, y - 0.05, w3 - 0.8, 0.45, [leg], size=20, anchor=MSO_ANCHOR.MIDDLE, name="Offset legend colours")
    text(sl, x3 + 0.4, y + 0.42, w3 - 0.8, 0.4,
         [[("● ", {"color": TXT, "size": 18}), ("mean      ", {}), ("━ ", {"color": TXT}), ("±1 standard deviation      ", {}),
           ("· ", {"color": TXT, "bold": True}), ("one tree      ", {}), ("▌", {"color": "55665A", "size": 20}),
           (" shaded band = ±10% of mean field height (±4 cm for trunks)      ", {}),
           ("0 = matches the ground measurement", {})]], size=17, color=TXT2, name="Offset legend symbols")
    yc = y + 0.95
    oimg = FIG / "method_offsets.png"; iw, ih = fit(oimg, w=w3 - 0.5)
    if ih > YAe - 0.25 - CAP - yc:
        iw, ih = fit(oimg, h=YAe - 0.25 - CAP - yc)
    picture(sl, oimg, x3 + (w3 - iw) / 2, yc, iw, ih, name="Offset chart")
    text(sl, x3 + 0.4, yc + ih + 0.1, w3 - 0.8, CAP,
         [[("Figure 2. ", {"bold": True, "color": TXT}),
           ("Each method minus the ground measurement: tree height (left, center) and trunk diameter (right).", {})],
          [("Key finding: ", {"bold": True, "color": SAND}),
           ("at the orchard every method reads 0.2–0.7 m above the hypsometer, so part of the difference may be in "
            "the reference itself.", {"color": TXT})],
          [("Data: ground survey (hypsometer, tape); Cal Poly GSRL drone flights; Ouster backpack surveys, Oct 2026; "
            "Working Trees app. Analysis: this study.", {"italic": True})]],
         size=17, color=TXT2, line=1.0, after=3, name="Figure 2 caption")

    # ================= left panel: capability maps (whiteboard grid, 11/17 meeting)
    YB = YAe + 0.35; YBe = 41.5
    PW = 22.5                                               # capability map wider (author, draft 2c)
    box(sl, L - 0.3, YB, PW + 0.6, YBe - YB, fill=CARD, line=EDGE, lw=1.0, name="Maps panel")
    label(sl, L, YB + 0.25, PW, "Results · capability maps", "Measurement Capability by Site, Ranked", tsize=30)
    ly = YB + 1.45; lx = L
    for lab, st in (("meets the field standard", "pass"), ("near it", "near"), ("misses it", "miss"),
                    ("descriptive, no pass line", "info")):
        box(sl, lx, ly + 0.05, 0.34, 0.34, fill=CHIP[st], line="1B2620", lw=1.0)
        kw_ = 0.5 + 0.105 * len(lab) + 0.25
        text(sl, lx + 0.45, ly, kw_, 0.45, (CHIP_MARK[st] + lab).strip(), size=17, color=TXT2,
             anchor=MSO_ANCHOR.MIDDLE)
        lx += kw_
    text(sl, L, ly + 0.5, PW, 0.55, "Field standard = our pre-registered thresholds (height within 10%). Rows marked "
         "\"vs drone\" compare the backpack with the drone. Ranked from most to least reliable within each site. Height is scored against the hypsometer, which reads below every tool at the orchard. * close to a threshold. † added after the lidar results.",
         size=16, color=TXT2, italic=True, line=0.98)

    def C(site, sensor, metric, tool, txt=None, w=None):
        cls = classes[(site, sensor, metric)]
        return (tool, status_of(cls), txt if txt is not None else SHORT.get((site, sensor, metric), ""),
                *( [w] if w else []))

    def H(site, key_, tool):
        d = off["bartleson" if site == "Bartleson" else "arboretum"]["height"][key_]
        return (tool, status_of(d["cls"]), f"{d['bias']:+.2f} ± {d['sd']:.2f} m")

    def T(okey):
        t_ = off[okey]["trunk"]["app"]
        return ("App†", status_of(t_["cls"]), f"{t_['bias']:+.1f} cm")
    g = gedi
    P_bd, P_ad = P[("Backpack", "Drone lidar")], P[("Phone app", "Drone lidar")]
    orch = [("Placement", [C("Bartleson", "Ouster backpack", "Placement", "Backpack")]),
            ("Finding trees", [C("Bartleson", "Drone lidar", "Detection", "Drone"),
                               C("Bartleson", "Ouster backpack", "Detection", "Backpack")]),
            ("Height offset", [H("Bartleson", "app_all_trees", "App†"), H("Bartleson", "drone_lidar_own_crown_trees", "Drone"),
                               H("Bartleson", "walked_lidar_own_crown_trees", "Backpack"),
                               ("GEDI", "miss", f"r = {g['Bartleson']['r']:.2f}")]),
            ("Tools agree?", [("Backpack − drone", "pass", f"{P_bd['bias']:+.2f} m", 5.1),
                              ("App − drone", "pass", f"{P_ad['bias']:+.2f} m", 4.2),
                              ("All vs hypsometer", "info", "+0.46 to +0.68 m", 5.6)]),
            ("Canopy cover", [C("Bartleson", "Ouster vs drone", "Canopy cover", "Backpack", "0.44 vs 0.38 drone", 5.1)]),
            ("Crowns", [C("Bartleson", "Ouster vs drone", "Crown width", "Width", "21% off drone"),
                        C("Bartleson", "Ouster vs drone", "Crown volume", "Volume", "29 vs 24 m³")]),
            ("Near ground", [("Backpack", "info", "0.30 vs 0.20 drone", 7.9)]),
            ("Trunk", [T("bartleson"), C("Bartleson", "Ouster backpack", "Stem DBH", "Backpack")])]
    arbo = [("Placement", [C("Arboretum", "Ouster backpack", "Placement", "Backpack")]),
            ("Finding trees", [C("Arboretum", "Drone lidar", "Detection", "Drone"),
                               C("Arboretum", "Ouster backpack", "Detection", "Backpack")]),
            ("Height offset", [H("Arboretum", "app_all_trees", "App†"), H("Arboretum", "drone_lidar_own_crown_trees", "Drone"),
                               H("Arboretum", "walked_lidar_own_crown_trees", "Backpack"),
                               ("GEDI", "miss", f"r = {g['Arboretum']['r']:.2f}")]),
            ("Canopy cover", [C("Arboretum", "Ouster vs drone", "Canopy cover", "Backpack", "0.57 vs 0.51 drone", 5.1)]),
            ("Crowns", [C("Arboretum", "Ouster vs drone", "Crown width", "Width", "20% off drone"),
                        C("Arboretum", "Ouster vs drone", "Crown volume", "Volume", "352 vs 255 m³")]),
            ("Trunk", [T("arboretum"), C("Arboretum", "Ouster backpack", "Stem DBH", "Backpack")])]
    # draft 2b (author, 11/17 evening): one column per site, results ranked from most to least reliable, each row
    # "Measurement (tool) | value", coloured by result. Ranking = status order below, then the order of the rows.
    RANK = {"pass": 0, "near": 1, "num": 2, "info": 3, "miss": 4}
    TOOLNAME = {"App†": "app†", "Backpack": "backpack", "Drone": "drone", "GEDI": "GEDI", "Camera": "3-D camera"}
    ROWNAME = {"Placement": "Position", "Height offset": "Height", "Trunk": "Trunk diameter"}

    def ranked(rows_):
        items = []
        for lab, chips in rows_:
            if lab == "Tools agree?":
                continue
            for c in chips:
                tool, st, txt = c[0], c[1], c[2]
                if tool in ("Width", "Volume"):
                    name = f"Crown {tool.lower()} (backpack vs drone)"
                elif lab in ("Canopy cover", "Near ground"):
                    name = f"{lab} (backpack vs drone)"
                    txt = txt.replace(" drone", "")
                else:
                    name = f"{ROWNAME.get(lab, lab)} ({TOOLNAME.get(tool, tool)})"
                items.append((RANK[st], len(items), name, st, txt))
        return [i[2:] for i in sorted(items)]

    def site_column(x, y, w, title, items, size=19, rh=0.72):
        box(sl, x, y, w, 0.5, fill="1B2620", line=EDGE, lw=1.0)
        text(sl, x + 0.15, y, w - 0.3, 0.5, title, size=18, bold=True, color=SAND, anchor=MSO_ANCHOR.MIDDLE,
             spacing=1)
        y += 0.58
        for k, (name, st, txt) in enumerate(items):
            # draft 2c: outlined row with a small colour square (author request), not a filled box
            box(sl, x, y, w, rh - 0.08, line=EDGE, lw=1.0)
            text(sl, x + 0.08, y, 0.42, rh - 0.08, f"{k + 1}", size=size, bold=True, color=TXT2,
                 anchor=MSO_ANCHOR.MIDDLE)
            box(sl, x + 0.52, y + (rh - 0.08 - 0.3) / 2, 0.3, 0.3, fill=CHIP[st], line="1B2620", lw=0.75)
            text(sl, x + 0.95, y, w - 1.05, rh - 0.08,
                 [[((CHIP_MARK[st] + name).strip() + "  |  ", {"bold": True, "color": TXT}), (txt, {"color": TXT2})]],
                 size=size, anchor=MSO_ANCHOR.MIDDLE, line=0.92)
            y += rh
        return y

    gap_ = 0.3; cwid = (PW - 2 * gap_) / 3
    xs_ = [L + k * (cwid + gap_) for k in range(3)]
    y_ = ly + 1.15
    site_column(xs_[0], y_, cwid, "LEMON ORCHARD · OPEN, ~3 M TREES", ranked(orch))
    site_column(xs_[1], y_, cwid, "ARBORETUM · TALL, MIXED, TO 24 M", ranked(arbo))

    # Biosphere 2: its own mini box inside the capability-map panel (separate study, one tool)
    d, pl, hc, cv, st_, ps_ = (b2["detection"], b2["placement"], b2["height_coffee"], b2["crown"]["volume"],
                               b2["stem_dbh"], b2["plot_structure"])
    b2items = [("Plant identity", "pass", f"{d['counts']['CONFIDENT']} of {d['n_plants']} matched, "
                                          f"{pl['mean_offset_m']:.2f} m"),
               ("Plot structure", "pass", f"FHD {ps_['FHD']:.2f}, VCI {ps_['VCI']:.2f}"),
               ("Understory light", "near", "canopy ranks light: 99.5, 16.5, 5.1 µmol"),
               ("Crown volume", "near", f"tracks biomass, r = {cv['r_vs_agb']:.2f}"),
               ("Plant size", "miss", f"height {hc['rel_rmse_pct']:.0f}% error; trunk r = {st_['r']:.2f}")]
    bx, bw_ = xs_[2] - 0.12, cwid + 0.24
    wb = ASSETS / "b2_wholebiome_coffee.png"; cr = ASSETS / "b2_closerange_coffee.png"
    ih_ = 3.0; ww, _ = fit(wb, h=ih_); wc, _ = fit(cr, h=ih_)
    if ww + wc + 0.3 > cwid:
        s_ = (cwid - 0.3) / (ww + wc); ww, wc, ih_ = ww * s_, wc * s_, ih_ * s_
    yb_ = y_ + 0.58 + len(b2items) * 0.72                # where the rows end
    gy = yb_ + 0.62; ny = gy + ih_ + 0.5; bend = ny + 1.6 + 0.15
    box(sl, bx, y_ - 0.12, bw_, bend - (y_ - 0.12), fill="22332A", line=EDGE, lw=1.0, name="Biosphere 2 box")
    yb_ = site_column(xs_[2], y_, cwid, "BIOSPHERE 2 · 3-D CAMERA, RAINFOREST", b2items, size=18)
    text(sl, xs_[2], yb_ + 0.0, cwid, 0.5, "116 mapped coffee plants. FHD = foliage-height diversity; VCI = vertical "
         "complexity index.", size=15, color=TXT2, italic=True, line=0.95)
    picture(sl, wb, xs_[2], gy, ww, ih_, name="B2 whole-biome coffee")
    picture(sl, cr, xs_[2] + ww + 0.3, gy, wc, ih_, name="B2 close-range coffee")
    text(sl, xs_[2], gy + ih_ + 0.04, ww + 0.25, 0.5, "Whole-biome scan", size=15, bold=True, color=TXT)
    text(sl, xs_[2] + ww + 0.3, gy + ih_ + 0.04, wc + 0.3, 0.5, "Close-range photos", size=15, bold=True, color=TXT)
    text(sl, xs_[2], ny, cwid, 1.6,
         [[("Plant size is the limit. ", {"bold": True, "color": TXT}),
           ("In the whole-biome scan the coffee stem is hidden by its own leaves; close-range photos resolve it. "
            "Next: single-plant reconstruction (3-D Gaussian splatting) and repeat scans.", {})]],
         size=17, color=TXT2, line=0.98)

    DX = L + PW + 0.9
    box(sl, DX - 0.3, YB, 42.8 - DX + 0.3, YBe - YB, fill=CARD, line=EDGE, lw=1.0, name="Decision tree panel")
    decision_tree(sl, DX, YB + 0.3, 42.8 - DX - 0.3, YBe - YB - 0.55, gedi)

    # ================= bottom strip: logos, acknowledgments, references, QR
    YS = 41.75
    box(sl, 0, YS - 0.1, 44, 44 - YS + 0.1, fill="DCE6DA", name="Bottom band")
    # logo positions = the author's hand placement in the SharePoint DRAFT1 copy (2026-11-17 12:17), kept exactly (EMU / 914400)
    picture(sl, ASSETS / "logo_biosphere2.png", 694944 / 914400, 38869806 / 914400, 4.4, None, name="Logo Biosphere 2")
    gl = ASSETS / "logo_gsrl.png"; gw, gh = fit(gl, h=1.75)
    picture(sl, gl, 4914533 / 914400, 38293493 / 914400, gw, gh, name="Logo GSRL")
    box(sl, L + 4.6 + gw + 0.2, YS + 0.08, 5.5, 1.8, fill="2E3D32")
    cl = ASSETS / "logo_calpoly_cafes_white.png"; cw_, ch2 = fit(cl, w=5.2)
    picture(sl, cl, L + 4.6 + gw + 0.35, YS + 0.08 + (1.8 - ch2) / 2, cw_, ch2, name="Logo Cal Poly CAFES")
    tx0 = L + 12.6; tw0 = R - 2.1 - tx0
    text(sl, tx0, YS, tw0, 2.0,
         [[("Acknowledgments  ", {"bold": True, "color": "6B5A2A", "size": 19}),
           ("Tau Schimmels, Jeff Larsen, Justin Beslity, Joost Van Haren and Jason Deleeuw; the Biosphere 2 Rainforest "
            "staff and sensor network; the Research Experiences for Undergraduates program, University of Arizona; "
            "the Cal Poly Geospatial Systems Research Lab, Dr. Marc Horney and Michael Alexander (drone flights and data); the Cal Poly "
            "Leaning Pine Arboretum and Tiffany Faulstich; Bartleson Ranch; the Working Trees app team; Jamie O'Kane "
            "(NRES); Lauren Young (CAFES grants); the Savanna Institute, the Agricultural Research Institute and the "
            "McIntire-Stennis Cooperative Forestry Research Program.", {"size": 18, "color": BAND_INK})],
          [("References  ", {"bold": True, "color": "6B5A2A", "size": 13}),
           ("Hyyppä et al. 2020, Remote Sens. 12:3327 · Wang et al. 2019, ISPRS J. 147:132 · Sibona et al. 2017, "
            "Forests 8:7 · Larjavaara & Muller-Landau 2013, Methods Ecol. Evol. 4:793 · Hancock et al. 2019, Earth "
            "Space Sci. 6:294 · Roy et al. 2021, Sci. Remote Sens. 4:100024 · Liang et al. 2018, ISPRS J. 144:137 · "
            "Lin 1989, Biometrics 45:255 · Nosek et al. 2018, PNAS 115:2600. Hypsometer image: Nikon Forestry Pro II (manufacturer photo). *Drone price: YellowScan quote YS2758 "
            "(2021, education price $160,960) + Inspired Flight quote Q024-299 (2024, $55,200).", {"size": 13})]],
         size=15, color=BAND_INK2, line=1.0, after=3)
    box(sl, R - 1.9, YS + 0.05, 1.9, 1.85, line=BAND_INK2, lw=1.0, dash=True)
    text(sl, R - 1.9, YS + 0.05, 1.9, 1.85, ["QR code:", "public", "Page (additional references and link to github repository with scripts used for the project)"], size=11, color="8A5A12", align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)

    out = OUTD / "AGU2026_poster_v17.pptx"; prs.save(out); print("->", out)


if __name__ == "__main__":
    main()
