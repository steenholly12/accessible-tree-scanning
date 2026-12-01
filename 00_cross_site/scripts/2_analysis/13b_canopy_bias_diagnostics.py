"""Step 13b - Where does the low-canopy bias of step 13 come from? (descriptive diagnostics; s13 2026-11-10)

WHY: the first step 13 look put the Arboretum Ouster +2.45 m above the drone in cells the drone calls < 5 m. Before
that goes on the poster as "the sensors disagree on low vegetation", test the explanations that are NOT sensor error.
Every test uses exactly the step 13 cells (same grid, circle, keep rules, bins); nothing here changes a step 13 rule.

TESTS (NEXT_STEPS A2, fixed before running)
  T1 Ouster edge halo   Ouster cell height recomputed from 0.25 m sub-cells with >= k returns only (k = 2, 5, 10,
                        the 04b crown rule). If the bias falls with k, it is sparse single-return points.
  T1b Supported top    Ouster cell height = the k-th highest return in the 1 m cell (k = 2, 5, 10, 20): a top
                        must be reached by at least k returns. Stricter than T1, where one stray point can still
                        set the top of a dense sub-cell.
  T2 Crown edges / pits distance from each cell to the nearest drone cell >= 15 m (searched to 10 m outside the
                        circle). If the bias sits within ~1-2 m of tall crowns, it is edges or drone CHM pits.
  T2b Neighbour crown  distance from each cell to the nearest drone cell at least as tall as the Ouster saw here
                        (drone >= Ouster - 0.5 m), same window. Within 1-2 m = the Ouster sees a neighbouring crown
                        (edge or offset), at any tree height, not only >= 15 m.
  T3 Registration       drone max over the 3 x 3 neighbourhood (+-1 m). Share of cells where the Ouster is within
                        0.5 m of that: a <= 1 m horizontal offset explains those cells (placement uncertainty is
                        0.48-0.72 m, 01c).
  T4 Date gap           drone 2025-04-23, Ouster 2026-10-27. What is left after T1-T3, >= 2 m from any drone crown that tall, with
                        many Ouster returns above the drone surface (real vegetation, not halo), is consistent with
                        18 months of change. Reported as cells and plots, not as a growth rate (no field evidence).
  Reported per plot and pooled over non-pilot plots, for the < 5 m bin (main question) and all bins.

USAGE
  py 13b_canopy_bias_diagnostics.py --site arboretum  -> results/<site>/2_analysis/pooled/canopy_bias_diagnostics.json
"""
import argparse
import json
import math
import os  # noqa: E402
import sys  # noqa: E402

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

CELL_M, FOOTPRINT_R, MIN_DRONE_M, MIN_RETURNS = 1.0, 12.5, 2.0, 10        # = step 13
BINS = [(0.0, 5.0, "< 5 m"), (5.0, 15.0, "5-15 m"), (15.0, math.inf, ">= 15 m")]
KS = (2, 5, 10)                    # T1, the 04b sub-cell minimum-return rule
KS_TOP = (2, 5, 10, 20)            # T1b
TALL_M, EDGE_SEARCH_M = 15.0, 10.0  # T2
EDGE_CLASSES = [(0.0, 0.5, "same cell"), (0.5, 1.5, "<= 1 m"), (1.5, 3.5, "2-3 m"), (3.5, math.inf, ">= 4 m"),
                (math.inf, math.inf, "none in window")]
REG_TOL_M = 0.5                    # T3
ABOVE_M, DENSE_N = 1.0, 20         # T4: returns > 1 m above the drone surface; >= 20 = real vegetation


def grids(chm, walk, cx, cy):
    """Step 13 cells on an extended window (circle + EDGE_SEARCH_M), plus the T1-T4 per-cell quantities."""
    R = FOOTPRINT_R + EDGE_SEARCH_M; n = int(round(2 * R / CELL_M)); k = int(round(CELL_M / chm.dx))
    P = np.load(walk / "ouster_normalized.npz"); X, Y, H = P["X"], P["Y"], P["H"]
    fc = (X - (cx - R)) / chm.dx; fr = ((cy + R) - Y) / chm.dx
    ok = (fc >= 0) & (fr >= 0) & (fc < n * k) & (fr < n * k)
    sc_, sr = fc[ok].astype(int), fr[ok].astype(int); h = H[ok]
    sub = sr * (n * k) + sc_                                  # 0.25 m sub-cell index
    cell = (sr // k) * n + (sc_ // k)                         # 1 m cell index
    cnt = np.bincount(cell, minlength=n * n)
    omax = np.full(n * n, -np.inf); np.maximum.at(omax, cell, h)
    sub_cnt = np.bincount(sub, minlength=(n * k) ** 2)
    sub_max = np.full((n * k) ** 2, -np.inf); np.maximum.at(sub_max, sub, h)
    sub_cell = ((np.arange((n * k) ** 2) // (n * k)) // k) * n + ((np.arange((n * k) ** 2) % (n * k)) // k)
    omax_k = {}
    for kk in KS:
        v = np.where(sub_cnt >= kk, sub_max, -np.inf); m = np.full(n * n, -np.inf); np.maximum.at(m, sub_cell, v)
        omax_k[kk] = m
    order = np.lexsort((-h, cell)); cs, hs = cell[order], h[order]           # per cell, heights high -> low
    start = np.searchsorted(cs, np.arange(n * n)); rank = np.arange(cs.size) - start[cs]
    okth = {}
    for kk in KS_TOP:
        v = np.full(n * n, -np.inf); sel = rank == kk - 1; v[cs[sel]] = hs[sel]; okth[kk] = v
    r0, c0 = chm.rowcol(cx - R, cy + R); r0, c0 = int(round(r0)), int(round(c0))
    D = chm.a[r0:r0 + n * k, c0:c0 + n * k].astype(float)
    dmax = np.nanmax(D.reshape(n, k, n, k), axis=(1, 3))
    pad = np.pad(dmax, 1, constant_values=np.nan)
    d3 = np.nanmax(np.stack([pad[i:i + n, j:j + n] for i in range(3) for j in range(3)]), axis=0).ravel()
    dmax = dmax.ravel()
    above = np.bincount(cell, weights=(h > dmax[cell] + ABOVE_M).astype(float), minlength=n * n)
    yc = cy + R - (np.arange(n) + .5) * CELL_M; xc = cx - R + (np.arange(n) + .5) * CELL_M
    XX, YY = (a.ravel() for a in np.meshgrid(xc, yc))
    tall = np.isfinite(dmax) & (dmax >= TALL_M)
    inside = np.hypot(XX - cx, YY - cy) <= FOOTPRINT_R
    keep = inside & np.isfinite(dmax) & (dmax >= MIN_DRONE_M) & (cnt >= MIN_RETURNS)
    edge = np.full(n * n, np.inf); neigh = np.full(n * n, np.inf); fin = np.isfinite(dmax)
    for i in np.flatnonzero(keep):
        dist = np.hypot(XX - XX[i], YY - YY[i])
        t = tall & (dist > 0)
        if t.any():
            edge[i] = dist[t].min()
        q = fin & (dmax >= omax[i] - 0.5)
        if q.any():
            neigh[i] = dist[q].min()
    return dict(d=dmax[keep], o=omax[keep], ok={kk: v[keep] for kk, v in omax_k.items()}, okth={kk: v[keep] for kk, v in okth.items()}, d3=d3[keep],
                edge=edge[keep], neigh=neigh[keep], above=above[keep])


def summ(e):
    e = e[np.isfinite(e)]
    return dict(n=int(e.size), bias_m=round(float(e.mean()), 2) if e.size else None,
                median_m=round(float(np.median(e)), 2) if e.size else None,
                rmse_m=round(float(np.sqrt(np.mean(e ** 2))), 2) if e.size else None)


def diagnose(g):
    d, o = g["d"], g["o"]; out = dict(baseline=summ(o - d))
    out["T1_halo"] = {f"k{kk}": summ(np.where(np.isfinite(g["ok"][kk]), g["ok"][kk], np.nan) - d) for kk in KS}
    out["T1b_supported_top"] = {f"k{kk}": summ(np.where(np.isfinite(g["okth"][kk]), g["okth"][kk], np.nan) - d) for kk in KS_TOP}
    def classes(v):
        res = {}
        for lo, hi, name in EDGE_CLASSES:
            m = (v == np.inf) if lo == np.inf else ((v >= lo) & (v < hi))
            res[name] = dict(summ((o - d)[m]), share_cells=round(float(m.mean()), 3) if d.size else None)
        return res
    out["T2_edge"] = classes(g["edge"]); out["T2b_neighbour_crown"] = classes(g["neigh"])
    within = o <= g["d3"] + REG_TOL_M
    out["T3_registration"] = dict(bias_vs_3x3_max_m=summ(o - g["d3"])["bias_m"],
                                  share_explained_by_1m_shift=round(float(within.mean()), 3) if d.size else None)
    pos = (o - d) > 1.0
    left = pos & ~within & (g["neigh"] >= 1.5) & (g["above"] >= DENSE_N)
    out["T4_residual"] = dict(cells_ouster_gt_drone_by_1m=int(pos.sum()),
                              of_which_far_dense_unexplained=int(left.sum()),
                              share_of_positive=round(float(left.sum() / pos.sum()), 3) if pos.any() else None,
                              their_bias_m=summ((o - d)[left])["bias_m"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); pilot = set(sc.site_value(a.site, "pilot_footprints"))
    chm = sc.Raster(str(sc.site_value(a.site, "chm_025")))
    per = {}
    for w in sorted(D["walks"].glob("O*_fp*")):
        if not (w / "ouster_normalized.npz").exists():
            continue
        fp = sc.fp_of_dir(w.name.split("_", 1)[1]); cx, cy = sc.gedi_centre(a.site, fp)
        per[fp] = dict(walk=w.name, pilot=fp in pilot, g=grids(chm, w, cx, cy))
    res = dict(site=a.site, rules=__doc__.split("TESTS")[1].split("USAGE")[0].strip(), per_plot={}, pooled={})
    for lo, hi, name in BINS:
        sel = lambda g: {k: (v[(g["d"] >= lo) & (g["d"] < hi)] if not isinstance(v, dict)
                             else {kk: vv[(g["d"] >= lo) & (g["d"] < hi)] for kk, vv in v.items()}) for k, v in g.items()}
        for fp, p in per.items():
            res["per_plot"].setdefault(fp, dict(walk=p["walk"], pilot=p["pilot"], bins={}))["bins"][name] = diagnose(sel(p["g"]))
        parts = [sel(p["g"]) for p in per.values() if not p["pilot"]]
        pooled = {k: (np.concatenate([q[k] for q in parts]) if not isinstance(parts[0][k], dict)
                      else {kk: np.concatenate([q[k][kk] for q in parts]) for kk in parts[0][k]}) for k in parts[0]}
        res["pooled"][name] = diagnose(pooled)
    dst = D["pooled"] / "canopy_bias_diagnostics.json"; dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(res, indent=2))
    print(f"{a.site}: pooled over non-pilot plots (Ouster - drone, 1 m cells)")
    for name, r in res["pooled"].items():
        b = r["baseline"]
        print(f"  {name:7s} n {b['n']:5d}  bias {b['bias_m']}  | halo k2/k5/k10 "
              + " / ".join(str(r['T1_halo'][f'k{k}']['bias_m']) for k in KS)
              + "  | k-th highest return k2/5/10/20 " + " / ".join(str(r['T1b_supported_top'][f'k{k}']['bias_m']) for k in KS_TOP)
              + "\n          edge>=15m " + ", ".join(f"{k}: {v['bias_m']} ({v['share_cells']})" for k, v in r["T2_edge"].items())
              + "\n          neighbour " + ", ".join(f"{k}: {v['bias_m']} ({v['share_cells']})" for k, v in r["T2b_neighbour_crown"].items())
              + "\n         "
              + f"  | 1 m shift explains {r['T3_registration']['share_explained_by_1m_shift']}"
              + f"  | far+dense left {r['T4_residual']['of_which_far_dense_unexplained']}/{r['T4_residual']['cells_ouster_gt_drone_by_1m']}")
    print("  < 5 m per plot (bias | k5 | share within 1 m of tall | shift explains):")
    for fp, p in res["per_plot"].items():
        r = p["bins"]["< 5 m"]
        print(f"    fp{fp} {'(pilot)' if p['pilot'] else '       '} n {r['baseline']['n']:4d}  {r['baseline']['bias_m']}  | "
              f"{r['T1_halo']['k5']['bias_m']} | {r['T2_edge']['<= 1 m']['share_cells']} | "
              f"{r['T3_registration']['share_explained_by_1m_shift']}")
    print(f"-> {dst}")


if __name__ == "__main__":
    main()
