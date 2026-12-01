"""A4 - Poster pictures from the point clouds (GSL machine: needs the walk .npz files and the E: drone clips).

WHY: the 10/28 feedback asked for more pictures and fewer metrics. These show what each sensor actually sees.
  1. side_views.png      orchard vs tall canopy: a 2 m-thick transect through one plot, drone (above) vs walked
                         Ouster (below), same axes per site
  2. arboretum_topview.png  one Arboretum plot from above: drone canopy height vs Ouster canopy height (max height
                         per 0.25 m cell, same colour scale), plot circle and field trees
  3. stray_returns.png + stray_returns.json  the step 13 low-canopy bias: cells where the Ouster top is set by a few
                         returns (highest - drone > 3 m but 5th-highest - drone < 1 m). Side view of example cells,
                         and how isolated those top returns are (Ouster neighbours within 0.3 m) vs ordinary canopy.
No numbers here feed any result; the step 13 / 13b tables stay the source.

USAGE: py poster_pointcloud_figures.py   -> 00_cross_site/results/cross_site/poster_figures/
"""
import json
import os  # noqa: E402
import sys  # noqa: E402

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site as rs  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
OUSTER_C, DRONE_C = "#2a78d6", "#eb6834"
SIDE = {"bartleson": "10", "arboretum": "2"}          # plots used for the pictures
TOP_FP = "2"
FOOT_R, HALF_THICK = 12.5, 1.0
RNG = np.random.default_rng(20261019)


def walk_dir(site, fp):
    return next(sc.site_dirs(site)["walks"] / n for n, f, _, _, has, _ in rs.walks(site) if has and f == fp)


def ouster(site, fp):
    P = np.load(walk_dir(site, fp) / "ouster_normalized.npz"); return P["X"], P["Y"], P["H"]


def drone(site, fp):
    xyz = sc.read_las_xyz(sc.drone_clip(site, fp)); dtm = sc.Raster(sc.site_value(site, "dtm"))
    r, c = dtm.rowcol(xyz[:, 0], xyz[:, 1]); r = np.clip(r.astype(int), 0, dtm.a.shape[0] - 1)
    c = np.clip(c.astype(int), 0, dtm.a.shape[1] - 1)
    return xyz[:, 0], xyz[:, 1], xyz[:, 2] - dtm.a[r, c]


def style(ax):
    ax.set_facecolor(SURFACE); ax.grid(color=GRID, lw=0.6); ax.tick_params(labelsize=7.5, colors=INK2, length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def thin(m, n):
    i = np.flatnonzero(m)
    return i if len(i) <= n else RNG.choice(i, n, replace=False)


def side_views(out):
    fig, axs = plt.subplots(2, 2, figsize=(11, 5.6), facecolor=SURFACE, sharex="col",
                            gridspec_kw=dict(height_ratios=[1, 1], width_ratios=[1, 1]))
    titles = {"bartleson": "Lemon orchard (Bartleson): trees about 4 m tall",
              "arboretum": "Arboretum: mixed canopy up to about 24 m"}
    for j, site in enumerate(("bartleson", "arboretum")):
        fp = SIDE[site]; cx, cy = sc.gedi_centre(site, fp)
        for i, (name, (X, Y, H), col) in enumerate((("Drone lidar, from above", drone(site, fp), DRONE_C),
                                                  ("Walked lidar, from below", ouster(site, fp), OUSTER_C))):
            m = (np.abs(Y - cy) <= HALF_THICK) & (np.abs(X - cx) <= FOOT_R) & (H > -0.5) & (H < 40)
            k = thin(m, 120000); ax = axs[i, j]; style(ax)
            ax.scatter(X[k] - cx, H[k], s=0.25, c=col, lw=0, alpha=0.6, rasterized=True)
            ax.set_ylim(-0.5, 7 if site == "bartleson" else 28); ax.set_xlim(-FOOT_R, FOOT_R)
            ax.text(0.01, 0.97, name, transform=ax.transAxes, va="top", fontsize=8.5, color=INK)
            if j == 0:
                ax.set_ylabel("height above ground (m)", fontsize=7.5, color=INK2)
        axs[0, j].set_title(titles[site], fontsize=9.5, color=INK, loc="left")
        axs[1, j].set_xlabel(f"distance along a 2 m-wide strip through plot {fp} (m)", fontsize=7.5, color=INK2)
    fig.tight_layout(); fig.savefig(out / "side_views.png", dpi=220, facecolor=SURFACE); plt.close(fig)


def top_grid(X, Y, H, cx, cy, half, res=0.25):
    n = int(2 * half / res); c = ((X - (cx - half)) // res).astype(int); r = (((cy + half) - Y) // res).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < n) & (c < n) & (H > 0.3)
    g = np.full(n * n, np.nan); idx = r[ok] * n + c[ok]
    m = np.full(n * n, -np.inf); np.maximum.at(m, idx, H[ok]); g[np.isfinite(m)] = m[np.isfinite(m)]
    return g.reshape(n, n)


def arboretum_topview(out):
    site, fp = "arboretum", TOP_FP; cx, cy = sc.gedi_centre(site, fp); half = 16.0
    chm = sc.Raster(str(sc.site_value(site, "chm_025")))
    r0, c0 = chm.rowcol(cx - half, cy + half); r0, c0 = int(round(r0)), int(round(c0)); n = int(2 * half / chm.dx)
    D = chm.a[r0:r0 + n, c0:c0 + n].copy(); D[D < 0.3] = np.nan
    O = top_grid(*ouster(site, fp), cx, cy, half)
    vmax = float(np.nanpercentile(np.r_[D[np.isfinite(D)], O[np.isfinite(O)]], 99.5))
    trees = [t for t in sc.field_trees(site) if t["footprint"] == fp and np.isfinite(t["x"])]
    fig = plt.figure(figsize=(10.4, 5.2), facecolor=SURFACE)
    axs = [fig.add_axes((0.06, 0.17, 0.39, 0.74)), fig.add_axes((0.49, 0.17, 0.39, 0.74))]
    cax = fig.add_axes((0.905, 0.27, 0.014, 0.54))
    for ax, (name, G) in zip(axs, (("Drone lidar (from above)", D), ("Walked lidar (from below)", O))):
        style(ax); ax.grid(False)
        im = ax.imshow(G, extent=(-half, half, -half, half), cmap="Greens", vmin=0, vmax=vmax, interpolation="nearest")
        th = np.linspace(0, 2 * np.pi, 300)
        ax.plot(FOOT_R * np.cos(th), FOOT_R * np.sin(th), color=INK, lw=1.2, ls=(0, (4, 3)))
        ax.scatter([t["x"] - cx for t in trees], [t["y"] - cy for t in trees], s=9, facecolor="none",
                   edgecolor=INK, lw=0.8)
        ax.set_title(name, fontsize=9.5, color=INK, loc="left"); ax.set_xlim(-half, half); ax.set_ylim(-half, half)
        ax.set_xlabel("m east of plot centre", fontsize=7.5, color=INK2)
    axs[0].set_ylabel("m north of plot centre", fontsize=7.5, color=INK2)
    axs[1].set_yticklabels([])
    cb = fig.colorbar(im, cax=cax); cb.set_label("canopy height (m)", fontsize=7.5, color=INK2)
    cb.ax.tick_params(labelsize=7, colors=INK2, length=0); cb.outline.set_visible(False)
    fig.legend(handles=[Line2D([], [], color=INK, lw=1.2, ls=(0, (4, 3)), label=f"plot {fp} (GEDI footprint, 25 m)"),
                        Line2D([], [], marker="o", ls="", mfc="none", mec=INK, ms=4, label="field-measured trees")],
               loc="lower center", ncol=2, frameon=False, fontsize=7.5, labelcolor=INK)
    fig.savefig(out / "arboretum_topview.png", dpi=220, facecolor=SURFACE); plt.close(fig)


def neighbour_counts(X, Y, H, sel, vox=0.3):
    """Ouster points within the 3 x 3 x 3 block of 0.3 m voxels around each selected point (itself included)."""
    key = lambda x, y, h: (np.floor(x / vox).astype(np.int64) * 73856093) ^ (np.floor(y / vox).astype(np.int64) * 19349663) \
        ^ (np.floor(h / vox).astype(np.int64) * 83492791)
    u, cnt = np.unique(key(X, Y, H), return_counts=True); out = np.zeros(sel.sum(), int)
    xs, ys, hs = X[sel], Y[sel], H[sel]
    for dx in (-vox, 0, vox):
        for dy in (-vox, 0, vox):
            for dh in (-vox, 0, vox):
                k = key(xs + dx, ys + dy, hs + dh); i = np.searchsorted(u, k); i[i >= len(u)] = 0
                out += np.where(u[i] == k, cnt[i], 0)
    return out


def stray_returns(out):
    site = "arboretum"; chm = sc.Raster(str(sc.site_value(site, "chm_025"))); pilot = set(sc.site_value(site, "pilot_footprints"))
    stats = dict(cells=0, stray_points=0, stray_neighbours=[], canopy_neighbours=[]); examples = []
    for name, fp, _, _, has, _ in rs.walks(site):
        if not has or fp in pilot:
            continue
        X, Y, H = ouster(site, fp); cx, cy = sc.gedi_centre(site, fp); n = int(2 * FOOT_R)
        c = ((X - (cx - FOOT_R)) // 1.0).astype(int); r = (((cy + FOOT_R) - Y) // 1.0).astype(int)
        ok = (r >= 0) & (c >= 0) & (r < n) & (c < n); idx = np.full(len(X), -1); idx[ok] = r[ok] * n + c[ok]
        k = int(round(1.0 / chm.dx)); r0, c0 = chm.rowcol(cx - FOOT_R, cy + FOOT_R); r0, c0 = int(round(r0)), int(round(c0))
        dmax = np.nanmax(chm.a[r0:r0 + n * k, c0:c0 + n * k].reshape(n, k, n, k), axis=(1, 3)).ravel()
        cnt = np.bincount(idx[ok], minlength=n * n)
        hs, cs = H[ok], idx[ok]; order = np.lexsort((-hs, cs)); cs2, hs2 = cs[order], hs[order]
        rank = np.arange(cs2.size) - np.searchsorted(cs2, np.arange(n * n))[cs2]
        top1 = np.full(n * n, -np.inf); top1[cs2[rank == 0]] = hs2[rank == 0]
        top5 = np.full(n * n, -np.inf); top5[cs2[rank == 4]] = hs2[rank == 4]
        yc = cy + FOOT_R - (np.arange(n) + .5); xc = cx - FOOT_R + (np.arange(n) + .5); XX, YY = (a.ravel() for a in np.meshgrid(xc, yc))
        keep = (np.hypot(XX - cx, YY - cy) <= FOOT_R) & np.isfinite(dmax) & (dmax >= 2) & (dmax < 5) & (cnt >= 10)
        stray = keep & (top1 - dmax > 3) & (top5 - dmax < 1)
        stats["cells"] += int(stray.sum())
        sel = np.zeros(len(X), bool); sel[np.flatnonzero(ok)] = stray[idx[ok]] & (H[ok] > dmax[idx[ok]] + 1.0)
        stats["stray_points"] += int(sel.sum())
        if sel.any():
            stats["stray_neighbours"] += neighbour_counts(X, Y, H, sel).tolist()
        canopy = np.zeros(len(X), bool); ci = thin((H > 5) & (H < 20) & ok, 3000); canopy[ci] = True
        stats["canopy_neighbours"] += neighbour_counts(X, Y, H, canopy).tolist()
        for i in np.flatnonzero(stray)[np.argsort(-(top1 - dmax)[stray])][:2]:
            examples.append(dict(fp=fp, x=XX[i], y=YY[i], d=dmax[i], t1=top1[i], t5=top5[i], walk=name))
    sn, cn = np.array(stats["stray_neighbours"]), np.array(stats["canopy_neighbours"])
    summary = dict(cells=stats["cells"], stray_points=stats["stray_points"],
                   stray_neighbours_median=float(np.median(sn)) if sn.size else None,
                   stray_share_isolated_le3=float((sn <= 3).mean()) if sn.size else None,
                   canopy_neighbours_median=float(np.median(cn)), canopy_share_isolated_le3=float((cn <= 3).mean()),
                   rule="stray cell: < 5 m drone cell, highest Ouster return > drone + 3 m, 5th-highest < drone + 1 m; "
                        "stray point: Ouster return in such a cell > drone + 1 m; neighbours = Ouster points in the 3x3x3 "
                        "block of 0.3 m voxels around it (itself included); canopy reference = 3000 random Ouster points "
                        "at 5-20 m per plot")
    (out / "stray_returns.json").write_text(json.dumps(summary, indent=2))
    ex = sorted(examples, key=lambda e: -(e["t1"] - e["d"]))[:3]
    fig, axs = plt.subplots(1, len(ex), figsize=(3.3 * len(ex), 4.2), facecolor=SURFACE, squeeze=False)
    cache = {}
    for ax, e in zip(axs[0], ex):
        if e["fp"] not in cache:
            cache[e["fp"]] = (ouster(site, e["fp"]), drone(site, e["fp"]))
        (X, Y, H), (DX, DY, DH) = cache[e["fp"]]; style(ax)
        mo = (np.abs(X - e["x"]) <= 2.5) & (np.abs(Y - e["y"]) <= 0.5); md = (np.abs(DX - e["x"]) <= 2.5) & (np.abs(DY - e["y"]) <= 0.5)
        ax.axvspan(-0.5, 0.5, color=GRID, alpha=0.6, lw=0)
        ax.scatter(DX[md] - e["x"], DH[md], s=2, c=DRONE_C, lw=0, alpha=0.7, rasterized=True)
        ax.scatter(X[mo] - e["x"], H[mo], s=1.2, c=OUSTER_C, lw=0, alpha=0.5, rasterized=True)
        st = mo & (np.abs(X - e["x"]) <= 0.5) & (H > e["d"] + 1.0)              # the stray returns in the cell
        ax.scatter(X[st] - e["x"], H[st], s=38, facecolor="none", edgecolor=INK, lw=0.9)
        ax.set_xlim(-2.5, 2.5); ax.set_ylim(-0.3, max(8, e["t1"] + 1))
        ax.set_title(f"Plot {e['fp']}: drone top {e['d']:.1f} m\nwalked lidar: highest {e['t1']:.1f} m, 5th-highest {e['t5']:.1f} m",
                     fontsize=8.2, color=INK, loc="left")
        ax.set_xlabel("m along a 1 m-wide strip (grey = the 1 m cell)", fontsize=7.2, color=INK2)
    axs[0][0].set_ylabel("height above ground (m)", fontsize=7.5, color=INK2)
    fig.legend(handles=[Line2D([], [], marker="o", ls="", color=DRONE_C, ms=4, label="drone lidar"),
                        Line2D([], [], marker="o", ls="", color=OUSTER_C, ms=4, label="walked lidar"),
                        Line2D([], [], marker="o", ls="", mfc="none", mec=INK, ms=7,
                               label="stray walked-lidar points in the cell (no neighbours)")],
               loc="lower center", ncol=3, frameon=False, fontsize=7.5, labelcolor=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(out / "stray_returns.png", dpi=220, facecolor=SURFACE); plt.close(fig)
    print("stray returns:", json.dumps(summary)[:400])


def main():
    out = sc.site_dirs("bartleson")["analysis"].parents[2] / "00_cross_site" / "results" / "cross_site" / "poster_figures"
    out.mkdir(parents=True, exist_ok=True)
    side_views(out); print("side views done")
    arboretum_topview(out); print("top view done")
    stray_returns(out)
    print("->", out)


if __name__ == "__main__":
    main()
