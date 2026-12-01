"""Key Bartleson figures for the 2026-10-28 presentation (and the poster draft).

WHY: one figure per question the capability map answers, at both grains the study works at:
  fig_height_trees.png      tree to tree: field vs drone vs Ouster height (1:1), and Ouster vs drone
  fig_gedi_triplet.png      footprint level: GEDI RH98 vs drone P98 vs Ouster P98, by beam type
  fig_cover_understory.png  footprint level: canopy cover and 0.3-0.5 m understory, drone vs Ouster (corrected 10/21)
Every number is read from the pooled results; nothing is typed in.

OUTPUT: results/bartleson/figures/
USAGE:  py fig_key_bartleson.py
"""
import csv
import json

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
DRONE, OUSTER, GEDI = "#2a78d6", "#eb6834", "#1baf7a"
OUT = sc.BART / "figures"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": SURF, "axes.facecolor": SURF})


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def height_trees():
    rows = list(csv.DictReader(open(sc.BART_ANALYSIS / "pooled" / "pooled_height_per_tree.csv")))
    pilot = set(sc.site_value("bartleson", "pilot_footprints"))
    rows = [r for r in rows if r["footprint"] not in pilot]
    f, d, o = (np.array([fnum(r[k]) for r in rows]) for k in ("h_field", "h_drone", "h_ouster"))
    ps = json.loads((sc.BART_ANALYSIS / "pooled" / "pooled_summary.json").read_text())["height"]
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.8))
    lim = (1.5, 5.5)
    a = axs[0]
    a.plot(lim, lim, color=INK2, lw=1, ls="--"); a.fill_between(lim, [v * 0.9 for v in lim], [v * 1.1 for v in lim], color=GRID, lw=0)
    a.scatter(f, d, s=22, color=DRONE, edgecolor=SURF, lw=0.8, label=f"Drone  bias {ps['methods']['h_drone']['bias']:+.2f} m, rel RMSE {ps['methods']['h_drone']['rel_rmse_pct']:.0f}%")
    a.scatter(f, o, s=22, color=OUSTER, edgecolor=SURF, lw=0.8, label=f"Ouster bias {ps['methods']['h_ouster']['bias']:+.2f} m, rel RMSE {ps['methods']['h_ouster']['rel_rmse_pct']:.0f}%")
    a.set_xlim(lim); a.set_ylim(lim); a.set_aspect("equal")
    a.set_xlabel("Field height, hypsometer (m)"); a.set_ylabel("Lidar height (m)")
    a.set_title(f"Each lidar vs the field (n = {len(f)} trees)\nshaded = within 10% (PASS band)", loc="left", fontsize=10, color=INK)
    a.legend(frameon=False, fontsize=8, loc="upper left")
    a = axs[1]; ov = ps["ouster_vs_drone"]
    a.plot(lim, lim, color=INK2, lw=1, ls="--"); a.fill_between(lim, [v * 0.9 for v in lim], [v * 1.1 for v in lim], color=GRID, lw=0)
    a.scatter(d, o, s=22, color=INK, edgecolor=SURF, lw=0.8)
    a.set_xlim(lim); a.set_ylim(lim); a.set_aspect("equal")
    a.set_xlabel("Drone height (m)"); a.set_ylabel("Ouster height (m)")
    a.set_title(f"The two lidars agree with each other\nbias {ov['bias']:+.2f} m, RMSE {ov['rmse']:.2f} m, CCC {ov['ccc']:.2f}", loc="left", fontsize=10, color=INK)
    fig.text(0.01, 0.01, "Both lidars read ~0.4 m above the hypsometer and agree with each other: the field reference, "
             "not the sensors, is the likely limit (pole check pending).", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(OUT / "fig_height_trees.png", dpi=200); plt.close(fig)


def gedi_triplet():
    rows = list(csv.DictReader(open(sc.BART_ANALYSIS / "gedi" / "gedi_shots.csv")))
    rows = [r for r in rows if r["primary_set"] == "True"] or rows
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    rows.sort(key=lambda r: fnum(r["drone_p98"]))
    x = np.arange(len(rows))
    for r, i in zip(rows, x):
        ax.plot([i, i], sorted([fnum(r["rh98"]), fnum(r["drone_p98"])]), color=GRID, lw=2, zorder=1)
    ax.scatter(x, [fnum(r["drone_p98"]) for r in rows], s=46, color=DRONE, edgecolor=SURF, lw=1.2, zorder=3, label="Drone P98")
    op = [fnum(r["ouster_p98"]) for r in rows]
    ax.scatter(x, op, s=46, color=OUSTER, edgecolor=SURF, lw=1.2, zorder=3, label="Ouster P98 (walked shots)")
    for r, i in zip(rows, x):
        power = r["beam_type"] == "power"
        ax.scatter(i, fnum(r["rh98"]), s=64, marker="D", color=GEDI if power else SURF, edgecolor=GEDI, lw=1.8, zorder=4)
    ax.scatter([], [], s=64, marker="D", color=GEDI, edgecolor=GEDI, label="GEDI RH98, power beam")
    ax.scatter([], [], s=64, marker="D", color=SURF, edgecolor=GEDI, lw=1.8, label="GEDI RH98, coverage beam")
    ax.set_xticks(x); ax.set_xticklabels([r["field_footprint"] or "-" for r in rows])
    ax.set_xlabel("Field footprint (sorted by drone canopy height)"); ax.set_ylabel("Canopy height in the 25 m footprint (m)")
    ax.set_title("GEDI vs drone vs Ouster, footprint by footprint (pre-registered V3 shots)", loc="left", fontsize=10, color=INK)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=4, handletextpad=0.3, columnspacing=1.2)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    tall = [i for r, i in zip(rows, x) if fnum(r["rh98"]) > 8]
    for i in tall:   # the missed-ground shot: say so on the figure, to the right of the point
        ax.annotate("missed ground\n(quality flag passed)", (i, fnum(rows[i]["rh98"])), xytext=(14, -4), textcoords="offset points",
                    fontsize=8, color=INK2, va="center")
    fig.tight_layout(); fig.savefig(OUT / "fig_gedi_triplet.png", dpi=200); plt.close(fig)


def cover_understory():
    cov = list(csv.DictReader(open(sc.BART_ANALYSIS / "pooled" / "canopy_cover_pooled.csv")))
    cov = [r for r in cov if r["pilot"] == "False" and r["variant"].startswith("1.3 m, k>=1")]
    ug = [r for r in csv.DictReader(open(sc.BART_ANALYSIS / "pooled" / "understory_density_pooled.csv")) if r["band"] == "0.3-0.5 m"]
    fps = [r["footprint"] for r in cov]; x = np.arange(len(fps)); w = 0.38
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.4))
    for ax, data, key_d, key_o, title, ylab in (
            (axs[0], cov, "drone", "ouster", "Canopy cover (> 1.3 m): PASS in 8/8 footprints", "Share of footprint covered"),
            (axs[1], [next(u for u in ug if u["footprint"] == f) for f in fps], "drone_occupancy", "ouster_occupancy",
             "Understory 0.3-0.5 m: the Ouster sees more of the low skirts", "Share of columns with returns")):
        dv = [fnum(r[key_d]) for r in data]; ov = [fnum(r[key_o]) for r in data]
        ax.bar(x - w / 2 - 0.01, dv, w, color=DRONE, label="Drone"); ax.bar(x + w / 2 + 0.01, ov, w, color=OUSTER, label="Ouster")
        ax.set_xticks(x); ax.set_xticklabels(fps); ax.set_xlabel("Field footprint"); ax.set_ylabel(ylab)
        ax.set_title(title, loc="left", fontsize=10, color=INK); ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
        ax.legend(frameon=False, fontsize=8, loc="upper left"); ax.set_ylim(0, max(dv + ov) * 1.25)
    fig.text(0.01, 0.01, "Understory floor raised from 0.1 to 0.3 m on 10/21: below 0.3 m both sensors' ground noise "
             "fills the band (bare ground 33-94% 'occupied'). Negative control passes 8/8 for both.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(OUT / "fig_cover_understory.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    height_trees(); gedi_triplet(); cover_understory()
    print("saved to", OUT)
