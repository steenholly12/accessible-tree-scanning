"""Presentation figures (10/28), Bartleson: crown-edge rule, sensor-overlap profile, height error bracket. Result tables only.

fig_crown_edge_rule.png  Across-row crown width, Ouster vs drone, as the edge rule tightens (k = minimum Ouster returns
                         above 1 m per 0.5 m cell; k = 0 is the pre-registered primary). Two panels, one measure each,
                         with the frozen class bands (ERROR_THRESHOLDS 4: rel. RMS <= 10 / 22 %, CCC >= 0.95 / 0.90).
fig_overlap_profile.png  By pre-registered height band (7a), the share of the combined structure a single-sensor
                         survey would miss, pooled over the 8 confirmatory footprints with bootstrap CIs
                         (pooled_summary.json -> overlap; the numbers in METHODS 11).

fig_height_bracket.png   Each lidar's own height error, as a bracket: low end = its error if the ~0.4 m offset is the
                         hypsometer's (three-cornered hat), high end = the full offset if it is the lidar's
                         (pooled_summary.json -> height.reference_uncertainty, primary drone arm), on the frozen classes.

Style as fig_key_bartleson.py (drone blue, Ouster orange; palette validated, labels direct, no text overlap).
USAGE: py fig_key_bartleson_extra.py
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
DRONE, OUSTER = "#2a78d6", "#eb6834"
PASS_BG, MARG_BG = "#e3f3e3", "#fdf0d5"
OUT = sc.BART / "figures"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF})


def crown_edge():
    d = json.loads((sc.BART_ANALYSIS / "pooled" / "crown_edge_sensitivity.json").read_text())
    keys = list(d["by_k"]); ks = [0 if k.startswith("0") else int(k) for k in keys]
    w = [d["by_k"][k]["across_row_width"] for k in keys]; n = [d["by_k"][k]["n_pairs"] for k in keys]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    # (measure, axis label, class bands, y-limits, x of the band names, value-label offset in points)
    specs = [("rel_rmse_pct", "Relative RMS difference (%)", [(0, 10, PASS_BG, "PASS"), (10, 22, MARG_BG, "MARGINAL")], (0, 30), 10.6, (9, 4)),
             ("ccc", "Agreement, Lin's CCC", [(0.95, 1.0, PASS_BG, "PASS"), (0.90, 0.95, MARG_BG, "MARGINAL")], (0.2, 1.0), -0.6, (9, -13))]
    for ax, (key, lab, bands, lim, bx, off) in zip(axes, specs):
        for lo, hi, col, name in bands:
            ax.axhspan(lo, hi, color=col, zorder=0)
            ax.text(bx, (lo + hi) / 2, name, fontsize=8, color=INK2, va="center")
        y = [m[key] for m in w]; ci = [m[key + "_ci"] for m in w]
        ax.vlines(ks, [c[0] for c in ci], [c[1] for c in ci], color=OUSTER, lw=2, alpha=0.45)
        ax.plot(ks, y, color=OUSTER, lw=2, marker="o", ms=8, markeredgecolor=SURF, markeredgewidth=2, zorder=3)
        for x, v in zip(ks, y):
            ax.annotate(f"{v:.1f}" if key == "rel_rmse_pct" else f"{v:.2f}", (x, v), textcoords="offset points",
                        xytext=off, fontsize=8, color=INK)
        ax.set_xticks(ks); ax.set_xticklabels(["0\n(primary)", "2", "5", "10"]); ax.set_xlim(-0.8, 12.6); ax.set_ylim(*lim)
        ax.set_xlabel("Edge rule k: Ouster returns above 1 m needed per crown cell"); ax.set_ylabel(lab)
        ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    axes[0].set_title("Width error falls into PASS once sparse edge cells are dropped", loc="left", fontsize=10, color=INK)
    axes[1].set_title("CCC stays just under 0.90: lemon crowns vary little", loc="left", fontsize=10, color=INK)
    fig.text(0.01, 0.01, f"Across-row crown width, Ouster vs drone, Bartleson, {len(d['footprints'])} footprints; crown pairs n = "
             f"{min(n)}-{max(n)}; bars = 95% bootstrap CI. k = 5 is fixed in advance for the Arboretum.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(OUT / "fig_crown_edge_rule.png", dpi=200); plt.close(fig)


def overlap_profile():
    """Pre-registered bands (PREREGISTRATION 7a) from pooled_summary.json -> overlap, with bootstrap CIs. The > 4 m band
    (0.4% of voxels, mostly Ouster returns above the lemon canopy) is reported as a note, as in METHODS 11."""
    o = json.loads((sc.BART_ANALYSIS / "pooled" / "pooled_summary.json").read_text())["overlap"]
    bands = ["0.1-0.5 m", "0.5-1 m", "1-2 m", "2-4 m"]
    cell = [o["cells"][f"primary | all | {b}"] for b in bands]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    h = 0.36
    for off, key, col, name in ((h / 2, "missed_if_drone_only", DRONE, "Drone-only survey misses"),
                                (-h / 2, "missed_if_ouster_only", OUSTER, "Ouster-only survey misses")):
        ys = [i + off for i in range(len(bands))]; v = [100 * c[key]["mean"] for c in cell]
        lo = [100 * c[key]["ci"][0] for c in cell]; hi = [100 * c[key]["ci"][1] for c in cell]
        ax.barh(ys, v, height=h - 0.04, color=col, label=name, zorder=2)
        ax.hlines(ys, lo, hi, color=INK2, lw=1.2, zorder=3)
        for y, val, top in zip(ys, v, hi):
            ax.text(max(top, val) + 0.3, y, f"{val:.1f}%", va="center", fontsize=8, color=INK, zorder=4,
                    bbox=dict(facecolor=SURF, edgecolor="none", pad=1.5))
    ax.axvline(10, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(10.25, 1.5, "10%: a sensor's unique view\ncounts as material\n(pre-registered)", fontsize=8, color=INK2, va="center")
    ax.set_yticks(range(len(bands))); ax.set_yticklabels(bands); ax.set_ylabel("Height band")
    ax.set_xlim(0, 16); ax.set_xlabel("Share of the combined structure in the band that one sensor alone misses (%)")
    ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title("In the open orchard, either lidar alone sees almost all of the tree", loc="left", fontsize=10, color=INK)
    fig.text(0.01, 0.01, f"Bartleson, {len(o['footprints'])} footprints pooled; lines = 95% bootstrap CI. Above 4 m (0.4% of voxels,\n"
             "mostly Ouster returns over the canopy) not shown.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(OUT / "fig_overlap_profile.png", dpi=200); plt.close(fig)
    return max(100 * c["missed_if_drone_only"]["mean"] for c in cell), max(100 * c["missed_if_ouster_only"]["mean"] for c in cell)


def height_bracket():
    ru = json.loads((sc.BART_ANALYSIS / "pooled" / "pooled_summary.json").read_text())["height"]["reference_uncertainty"]["drone max-CHM (primary)"]
    rows = [("Drone lidar", DRONE, ru["bracket_drone"]), ("Ouster backpack", OUSTER, ru["bracket_ouster"])]
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    for lo, hi, col, name in ((0, 10, PASS_BG, "PASS"), (10, 20, MARG_BG, "MARGINAL"), (20, 24, "#f8e1e1", "FAIL")):
        ax.axvspan(lo, hi, color=col, zorder=0); ax.text((lo + hi) / 2, 1.62, name, ha="center", fontsize=8, color=INK2)
    for y, (name, col, b) in enumerate(rows):
        a, c = b["rel_pct"]
        ax.hlines(y, a, c, color=col, lw=6, zorder=2, capstyle="round")
        for x, mm, lab in ((a, b["error_if_bias_is_hypsometer_m"], "offset is the hypsometer's"),
                           (c, b["error_if_bias_is_lidar_m"], "offset is the lidar's")):
            ax.plot([x], [y], marker="o", ms=9, color=col, markeredgecolor=SURF, markeredgewidth=2, zorder=3)
            ax.annotate(f"{x:.1f}% ({mm:.2f} m)\nif the {lab}", (x, y), textcoords="offset points",
                        xytext=(0, -14), ha="center", va="top", fontsize=7.5, color=INK, zorder=4,
                        bbox=dict(facecolor=SURF, edgecolor="none", pad=1.5, alpha=0.9))
    hyp = ru["sigma_hypsometer_pct_of_mean_height"]
    ax.axvline(hyp, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(hyp + 0.2, 1.38, f"hypsometer's own random error {hyp:.1f}%", fontsize=7.5, color=INK2, va="center")
    ax.set_yticks([0, 1]); ax.set_yticklabels([r[0] for r in rows]); ax.set_ylim(-0.95, 1.8); ax.set_xlim(-1, 24)
    mean_h = ru["sigma_hypsometer_m"] / ru["sigma_hypsometer_pct_of_mean_height"] * 100
    ax.set_xlabel(f"Height error, % of mean tree height ({mean_h:.1f} m)"); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    ax.set_title("Lidar height: PASS or MARGINAL, depending on who owns the 0.4 m offset", loc="left", fontsize=10, color=INK)
    fig.text(0.01, 0.01, f"Bartleson, n = {ru['n']} trees; three-cornered hat (lidar errors are lower bounds). A pole check would close "
             "the bracket.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(OUT / "fig_height_bracket.png", dpi=200); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True); crown_edge(); md, mo = overlap_profile(); height_bracket()
    print(f"wrote fig_crown_edge_rule.png, fig_overlap_profile.png, fig_height_bracket.png (max missed: drone-only {md:.1f}%, Ouster-only {mo:.1f}%)")


if __name__ == "__main__":
    main()
