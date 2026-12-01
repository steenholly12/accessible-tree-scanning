"""Poster chart: how far each tool sits from the field reference (offset) and how much it scatters. 2026-11-16.

WHY (audit 2026-11-16, F3; s13 2026-11-16): at the orchard every tool reads above the hypsometer by a similar amount
with little scatter, so one PASS / MARGINAL / FAIL word hides the pattern. One row per tool: faint dots = trees,
big dot = mean offset, bar = +/- 1 SD, shaded band = the 10% tolerance (10% of mean field height).
Reads only results/cross_site/method_offsets_per_tree.csv + method_offsets.json (14_app_vs_field.py). Any machine.

USAGE: py poster_offset_chart.py  -> results/cross_site/poster_figures/method_offsets.png
"""
import csv
import json
from pathlib import Path

import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve()
RES = HERE.parents[2] / "results" / "cross_site"
OUT = RES / "poster_figures" / "method_offsets.png"

# palette = build_poster_pptx / poster_figures_print (v5)
INK, INK2, GRID = "#EEF1EA", "#A7B0A2", "#3A4A3E"
COL = dict(app="#E2CC6A", photos="#8FA58C", drone="#A9D18E", ouster="#EDE3C4")
FS = 26                                   # the figure is placed at its true size, so this is the printed point size
FIGSIZE = (29.0, 5.6)
RNG = np.random.default_rng(20261116)


def main():
    rows = list(csv.DictReader(open(RES / "method_offsets_per_tree.csv")))
    summ = json.loads((RES / "method_offsets.json").read_text())["sites"]
    num = lambda v: float(v) if v not in ("", None) else float("nan")
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman"], "font.size": FS,
                         "axes.edgecolor": GRID, "text.color": INK, "xtick.color": INK2, "ytick.color": INK})
    fig, axes = plt.subplots(1, 3, figsize=FIGSIZE, gridspec_kw=dict(width_ratios=[1, 1, 1], wspace=0.42))

    def panel(ax, title, items, band, unit, xlim, fmt):
        """items: (row label, colour, per-tree offsets)."""
        ax.axvspan(-band, band, color=INK, alpha=0.09, lw=0)
        ax.axvline(0, color=INK2, lw=1.2)
        for k, (lab, col, d) in enumerate(items):
            y = len(items) - 1 - k; d = d[np.isfinite(d)]
            shown = np.clip(d, *xlim)
            ax.scatter(shown, y + RNG.uniform(-0.2, 0.2, len(d)), s=34, color=col, alpha=0.3, lw=0, zorder=2)
            m, s = d.mean(), d.std(ddof=1)
            ax.plot([max(m - s, xlim[0]), min(m + s, xlim[1])], [y, y], color=col, lw=10, solid_capstyle="butt", zorder=3)
            ax.scatter([min(m, xlim[1])], [y], s=520, color=col, edgecolor="#0E1510", lw=2, zorder=4)
            ax.text(0.995, y + 0.3, fmt.format(m, s) + f" {unit}", transform=ax.get_yaxis_transform(), va="center",
                    ha="right", color=col, fontsize=FS, fontweight="bold")
            ax.text(0.995, y - 0.3, f"n = {len(d)}", transform=ax.get_yaxis_transform(), va="center", ha="right",
                    color=INK2, fontsize=FS - 6)
        ax.set_yticks(range(len(items))); ax.set_yticklabels([i[0] for i in items][::-1])
        ax.set_ylim(-0.6, len(items) - 0.35); ax.set_xlim(*xlim)
        ax.set_xlabel(f"offset from the {'tape' if unit == 'cm' else 'hypsometer'} ({unit})", color=INK2, fontsize=FS - 3)
        ax.set_title(title, loc="left", fontsize=FS + 2, fontweight="bold", color=INK, pad=14)
        ax.tick_params(length=0, labelsize=FS - 2); ax.tick_params(axis="x", labelsize=FS - 4)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.set_facecolor("none")

    def offs(site, col, ref="h_field", own_only=True):
        return np.array([num(r[col]) - num(r[ref]) for r in rows
                         if r["site"] == site and (r["own_crown"] == "True" or not own_only)], float)

    hb = summ["bartleson"]["height"]["drone_lidar_own_crown_trees"]["mean_ref"]
    ha = summ["arboretum"]["height"]["drone_lidar_own_crown_trees"]["mean_ref"]
    panel(axes[0], "Lemon orchard · height",
          [("Phone app", COL["app"], offs("bartleson", "h_app")), ("Drone photos", COL["photos"], offs("bartleson", "h_drone_photos")),
           ("Drone lidar", COL["drone"], offs("bartleson", "h_drone")), ("Backpack", COL["ouster"], offs("bartleson", "h_ouster"))],
          0.10 * hb, "m", (-0.6, 2.1), "{:+.2f} ± {:.2f}")
    panel(axes[1], "Arboretum · height",
          [("Phone app", COL["app"], offs("arboretum", "h_app")), ("Drone lidar", COL["drone"], offs("arboretum", "h_drone")),
           ("Backpack", COL["ouster"], offs("arboretum", "h_ouster"))],
          0.10 * ha, "m", (-4.5, 8.5), "{:+.2f} ± {:.2f}")
    trunk = lambda site, col: offs(site, col, "dbh_tape_cm", own_only=False)
    panel(axes[2], "Trunk diameter · both sites",
          [("App, orchard", COL["app"], trunk("bartleson", "dbh_app_cm")), ("App, Arboretum", COL["app"], trunk("arboretum", "dbh_app_cm")),
           ("Backpack, orchard", COL["ouster"], trunk("bartleson", "dbh_ouster_cm")),
           ("Backpack, Arb.", COL["ouster"], trunk("arboretum", "dbh_ouster_cm"))],
          4.0, "cm", (-25, 125), "{:+.0f} ± {:.0f}")
    fig.subplots_adjust(left=0.075, right=0.995, top=0.86, bottom=0.17)
    fig.savefig(OUT, dpi=300, transparent=True)
    print("->", OUT)


if __name__ == "__main__":
    main()
