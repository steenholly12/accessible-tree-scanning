"""Graphics for the public repository README, in the poster's colours and font.

Every number is read from the committed result tables (nothing is typed in by hand except the pipeline
labels). Runs on any machine with Python + matplotlib + numpy; no point clouds needed.

    py make_repo_graphics.py          -> graphics/*.png at the repository root
"""
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "graphics"
CROSS = ROOT / "00_cross_site" / "results" / "cross_site"
SITE = {"bartleson": ROOT / "02_orchard_Bartleson" / "results" / "2_analysis",
        "arboretum": ROOT / "03_arboretum" / "results" / "2_analysis"}
NAME = {"bartleson": "Lemon orchard", "arboretum": "Arboretum"}

# poster palette (AGU2026 poster v1.5)
BG, PANEL, DARK, BORDER = "#1B2821", "#2C3E33", "#1B2620", "#5E7866"
GOLD, WHITE, MUTED = "#E6D3A3", "#F1F3EC", "#B4BDAF"
PASS, NEAR, MISS, INFO = "#A9CF8C", "#EBD07A", "#D4A99C", "#DCE6EC"
LIME = "#C9E265"
# Times New Roman for text; DejaVu Sans only supplies the ✓ / ✗ glyphs Times lacks (per-glyph fallback)
plt.rcParams.update({"font.family": ["Times New Roman", "DejaVu Sans"],
                     "text.color": WHITE, "axes.labelcolor": WHITE, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.edgecolor": BORDER, "figure.facecolor": BG, "axes.facecolor": PANEL})


def cls_colour(c):
    c = c.upper()
    if c.startswith("PASS"):
        return PASS, "✓"
    if c.startswith("MARGINAL"):
        return NEAR, "~"
    if c.startswith("FAIL"):
        return MISS, "✗"
    return INFO, "·"


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("wrote", OUT / name)


def banner():
    fig = plt.figure(figsize=(12, 3.0))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 12); ax.set_ylim(0, 3); ax.axis("off")
    import numpy as np
    grad = np.linspace(0, 1, 256)[None, :]
    from matplotlib.colors import LinearSegmentedColormap
    ax.imshow(grad, extent=(0, 12, 0, 3), aspect="auto",
              cmap=LinearSegmentedColormap.from_list("g", ["#0E1511", "#1B2821", "#2F4A36"]))
    ax.text(0.45, 2.35, "AGU FALL MEETING 2026  ·  ACCESSIBLE TREE SCANNING", color=GOLD, fontsize=13,
            fontweight="bold")
    ax.text(0.45, 1.55, "An Accessible Ground-Reference Envelope", color=WHITE, fontsize=27)
    ax.text(0.45, 0.95, "for Ecosystem Remote Sensing", color=WHITE, fontsize=27)
    ax.text(0.45, 0.38, "What accessible scanning technology can and cannot measure in rainforest, orchard and "
            "arboretum settings", color=MUTED, fontsize=13, style="italic")
    for i, (c, s) in enumerate(((PASS, "✓"), (NEAR, "~"), (MISS, "✗"))):
        ax.add_patch(Rectangle((10.2 + i * 0.55, 2.05), 0.42, 0.42, color=c))
        ax.text(10.41 + i * 0.55, 2.26, s, color=DARK, ha="center", va="center", fontsize=16, fontweight="bold")
    save(fig, "banner.png")


def capability_full():
    rows = list(csv.DictReader(open(CROSS / "class_table.csv", encoding="utf-8")))
    sites = []
    for r in rows:
        if r["site"] not in sites:
            sites.append(r["site"])
    n = len(rows) + len(sites)
    fig = plt.figure(figsize=(13, 0.42 * n + 1.2))
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98]); ax.set_xlim(0, 13); ax.set_ylim(n + 1.6, 0); ax.axis("off")
    ax.text(0.1, 0.55, "Full capability map: every result, every site", fontsize=18, color=WHITE)
    ax.text(0.1, 1.15, "✓ meets the field standard   ~ near it   ✗ misses it   · descriptive / no pass line",
            fontsize=11, color=MUTED)
    y = 1.6
    for s in sites:
        ax.add_patch(Rectangle((0.1, y), 12.8, 0.9, color=DARK))
        ax.text(0.2, y + 0.45, s.upper(), color=GOLD, fontsize=11.5, fontweight="bold", va="center")
        y += 1
        for r in [r for r in rows if r["site"] == s]:
            col, sym = cls_colour(r["class"])
            ax.add_patch(Rectangle((0.1, y), 2.0, 0.9, color=col))
            ax.text(1.1, y + 0.45, f"{sym} {r['class'].split(' (')[0].title()}", color=DARK, fontsize=10.5,
                    ha="center", va="center", fontweight="bold")
            ax.text(2.25, y + 0.45, f"{r['metric']}", color=WHITE, fontsize=10.5, va="center", fontweight="bold")
            ax.text(4.35, y + 0.45, r["sensor"], color=MUTED, fontsize=10, va="center")
            res = r["result"]
            res = res if len(res) < 78 else res[:76] + "…"
            ax.text(7.0, y + 0.45, res, color=WHITE, fontsize=9.5, va="center")
            y += 1
    save(fig, "capability_map_full.png")


def pipeline():
    steps = [
        ("1  Collect", "Field crew: hypsometer height, DBH tape,\nphone app, GNSS tree positions",
         "Field forms · Working Trees app · Arrow 100"),
        ("2  Scan", "Drone lidar flight; walked backpack lidar;\nGEDI satellite shots downloaded",
         "YellowScan · Ouster OS0 · NASA GEDI"),
        ("3  Make point clouds", "Backpack: SLAM turns the walk into a 3-D cloud.\nDrone: ground + canopy height rasters",
         "ouster-cli (SLAM) · R: lidR (drone rasters)"),
        ("4  Line everything up", "Each walk is levelled and slid onto the drone\ncanopy until the shapes match",
         "Python: numpy, scipy"),
        ("5  Measure trees", "Height, crown width/volume, canopy cover,\ntrunk diameter, trees found",
         "Python: numpy, scipy, tifffile"),
        ("6  Compare + grade", "Each tool vs the ground reference;\npass / near / miss against fixed standards",
         "Python · pre-registered thresholds"),
        ("7  Share", "Capability map, tool guide, poster\nand these figures",
         "Python: matplotlib, python-pptx"),
    ]
    fig = plt.figure(figsize=(12, 7.6))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 12); ax.set_ylim(len(steps) + 0.9, 0); ax.axis("off")
    ax.text(0.4, 0.55, "How the data were processed, step by step", fontsize=20, color=WHITE)
    for i, (head, what, tools) in enumerate(steps):
        y = i + 1
        ax.add_patch(FancyBboxPatch((0.4, y), 11.2, 0.82, boxstyle="square,pad=0", fc=PANEL, ec=BORDER))
        ax.add_patch(Rectangle((0.4, y), 2.6, 0.82, color=DARK))
        ax.text(0.55, y + 0.41, head, color=GOLD, fontsize=14, fontweight="bold", va="center")
        ax.text(3.2, y + 0.41, what, color=WHITE, fontsize=11.5, va="center")
        ax.text(11.45, y + 0.41, tools, color=LIME, fontsize=10.5, va="center", ha="right", style="italic")
        if i < len(steps) - 1:
            ax.annotate("", xy=(1.7, y + 1.0), xytext=(1.7, y + 0.84),
                        arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.5))
    save(fig, "pipeline.png")


def trees_found():
    fig, ax = plt.subplots(figsize=(8, 4.6))
    labels, vals, cols, ns = [], [], [], []
    for s in ("bartleson", "arboretum"):
        d = json.load(open(SITE[s] / "pooled" / "detection_pooled.json"))
        for k, lab in (("drone", "drone lidar"), ("ouster", "backpack lidar")):
            labels.append(f"{NAME[s]}\n{lab}"); vals.append(100 * d[k]["rate"]); ns.append(d["n_field_trees"])
            cols.append(cls_colour(d[k]["cls"])[0])
    b = ax.bar(range(4), vals, color=cols, width=0.65)
    for i, (v, n) in enumerate(zip(vals, ns)):
        ax.text(i, v + 2, f"{v:.0f}%", ha="center", color=WHITE, fontsize=15, fontweight="bold")
        ax.text(i, 4, f"of {n}\ntrees", ha="center", color=DARK, fontsize=10)
    ax.axhline(90, color=GOLD, ls="--", lw=1); ax.text(3.45, 91.5, "90% standard", color=GOLD, ha="right", fontsize=10)
    ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=11, color=WHITE)
    ax.set_ylim(0, 110); ax.set_ylabel("surveyed trees found (%)")
    ax.set_title("Lidar finds nearly every orchard tree, but only about half in the Arboretum",
                 color=WHITE, fontsize=13, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout(); save(fig, "trees_found.png")


def gedi_vs_drone():
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.8))
    for ax, s in zip(axs, ("bartleson", "arboretum")):
        rows = [r for r in csv.DictReader(open(SITE[s] / "gedi" / "gedi_shots.csv")) if r["quality"] == "True"]
        x = [float(r["drone_p98"]) for r in rows]; y = [float(r["rh98"]) for r in rows]
        prim = [r["primary_set"] == "True" for r in rows]
        ax.scatter([a for a, p in zip(x, prim) if not p], [b for b, p in zip(y, prim) if not p], s=28,
                   color=MUTED, alpha=0.7, label="other quality shots")
        ax.scatter([a for a, p in zip(x, prim) if p], [b for b, p in zip(y, prim) if p], s=60, color=LIME,
                   edgecolor=DARK, label="pre-registered shots")
        hi = max(x + y) * 1.1
        ax.plot([0, hi], [0, hi], color=GOLD, lw=1, ls="--"); ax.text(hi * 0.97, hi * 0.9, "1:1", color=GOLD, ha="right")
        ax.set_xlim(0, hi); ax.set_ylim(min(0, min(y)) - 0.5, hi)
        ax.set_xlabel("drone lidar height, 98th percentile (m)"); ax.set_ylabel("GEDI RH98 (m)")
        ax.set_title(f"{NAME[s]} ({len(rows)} shots)", color=WHITE, loc="left", fontsize=13)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axs[0].legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=WHITE, fontsize=9, loc="lower right")
    fig.suptitle("Satellite (GEDI) height vs drone lidar: no usable agreement at these short, mixed sites",
                 color=WHITE, fontsize=13, x=0.02, ha="left")
    fig.tight_layout(); save(fig, "gedi_vs_drone.png")


def height_by_tool():
    d = json.load(open(CROSS / "method_offsets.json"))
    fig, ax = plt.subplots(figsize=(9, 4.6))
    items = []
    for s in ("bartleson", "arboretum"):
        h = d["sites"][s]["height"]
        for k, v in h.items():
            if isinstance(v, dict) and "rel_rmse_pct" in v and "own_crown" in k:
                items.append((NAME[s], k.replace("_own_crown_trees", "").replace("_", " "), v))
    for i, (site, tool, v) in enumerate(items):
        col = cls_colour(v.get("cls", ""))[0]
        ax.barh(i, v["rel_rmse_pct"], color=col, height=0.6)
        lo, hi = v.get("rel_rmse_pct_ci", [math.nan, math.nan])
        ax.plot([lo, hi], [i, i], color=WHITE, lw=1.5)
        ax.text(v["rel_rmse_pct"] + 0.6, i - 0.25, f"{v['rel_rmse_pct']:.0f}%", color=WHITE, fontsize=11)
    ax.set_yticks(range(len(items))); ax.set_yticklabels([f"{a}: {b}" for a, b, _ in items], color=WHITE)
    ax.invert_yaxis()
    for x, lab in ((10, "✓ ≤ 10%"), (20, "✗ > 20%")):
        ax.axvline(x, color=GOLD, ls="--", lw=1); ax.text(x + 0.3, len(items) - 0.4, lab, color=GOLD, fontsize=10)
    ax.set_xlabel("height error vs hypsometer (relative RMSE, %; bar = 95% interval)")
    ax.set_title("Height error by tool, trees with their own crown", color=WHITE, loc="left", fontsize=13)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout(); save(fig, "height_error_by_tool.png")


if __name__ == "__main__":
    banner(); capability_full(); pipeline(); trees_found(); gedi_vs_drone(); height_by_tool()
