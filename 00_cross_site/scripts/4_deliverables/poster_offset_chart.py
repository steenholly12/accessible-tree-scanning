"""Poster chart: how far each tool sits from the field reference (offset) and how much it scatters. 2026-11-16.

WHY (audit 2026-11-16, F3; s13 2026-11-16): at the orchard every tool reads above the hypsometer by a similar amount
with little scatter, so one PASS / MARGINAL / FAIL word hides the pattern. One row per tool: faint dots = trees,
big dot = mean offset, bar = +/- 1 SD, shaded band = the 10% tolerance (10% of mean field height).
Reads only results/cross_site/method_offsets_per_tree.csv + method_offsets.json (14_app_vs_field.py). Any machine.

USAGE: py poster_offset_chart.py          -> results/cross_site/poster_figures/method_offsets.png (dark, one image)
       py poster_offset_chart.py --light  -> method_offsets_light_{1,2,3}.png: one light "spreadsheet-style" panel per
                                            chart, for the cream boxes on poster v1.7 (2026-12-01)
"""
import sys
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

LIGHT = "--light" in sys.argv
if LIGHT:   # same hues, darker, so they read on the panel in the bottom-strip colour (DCE6DA, v1.8)
    INK, INK2, GRID = "#1B2620", "#3F4A41", "#9FAA9C"
    # v1.9: darker so values read on DCE6DA (contrast 4.9-6.0 : 1)
    COL = dict(app="#7A5C0C", photos="#46613F", drone="#356B22", ouster="#6B4E2A")
    FS = 24
    FIGSIZE = (8.41, 6.24)            # v1.15: beige panel inside a light-green frame in a 9.17 x 7.0 in box
BAND = "#3E5A45" if LIGHT else None   # semi-transparent over the tree-style card (v1.12)


def main():
    rows = list(csv.DictReader(open(RES / "method_offsets_per_tree.csv")))
    summ = json.loads((RES / "method_offsets.json").read_text())["sites"]
    num = lambda v: float(v) if v not in ("", None) else float("nan")
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman"], "font.size": FS,
                         "axes.edgecolor": GRID, "text.color": INK, "xtick.color": INK2, "ytick.color": INK})
    if LIGHT:
        figs = [plt.figure(figsize=FIGSIZE, facecolor="none") for _ in range(3)]
        axes = [f.add_axes([0.33, 0.18, 0.64, 0.68]) for f in figs]
    else:
        fig, axes = plt.subplots(1, 3, figsize=FIGSIZE, gridspec_kw=dict(width_ratios=[1, 1, 1], wspace=0.42))

    def panel(ax, title, items, band, unit, xlim, fmt):
        """items: (row label, colour, per-tree offsets)."""
        if LIGHT:
            ax.axvspan(-band, band, color=BAND, alpha=0.18, lw=0, zorder=0)
            ax.grid(axis="x", color="#3E5A45", alpha=0.18, lw=1, zorder=0); ax.set_axisbelow(True)
        else:
            ax.axvspan(-band, band, color=INK, alpha=0.09, lw=0)
        ax.axvline(0, color=INK2, lw=1.2)
        for k, (lab, col, d) in enumerate(items):
            y = len(items) - 1 - k; d = d[np.isfinite(d)]
            shown = np.clip(d, *xlim)
            ax.scatter(shown, y + RNG.uniform(-0.2, 0.2, len(d)), s=34, color=col, alpha=0.3, lw=0, zorder=2)
            m, s = d.mean(), d.std(ddof=1)
            ax.plot([max(m - s, xlim[0]), min(m + s, xlim[1])], [y, y], color=col, lw=10, solid_capstyle="butt", zorder=3)
            ax.scatter([min(m, xlim[1])], [y], s=420 if LIGHT else 520, color=col,
                       edgecolor="#F4EFE0" if LIGHT else "#0E1510", lw=2, zorder=4)
            ax.text(0.995, y + 0.3, fmt.format(m, s) + f" {unit}", transform=ax.get_yaxis_transform(), va="center",
                    ha="right", color=col, fontsize=FS, fontweight="bold")
            ax.text(0.995, y - 0.3, f"n = {len(d)}", transform=ax.get_yaxis_transform(), va="center", ha="right",
                    color=INK2, fontsize=FS - 6)
        ax.set_yticks(range(len(items))); ax.set_yticklabels([i[0] for i in items][::-1])
        ax.set_ylim(-0.6, len(items) - 0.35); ax.set_xlim(*xlim)
        ax.set_xlabel(f"offset from the {'tape' if unit == 'cm' else 'hypsometer'} ({unit})", color=INK2, fontsize=FS - 3)
        if LIGHT:
            ax.figure.text(0.03, 0.94, title, fontsize=FS + 4, fontweight="bold", color=INK, va="center")
        else:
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
    if LIGHT:
        for i, f in enumerate(figs, 1):
            out = OUT.with_name(f"method_offsets_light_{i}.png")
            f.savefig(out, dpi=300, transparent=True); print("->", out)
        return
    fig.subplots_adjust(left=0.075, right=0.995, top=0.86, bottom=0.17)
    fig.savefig(OUT, dpi=300, transparent=True)
    print("->", OUT)


if __name__ == "__main__" and "--pct" not in sys.argv:
    main()


# ---------------------------------------------------------------------------------------------------------------
# v1.17 (2026-12-03): light panels in PERCENT of the ground value, shared height scale, title-case titles,
# near-black text, more axis spacing, and a plain-language caption under each chart.
#     py poster_offset_chart.py --pct   -> poster_figures/method_offsets_pct_{1,2,3}.png
PCT_HEIGHT_LIM = (-40, 90)         # both height charts share this scale
PCT_TRUNK_LIM = (-100, 500)        # backpack trunks run +200-350 %: own scale, clipped trees marked at the edge
CAP_PT = 25                        # chart caption size (printed pt; figures are placed at true size)
PCT_CAPTION = {
    # v1.20: says which statistic; v1.24: shorter so each fits 2 lines at 25 pt
    "height": "Mean ± 1 SD vs the hypsometer, % of tree height; map grades use % error.",
    "trunk": "Mean ± 1 SD vs the tape, % of trunk diameter.",
}


def main_pct():
    import textwrap
    rows = list(csv.DictReader(open(RES / "method_offsets_per_tree.csv")))
    num = lambda v: float(v) if v not in ("", None) else float("nan")
    ink, ink2, spine = "#121A14", "#26302A", "#5A645C"
    # v1.19: four clearly different hues, checked for deuteranopia/protanopia (worst pair dE 12.5, was 1.4-8.0)
    col = dict(app="#A67C00", photos="#4F6A8A", drone="#3F8A26", ouster="#5E2416")
    fs = 23
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman"], "font.size": fs,
                         "axes.edgecolor": spine, "text.color": ink, "xtick.color": ink, "ytick.color": ink})

    def pct(site, c, ref, own=True):
        a = np.array([(num(r[c]) - num(r[ref])) / num(r[ref]) * 100 for r in rows
                      if r["site"] == site and (r["own_crown"] == "True" or not own)], float)
        return a[np.isfinite(a)]

    def chart(fname, title, items, xlim, xlabel, caption):
        offs = [(lab, int((d > xlim[1]).sum() + (d < xlim[0]).sum())) for lab, _, d in items]
        by_tool = {}                            # "Backpack, Orchard" -> tool "backpack", site "orchard"
        for lab, n in offs:
            if n:
                tool, _, site = lab.partition(",")
                by_tool.setdefault(tool.split()[0].lower(), []).append((site.strip().lower(), n))
        parts = []
        for tool, ss in by_tool.items():
            tot = sum(n for _, n in ss)
            where = f" ({', '.join(f'{n} {s}' for s, n in ss)})" if len(ss) > 1 else ""
            parts.append(f"{tot} {tool} tree{'s' if tot > 1 else ''}{where}")
        if parts:
            caption = caption + " Off scale: " + "; ".join(parts) + "."
        # v1.24: caption at 25 pt (author's request); the plot sits higher so the extra caption lines fit below it
        H = 6.24; bottom = (0.035 * H + 2 * CAP_PT * 1.2 / 72 + 0.95) / H; top = 0.87
        fig = plt.figure(figsize=(8.41, H), facecolor="none")
        ax = fig.add_axes([0.38, bottom, 0.31, top - bottom] if xlim == PCT_TRUNK_LIM
                          else [0.30, bottom, 0.43, top - bottom])
        ax.axvspan(-10, 10, color="#3E5A45", alpha=0.16, lw=0, zorder=0)
        ax.grid(axis="x", color="#3E5A45", alpha=0.22, lw=1, zorder=0); ax.set_axisbelow(True)
        ax.axvline(0, color=ink, lw=1.4, zorder=1)
        for k, (lab, c, d) in enumerate(items):
            y = len(items) - 1 - k
            shown = np.clip(d, *xlim)
            ax.scatter(shown, y + RNG.uniform(-0.2, 0.2, len(d)), s=30, color=c, alpha=0.35, lw=0, zorder=2)
            m, s = d.mean(), d.std(ddof=1)
            ax.plot([max(m - s, xlim[0]), min(m + s, xlim[1])], [y, y], color=c, lw=9, solid_capstyle="butt", zorder=3)
            ax.scatter([np.clip(m, *xlim)], [y], s=380, color=c, edgecolor="#F4EFE0", lw=2, zorder=4)
            # v1.22: value and n at 24 pt (printed size; the figure is placed at true size); off-scale counts -> caption
            ax.text(1.03, y + 0.19, f"{m:+.0f}% ± {s:.0f}%", transform=ax.get_yaxis_transform(), ha="left",
                    va="center", color=c, fontsize=24, fontweight="bold")
            ax.text(1.03, y - 0.27, f"n = {len(d)}", transform=ax.get_yaxis_transform(), ha="left", va="center",
                    color=ink2, fontsize=24)
        ax.set_yticks(range(len(items))); ax.set_yticklabels([i[0] for i in items][::-1])
        ax.set_ylim(-0.6, len(items) - 0.35); ax.set_xlim(*xlim)
        if xlim == PCT_TRUNK_LIM:
            ax.set_xticks([0, 200, 400])
        else:
            ax.set_xticks([-25, 0, 25, 50])
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0%"))
        ax.tick_params(axis="y", length=0, labelsize=fs - 1, colors=ink)
        ax.tick_params(axis="x", length=5, width=1.2, labelsize=fs - 4, colors=ink, pad=6)
        ax.set_xlabel(xlabel, color=ink, fontsize=fs - 2, labelpad=12)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_linewidth(1.4)
        ax.set_facecolor("none")
        fig.text(0.03, 0.93, title, fontsize=fs + 5, fontweight="bold", color=ink, va="center")
        # widest wrap whose rendered caption stays inside the panel (measured, not guessed); must be 2 lines so all
        # three panels keep the same plot height
        r = fig.canvas.get_renderer()
        for w in range(80, 30, -1):
            t = fig.text(0.03, 0.035, "\n".join(textwrap.wrap(caption, w)), fontsize=CAP_PT, color=ink2,
                         va="bottom", linespacing=1.2)
            if t.get_window_extent(r).x1 <= 0.98 * fig.bbox.x1:
                break
            t.remove()
        assert len(textwrap.wrap(caption, w)) <= 2, (fname, textwrap.wrap(caption, w))
        out = OUT.with_name(fname)
        fig.savefig(out, dpi=300, transparent=True); plt.close(fig); print("->", out)

    chart("method_offsets_pct_1.png", "Lemon Orchard Tree Height",
          [("Phone App", col["app"], pct("bartleson", "h_app", "h_field")),
           ("Drone Photos", col["photos"], pct("bartleson", "h_drone_photos", "h_field")),
           ("Drone Lidar", col["drone"], pct("bartleson", "h_drone", "h_field")),
           ("Backpack Lidar", col["ouster"], pct("bartleson", "h_ouster", "h_field"))],
          PCT_HEIGHT_LIM, "Difference from Hypsometer (% of Tree Height)", PCT_CAPTION["height"])
    chart("method_offsets_pct_2.png", "Arboretum Tree Height",
          [("Phone App", col["app"], pct("arboretum", "h_app", "h_field")),
           ("Drone Lidar", col["drone"], pct("arboretum", "h_drone", "h_field")),
           ("Backpack Lidar", col["ouster"], pct("arboretum", "h_ouster", "h_field"))],
          PCT_HEIGHT_LIM, "Difference from Hypsometer (% of Tree Height)", PCT_CAPTION["height"])
    tr = lambda site, c: pct(site, c, "dbh_tape_cm", own=False)
    chart("method_offsets_pct_3.png", "Trunk Diameter, Both Sites",
          [("App, Orchard", col["app"], tr("bartleson", "dbh_app_cm")),
           ("App, Arboretum", col["app"], tr("arboretum", "dbh_app_cm")),
           ("Backpack, Orchard", col["ouster"], tr("bartleson", "dbh_ouster_cm")),
           ("Backpack, Arboretum", col["ouster"], tr("arboretum", "dbh_ouster_cm"))],
          PCT_TRUNK_LIM, "Difference from Tape (% of Trunk Diameter)", PCT_CAPTION["trunk"])


if __name__ == "__main__" and "--pct" in sys.argv:
    main_pct()
