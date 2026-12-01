"""Step 13 - Canopy-surface height agreement by height bin, drone vs Ouster (descriptive; s13 2026-11-09).

WHY: the height question for the poster ("does height error grow with tree height?") cannot be answered per tree at the
Arboretum: only 7 field trees exceed 15 m (s11 needs >= 10 per bin). Canopy-top height per 1 m cell is what GEDI
measures and gives hundreds of cells per plot, so the two lidars are compared cell by cell instead.

RULES (fixed before running, PREREGISTRATION s13 2026-11-09)
  cells    1 m, inside the 12.5 m footprint circle around the GEDI shot
  drone    max of the 0.25 m drone CHM in the cell        Ouster  max normalised return in the cell
  keep     drone >= 2 m (segmentation tree threshold) and >= 10 Ouster returns in the cell (08 coverage rule)
  bins     s11 height bins on the drone height: < 5 / 5-15 / >= 15 m
  stats    n, bias (Ouster - drone), RMSE, relative RMSE (RMSE / mean drone); pooled over non-pilot plots,
           95% CI by plot-cluster bootstrap (2000, seed 20261019); a plot with < 10 cells in a bin is left out of it
  no PASS/FAIL: neither sensor is truth, and cells are spatially correlated
  sensitivity (s13 2026-11-10, post hoc): Ouster top = 5th-highest return in the cell (k = 5, the 04b rule), same
           cells, bins and bootstrap; reported beside the primary as "sensitivity_k5"

USAGE
  py 13_canopy_height_agreement.py --site arboretum      -> results/<site>/2_analysis/pooled/canopy_height_agreement.json
"""
import argparse
import json
import math
import os  # noqa: E402
import sys  # noqa: E402

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

CELL_M, FOOTPRINT_R, MIN_DRONE_M, MIN_RETURNS = 1.0, 12.5, 2.0, 10
BINS = [(0.0, 5.0, "< 5 m"), (5.0, 15.0, "5-15 m"), (15.0, math.inf, ">= 15 m")]
MIN_CELLS, N_BOOT, SEED = 10, 2000, 20261019
K_TOP = 5                                                  # sensitivity: top reached by >= 5 returns


def plot_cells(chm, walk, cx, cy):
    """(drone, ouster) max height per kept 1 m cell inside the circle."""
    n = int(2 * FOOTPRINT_R / CELL_M)
    P = np.load(walk / "ouster_normalized.npz"); X, Y, H = P["X"], P["Y"], P["H"]
    c = ((X - (cx - FOOTPRINT_R)) // CELL_M).astype(int); r = (((cy + FOOTPRINT_R) - Y) // CELL_M).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < n) & (c < n)
    idx = r[ok] * n + c[ok]
    cnt = np.bincount(idx, minlength=n * n)
    omax = np.full(n * n, -np.inf); np.maximum.at(omax, idx, H[ok])
    hs_ = H[ok]; order = np.lexsort((-hs_, idx)); cs, hs = idx[order], hs_[order]
    rank = np.arange(cs.size) - np.searchsorted(cs, np.arange(n * n))[cs]
    okth = np.full(n * n, -np.inf); sel = rank == K_TOP - 1; okth[cs[sel]] = hs[sel]
    k = int(round(CELL_M / chm.dx))                       # 0.25 m CHM cells per 1 m cell side
    r0, c0 = chm.rowcol(cx - FOOTPRINT_R, cy + FOOTPRINT_R); r0, c0 = int(round(r0)), int(round(c0))
    D = chm.a[r0:r0 + n * k, c0:c0 + n * k].astype(float)
    dmax = np.nanmax(D.reshape(n, k, n, k), axis=(1, 3)).ravel()
    yc = cy + FOOTPRINT_R - (np.arange(n) + .5) * CELL_M; xc = cx - FOOTPRINT_R + (np.arange(n) + .5) * CELL_M
    XX, YY = np.meshgrid(xc, yc); inside = (np.hypot(XX - cx, YY - cy) <= FOOTPRINT_R).ravel()
    keep = inside & np.isfinite(dmax) & (dmax >= MIN_DRONE_M) & (cnt >= MIN_RETURNS)
    return dmax[keep], omax[keep], okth[keep]


def stats(d, o):
    e = o - d; rmse = float(np.sqrt(np.mean(e ** 2)))
    return dict(n=int(len(d)), mean_drone_m=float(d.mean()), bias_m=float(e.mean()), rmse_m=rmse,
                rel_rmse_pct=100 * rmse / float(d.mean()))


def summarise(per_plot, key):
    """Per-plot and pooled stats by bin; pooled CI by plot-cluster bootstrap (fresh RNG per call)."""
    rng = np.random.default_rng(SEED); per, pooled = {}, {}
    for fp, p in per_plot.items():
        per[fp] = dict(walk=p["walk"], pilot=p["pilot"],
                       bins={k: (stats(*v) if len(v[0]) >= MIN_CELLS else dict(n=int(len(v[0])), note="< 10 cells"))
                             for k, v in p[key].items()})
    for _, _, name in BINS:
        pl = [p[key][name] for p in per_plot.values() if not p["pilot"] and len(p[key][name][0]) >= MIN_CELLS]
        if not pl:
            pooled[name] = dict(n_plots=0, note="insufficient data"); continue
        s = stats(np.concatenate([x[0] for x in pl]), np.concatenate([x[1] for x in pl]))
        boot = []
        for _ in range(N_BOOT):
            pick = [pl[i] for i in rng.integers(0, len(pl), len(pl))]
            boot.append(stats(np.concatenate([x[0] for x in pick]), np.concatenate([x[1] for x in pick])))
        for k in ("bias_m", "rmse_m", "rel_rmse_pct"):
            s[k + "_ci95"] = [float(np.percentile([b[k] for b in boot], q)) for q in (2.5, 97.5)]
        s["n_plots"] = len(pl); pooled[name] = s
    return per, pooled


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); pilot = set(sc.site_value(a.site, "pilot_footprints"))
    chm = sc.Raster(str(sc.site_value(a.site, "chm_025")))
    per_plot = {}
    for w in sorted(D["walks"].glob("O*_fp*")):
        if not (w / "ouster_normalized.npz").exists():
            continue
        fp = sc.fp_of_dir(w.name.split("_", 1)[1]); cx, cy = sc.gedi_centre(a.site, fp)
        d, o, ok5 = plot_cells(chm, w, cx, cy)
        per_plot[fp] = dict(walk=w.name, pilot=fp in pilot, cells={}, cells_k5={})
        for lo, hi, name in BINS:
            m = (d >= lo) & (d < hi)
            per_plot[fp]["cells"][name] = (d[m], o[m])
            m5 = m & np.isfinite(ok5)
            per_plot[fp]["cells_k5"][name] = (d[m5], ok5[m5])
    out = dict(site=a.site, rules=__doc__.split("RULES")[1].split("USAGE")[0].strip(), per_plot={}, pooled={})
    out["per_plot"], out["pooled"] = summarise(per_plot, "cells")
    _, out["sensitivity_k5"] = summarise(per_plot, "cells_k5")      # own RNG, so the primary is unchanged
    dst = D["pooled"] / "canopy_height_agreement.json"; dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2))
    print(f"{a.site}: pooled over non-pilot plots (Ouster - drone, 1 m cells)")
    for label, block in (("primary: highest return", out["pooled"]), ("sensitivity: 5th-highest return", out["sensitivity_k5"])):
        print(f" {label}")
        for name, s in block.items():
            if s.get("n_plots"):
                print(f"  {name:8s} plots {s['n_plots']}  cells {s['n']:5d}  bias {s['bias_m']:+.2f} m "
                      f"[{s['bias_m_ci95'][0]:+.2f}, {s['bias_m_ci95'][1]:+.2f}]  RMSE {s['rmse_m']:.2f} m  "
                      f"rel {s['rel_rmse_pct']:.1f}% [{s['rel_rmse_pct_ci95'][0]:.1f}, {s['rel_rmse_pct_ci95'][1]:.1f}]")
            else:
                print(f"  {name:8s} insufficient data")
    print(f"-> {dst}")


if __name__ == "__main__":
    main()
