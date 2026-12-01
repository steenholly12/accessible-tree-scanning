"""Step 5 - Near-ground vertical structure: where does combining drone + Ouster add information?

WHY (PREREGISTRATION.md section 7, ERROR_THRESHOLDS.md section 6): the drone looks down through the
canopy and the Ouster looks up from below, so each should miss what the other sees. Ladder fuels
(2-4 m cover) separate treated from untreated stands (Kramer et al. 2014) and vertical continuity
predicts California fire severity (Hakkenberg et al. 2024). This is the core test of whether
fusion is worth it.

WHAT IT DOES (per footprint)
 1. Heights above ground, each sensor with its own ground: drone = Z - Kara's 1 m DTM (the clips are
    ground-classified and the DTM sits on class 2 to within ~2 cm); Ouster = step-1 ground filter
    (already in ouster_normalized.npz from 01 or 01b).
 2. 0.25 m columns; a column is occupied in a band if it holds >= 1 return in that band. Bands:
    0-0.5, 0.5-1, 1-2, 2-4, > 4 m. Occupancy = occupied columns / all columns whose centre lies in the
    25 m-diameter GEDI footprint circle (same denominator for every sensor).
 3. Completeness = sensor occupied / union occupied. Fusion gain = union - best single sensor.
 4. Spatial bootstrap (5 x 5 m blocks, 2000 reps, seed 20261019): fusion is WORTHWHILE in a band if the
    gain exceeds the 95% CI half-width of the best single sensor's occupancy.
 5. Negative control: band occupancy within 1.5 m circles at field trees vs 30 random points in the
    footprint, each >= 2.5 m from every field tree. PASS if the 95% CIs don't overlap (tree > random).
 Sensitivity (not pre-registered, logged in s13): band 0.1-0.5 m, because 0-0.5 m is filled by ground
 returns for both sensors.

USAGE
  py 05_near_ground_structure.py --drone "<DRONE_DATA>/footprint_clips/drone_20260829_fp10_r25m.las" \
     --ouster-dir ../../results/bartleson/1_georeferencing/walks/O02_fp10 --footprint 10 \
     --out ../../results/bartleson/2_analysis/footprints/fp10
  # walk with no field footprint: --footprint gedi8 --gedi-label 8 (no negative control)
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

RES = 0.25
FOOTPRINT_R = 12.5
BANDS = [(0.0, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, math.inf)]
SENS_BAND = (0.1, 0.5)
BLOCK_M = 5.0
N_BOOT = 2000
SEED = 20261019
NC_POINTS, NC_MIN_DIST, NC_RADIUS = 30, 2.5, 1.5


def occupancy_grids(X, Y, H, cx, cy, half):
    """Boolean [band, row, col] occupancy on a (2*half/RES)^2 grid centred on (cx, cy)."""
    n = int(round(2 * half / RES))
    r = ((cy + half - Y) // RES).astype(int); c = ((X - (cx - half)) // RES).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < n) & (c < n)
    bands = BANDS + [SENS_BAND]
    G = np.zeros((len(bands), n, n), bool)
    for k, (lo, hi) in enumerate(bands):
        m = ok & (H >= lo) & (H < hi)
        G[k, r[m], c[m]] = True
    return G


def band_name(lo, hi):
    return f"{lo:g}-{hi:g} m" if math.isfinite(hi) else f"> {lo:g} m"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drone", required=True, help="drone footprint clip (.las, EPSG:6423)")
    ap.add_argument("--ouster-dir", required=True, help="01/01b folder: ouster_normalized.npz + registration.json")
    ap.add_argument("--footprint", required=True); ap.add_argument("--gedi-label", type=int)
    ap.add_argument("--out", required=True)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    structures = sc.non_tree_structures(not a.keep_structures, a.site)

    cx, cy = sc.gedi_centre(a.site, a.footprint, a.gedi_label)
    half = FOOTPRINT_R + NC_RADIUS + 1.0

    xyz = sc.read_las_xyz(a.drone); dtm = sc.Raster(sc.site_value(a.site, "dtm"))
    rr, cc = dtm.rowcol(xyz[:, 0], xyz[:, 1])
    Hd = xyz[:, 2] - dtm.a[rr.astype(int), cc.astype(int)]
    reg = json.loads((Path(a.ouster_dir) / "registration.json").read_text())
    if not reg.get("usable_for_ouster_arms", True):
        raise SystemExit("Walk excluded by the registration-quality rule: " + reg["usable_reason"])
    P = dict(np.load(Path(a.ouster_dir) / "ouster_normalized.npz"))
    Xo = P["X"] + reg.get("correction_east_m", 0.0); Yo = P["Y"] + reg.get("correction_north_m", 0.0)

    kd = ~sc.structure_points(xyz[:, 0], xyz[:, 1], Hd, structures)
    ko = ~sc.structure_points(Xo, Yo, P["H"], structures)
    Gd = occupancy_grids(xyz[kd, 0], xyz[kd, 1], Hd[kd], cx, cy, half)
    Go = occupancy_grids(Xo[ko], Yo[ko], P["H"][ko], cx, cy, half)
    Gu = Gd | Go
    n = Gd.shape[1]
    yc = cy + half - (np.arange(n) + 0.5) * RES; xc = cx - half + (np.arange(n) + 0.5) * RES
    XX, YY = np.meshgrid(xc, yc)
    inside = np.hypot(XX - cx, YY - cy) <= FOOTPRINT_R
    block = (((XX - cx + FOOTPRINT_R) // BLOCK_M) * 100 + ((YY - cy + FOOTPRINT_R) // BLOCK_M)).astype(int)
    bid = block[inside]; ub = np.unique(bid); idx = np.searchsorted(ub, bid)

    # per-block counts -> fast bootstrap
    def block_counts(G):
        return np.stack([np.bincount(idx, weights=G[k][inside], minlength=len(ub)) for k in range(G.shape[0])])
    cols = np.bincount(idx, minlength=len(ub)).astype(float)
    Cd, Co, Cu = block_counts(Gd), block_counts(Go), block_counts(Gu)
    rng = np.random.default_rng(SEED)
    picks = rng.integers(0, len(ub), (N_BOOT, len(ub)))
    w = np.stack([np.bincount(p, minlength=len(ub)) for p in picks]).astype(float)     # block multiplicities
    den = w @ cols
    boot = {s: (w @ C.T) / den[:, None] for s, C in (("drone", Cd), ("ouster", Co), ("union", Cu))}

    rows = []
    for k, (lo, hi) in enumerate(BANDS + [SENS_BAND]):
        occ = {s: float(C[k].sum() / cols.sum()) for s, C in (("drone", Cd), ("ouster", Co), ("union", Cu))}
        best = max(("drone", "ouster"), key=lambda s: occ[s])
        lo95, hi95 = np.percentile(boot[best][:, k], [2.5, 97.5]); halfw = float((hi95 - lo95) / 2)
        gain = occ["union"] - occ[best]
        g_boot = boot["union"][:, k] - np.maximum(boot["drone"][:, k], boot["ouster"][:, k])
        rows.append(dict(
            band=band_name(lo, hi), preregistered=(lo, hi) != SENS_BAND,
            occ_drone=occ["drone"], occ_ouster=occ["ouster"], occ_union=occ["union"],
            completeness_drone=occ["drone"] / occ["union"] if occ["union"] else float("nan"),
            completeness_ouster=occ["ouster"] / occ["union"] if occ["union"] else float("nan"),
            best_single=best, best_ci_low=float(lo95), best_ci_high=float(hi95), best_ci_halfwidth=halfw,
            fusion_gain=gain, gain_ci_low=float(np.percentile(g_boot, 2.5)), gain_ci_high=float(np.percentile(g_boot, 97.5)),
            fusion_worthwhile=bool(gain > halfw)))
    with open(out / "near_ground_occupancy.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)

    # negative control
    nc = None
    field = sc.field_trees(a.site, a.field_frame)
    # trees scored on the same domain as the random points: 1.5 m circle wholly inside the footprint (s13)
    trees = [t for t in field if t["footprint"] == str(a.footprint) and np.isfinite(t["x"])
             and math.hypot(t["x"] - cx, t["y"] - cy) <= FOOTPRINT_R - NC_RADIUS]
    if trees:
        allt = np.array([[t["x"], t["y"]] for t in field if np.isfinite(t["x"])])
        tr = np.array([[t["x"], t["y"]] for t in trees]); rnd = []
        rg = np.random.default_rng(SEED)
        while len(rnd) < NC_POINTS:
            q = np.array([cx, cy]) + rg.uniform(-1, 1, 2) * (FOOTPRINT_R - NC_RADIUS)
            if np.hypot(*(q - [cx, cy])) <= FOOTPRINT_R - NC_RADIUS and np.hypot(*(allt - q).T).min() >= NC_MIN_DIST:
                rnd.append(q)
        rnd = np.array(rnd)

        def circle_occ(G, pts):   # [points, bands]
            res = []
            for px, py in pts:
                m = np.hypot(XX - px, YY - py) <= NC_RADIUS
                res.append([G[k][m].mean() for k in range(G.shape[0])])
            return np.array(res)
        nc = []
        for s, G in (("drone", Gd), ("ouster", Go), ("union", Gu)):
            At, Ar = circle_occ(G, tr), circle_occ(G, rnd)
            for k, (lo, hi) in enumerate(BANDS + [SENS_BAND]):
                bt = [At[rg.integers(0, len(At), len(At)), k].mean() for _ in range(N_BOOT)]
                br = [Ar[rg.integers(0, len(Ar), len(Ar)), k].mean() for _ in range(N_BOOT)]
                tci, rci = np.percentile(bt, [2.5, 97.5]), np.percentile(br, [2.5, 97.5])
                nc.append(dict(sensor=s, band=band_name(lo, hi), n_trees=len(At), n_random=len(Ar),
                               occ_trees=float(At[:, k].mean()), trees_ci=[float(v) for v in tci],
                               occ_random=float(Ar[:, k].mean()), random_ci=[float(v) for v in rci],
                               result="PASS" if tci[0] > rci[1] else "FAIL"))
        with open(out / "negative_control.csv", "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(nc[0])); wr.writeheader(); wr.writerows(nc)

    summary = dict(site=a.site, footprint=str(a.footprint), field_frame=a.field_frame,
                   structures_removed=[s["id"] for s in structures], gedi_centre=[cx, cy], footprint_columns=int(cols.sum()),
                   n_blocks=len(ub), drone_file=str(a.drone), ouster_dir=str(a.ouster_dir),
                   bands=rows, negative_control=nc or "NOT ESTIMABLE (no field trees)")
    (out / "near_ground_summary.json").write_text(json.dumps(summary, indent=2))

    print(f"footprint {a.footprint}: {int(cols.sum())} columns, {len(ub)} blocks")
    print(f"{'band':10s} {'drone':>6s} {'ouster':>6s} {'union':>6s} {'gain':>6s} {'CIhw':>6s}  worthwhile")
    for r in rows:
        print(f"{r['band']:10s} {r['occ_drone']:6.3f} {r['occ_ouster']:6.3f} {r['occ_union']:6.3f} "
              f"{r['fusion_gain']:6.3f} {r['best_ci_halfwidth']:6.3f}  {r['fusion_worthwhile']}"
              + ("" if r["preregistered"] else "   (sensitivity)"))
    if nc:
        print("negative control (trees vs random):")
        for q in nc:
            print(f"  {q['sensor']:6s} {q['band']:10s} {q['occ_trees']:.3f} vs {q['occ_random']:.3f}  {q['result']}")


if __name__ == "__main__":
    main()
