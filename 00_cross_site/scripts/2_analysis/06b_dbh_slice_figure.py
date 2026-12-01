"""Step 6b - Stem slice pictures: what the walked Ouster sees at DBH height, for a good fit and a failure (A3).

WHY: 06 gives a number per stem; this shows the slice behind it, so a reader can see why a fit works or fails.
It reproduces 06 exactly (same slice, seed, RANSAC sequence and seed 20261019, processed in 06's tree order) and
draws the slice points (top view), the Ouster circle (solid) and the tape diameter at the same centre (dashed).

USAGE
  py 06b_dbh_slice_figure.py --site arboretum --trees 1:13.2 5:21.1 1:8.2 4:25.4
     -> results/<site>/2_analysis/pooled/dbh_slices.png   (footprint:label pairs, drawn in the order given)
"""
import argparse
import importlib.util
import json
import os  # noqa: E402
import sys  # noqa: E402
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site as rs  # noqa: E402

spec = importlib.util.spec_from_file_location("dbh", Path(__file__).with_name("06_stem_dbh.py"))
dbh = importlib.util.module_from_spec(spec); spec.loader.exec_module(dbh)
VIEW_M = 0.8
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
OUSTER_C, TAPE_C = "#2a78d6", "#eb6834"


def slices(site, fp, field_frame):
    """Replay 06 for one footprint; return {label: dict(xy, fit, tape_cm, seed)} for every attempted stem."""
    walk = next(rs_dir for name, f, _, _, has, _ in rs.walks(site) if has and f == fp
                for rs_dir in [sc.site_dirs(site)["walks"] / name])
    reg = json.loads((walk / "registration.json").read_text())
    P = dict(np.load(walk / "ouster_normalized.npz"))
    s = np.abs(P["H"] - sc.site_value(site, "dbh_height_m")) <= dbh.SLICE_HALF_M
    X = P["X"][s] + reg.get("correction_east_m", 0.0); Y = P["Y"][s] + reg.get("correction_north_m", 0.0)
    Xa, Ya = P["X"] + reg.get("correction_east_m", 0.0), P["Y"] + reg.get("correction_north_m", 0.0)
    xmin, xmax, ymin, ymax = Xa.min(), Xa.max(), Ya.min(), Ya.max()
    rng = np.random.default_rng(dbh.SEED); out = {}
    for t in [t for t in sc.field_trees(site, field_frame) if t["footprint"] == fp
              and np.isfinite(t["x"]) and np.isfinite(t["dbh_cm"]) and t["dbh_cm"] > 0]:
        if not (xmin + dbh.SEARCH_M <= t["x"] <= xmax - dbh.SEARCH_M and ymin + dbh.SEARCH_M <= t["y"] <= ymax - dbh.SEARCH_M):
            continue
        m = np.hypot(X - t["x"], Y - t["y"]) <= dbh.SEARCH_M
        if m.sum() < dbh.MIN_INLIERS:
            continue
        xy = np.c_[X[m], Y[m]]
        cell = np.floor(xy / dbh.DENSE_CELL_M).astype(np.int64)
        u, cnt = np.unique(cell, axis=0, return_counts=True)
        dense = (u[cnt.argmax()] + 0.5) * dbh.DENSE_CELL_M
        near = np.hypot(xy[:, 0] - dense[0], xy[:, 1] - dense[1]) <= dbh.DIAM_RANGE_CM[1] / 200 + dbh.RANSAC_TOL_M
        f = dbh.fit_stem(xy[near], rng) if near.sum() >= 3 else None
        out[t["label"]] = dict(xy=xy, fit=f, tape_cm=t["dbh_cm"], seed=dense, n_stems=t.get("n_stems", 1),
                               species=t.get("species", ""))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trees", nargs="+", required=True, help="footprint:label pairs")
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); a = ap.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    want = [tuple(x.split(":")) for x in a.trees]; cache = {}
    fig, axs = plt.subplots(1, len(want), figsize=(3.1 * len(want), 3.9), facecolor=SURFACE, squeeze=False)
    for ax, (fp, label) in zip(axs[0], want):
        if fp not in cache:
            cache[fp] = slices(a.site, fp, a.field_frame)
        st = cache[fp][label]; f = st["fit"]
        c = np.array([f["cx"], f["cy"]]) if f else st["seed"]
        k = np.hypot(st["xy"][:, 0] - c[0], st["xy"][:, 1] - c[1]) <= VIEW_M * 1.5
        ax.set_facecolor(SURFACE)
        ax.scatter(st["xy"][k, 0] - c[0], st["xy"][k, 1] - c[1], s=1.2, c=INK2, alpha=0.5, lw=0, rasterized=True)
        th = np.linspace(0, 2 * np.pi, 200)
        if f:
            r = f["d_cm"] / 200; ax.plot(r * np.cos(th), r * np.sin(th), color=OUSTER_C, lw=2)
        rt = st["tape_cm"] / 200; ax.plot(rt * np.cos(th), rt * np.sin(th), color=TAPE_C, lw=2, ls=(0, (4, 2.5)))
        ax.set_xlim(-VIEW_M, VIEW_M); ax.set_ylim(-VIEW_M, VIEW_M); ax.set_aspect("equal")
        ax.set_xticks([-0.5, 0, 0.5]); ax.set_yticks([-0.5, 0, 0.5]); ax.tick_params(labelsize=7, colors=INK2, length=0)
        for sp in ax.spines.values():
            sp.set_color(GRID)
        ax.grid(color=GRID, lw=0.6)
        ok = f and f["n_inliers"] >= dbh.MIN_INLIERS and f["arc_deg"] >= dbh.MIN_ARC_DEG and \
            dbh.DIAM_RANGE_CM[0] <= f["d_cm"] <= dbh.DIAM_RANGE_CM[1]
        est = f"{f['d_cm']:.0f} cm" if ok else "not detected"
        kind = "single stem" if st["n_stems"] == 1 else f"{st['n_stems']} stems (tape = combined DBH)"
        sp = " ".join(st["species"].split()[:2]).capitalize()
        ax.set_title(f"{sp}\n{kind}\ntape {st['tape_cm']:.0f} cm · Ouster {est}", fontsize=8.2, color=INK, loc="left")
    axs[0][0].set_ylabel("metres from fitted centre", fontsize=7.5, color=INK2)
    fig.legend(handles=[Line2D([], [], color=OUSTER_C, lw=2, label="Ouster circle fit"),
                        Line2D([], [], color=TAPE_C, lw=2, ls=(0, (4, 2.5)), label="tape diameter (same centre)"),
                        Line2D([], [], marker="o", ls="", color=INK2, ms=3, label="Ouster points at 1.25-1.35 m")],
               loc="lower center", ncol=3, frameon=False, fontsize=7.5, labelcolor=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    dst = sc.site_dirs(a.site)["pooled"] / "dbh_slices.png"; fig.savefig(dst, dpi=220, facecolor=SURFACE); plt.close(fig)
    print("->", dst)


if __name__ == "__main__":
    main()
