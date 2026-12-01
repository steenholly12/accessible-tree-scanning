"""Step 6 - Stem diameter from the walked Ouster (exploratory): can a backpack lidar recover stems at all?

WHY (PREREGISTRATION.md s8): B2's single-view photogrammetric scan could not recover stem diameter (r = -0.37). A
walked, multi-view lidar is the standard fix (Liang et al. 2018), and one pilot tree matched tape within 1.8 cm.
Framed as stem-detection reliability, not as a biomass input (that is Kara's question).

WHAT IT DOES (per footprint; every rule is frozen in s8)
 1. Slice: Ouster points within +/- 5 cm of the site's DBH height above the Ouster ground (0.10 m Bartleson SOP,
    1.30 m Arboretum).
 2. Seed: the field position (datum-corrected); search 0.6 m; re-centre on the densest 2 cm cell.
 3. Fit: RANSAC circle (2 cm inlier tolerance, 500 iterations, seed 20261019), then a Kasa algebraic least-squares
    refit on the inliers (Kasa 1976).
 4. Gates: >= 30 inliers, >= 120 deg of arc covered, diameter 5-100 cm. A stem failing a gate is NOT DETECTED
    (it lowers completeness; it is never dropped).
 Classes vs tape: RMSE PASS <= 2 cm, MARGINAL 2-4 cm, FAIL > 4 cm; completeness 90 / 70 % (s5).

OUTPUT (in --out): dbh_per_tree.csv, dbh_summary.json
USAGE
  py 06_stem_dbh.py --site bartleson --footprint 10 \
     --ouster-dir ../../results/bartleson/1_georeferencing/walks/O02_fp10 --out ../../results/bartleson/2_analysis/footprints/fp10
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

SLICE_HALF_M = 0.05
SEARCH_M = 0.6
DENSE_CELL_M = 0.02
RANSAC_TOL_M, RANSAC_ITER, SEED = 0.02, 500, 20261019
MIN_INLIERS, MIN_ARC_DEG = 30, 120.0
DIAM_RANGE_CM = (5.0, 100.0)
RMSE_PASS_CM, RMSE_MARGINAL_CM = 2.0, 4.0
COMPLETE_PASS, COMPLETE_MARGINAL = 90.0, 70.0


def circle_3pt(p):
    (x1, y1), (x2, y2), (x3, y3) = p
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return None
    s1, s2, s3 = x1 * x1 + y1 * y1, x2 * x2 + y2 * y2, x3 * x3 + y3 * y3
    cx = (s1 * (y2 - y3) + s2 * (y3 - y1) + s3 * (y1 - y2)) / d
    cy = (s1 * (x3 - x2) + s2 * (x1 - x3) + s3 * (x2 - x1)) / d
    return cx, cy, math.hypot(x1 - cx, y1 - cy)


def kasa(xy):
    A = np.c_[2 * xy[:, 0], 2 * xy[:, 1], np.ones(len(xy))]; b = (xy ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(A, b, rcond=None)[0]
    return cx, cy, math.sqrt(max(c + cx * cx + cy * cy, 0.0))


def arc_deg(xy, cx, cy):
    ang = np.sort(np.degrees(np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx)))
    gaps = np.diff(np.r_[ang, ang[0] + 360])
    return float(360 - gaps.max())


def fit_stem(xy, rng):
    # 2026-11-10 (s13): fit in local coordinates. On raw UTM (Arboretum northing ~3.9e6 m) x^2 + y^2 ~ 1e13 and the
    # float64 circle algebra loses the centimetres (fits came out ~4e8 cm). Same circles, numerically stable.
    o = xy.mean(0); xy = xy - o
    best = None
    rmax = DIAM_RANGE_CM[1] / 200
    for _ in range(RANSAC_ITER):
        c = circle_3pt(xy[rng.choice(len(xy), 3, replace=False)])
        if c is None or c[2] > rmax:
            continue
        inl = np.abs(np.hypot(xy[:, 0] - c[0], xy[:, 1] - c[1]) - c[2]) <= RANSAC_TOL_M
        if best is None or inl.sum() > best.sum():
            best = inl
    if best is None or best.sum() < 3:
        return None
    cx, cy, r = kasa(xy[best])
    return dict(cx=cx + o[0], cy=cy + o[1], d_cm=200 * r, n_inliers=int(best.sum()), arc_deg=arc_deg(xy[best], cx, cy))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--footprint", required=True); ap.add_argument("--ouster-dir", required=True)
    ap.add_argument("--out", required=True)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    h0 = sc.site_value(a.site, "dbh_height_m"); rng = np.random.default_rng(SEED)

    reg = json.loads((Path(a.ouster_dir) / "registration.json").read_text())
    if not reg.get("usable_for_ouster_arms", True):
        raise SystemExit("Walk excluded by the registration-quality rule: " + reg["usable_reason"])
    P = dict(np.load(Path(a.ouster_dir) / "ouster_normalized.npz"))
    s = np.abs(P["H"] - h0) <= SLICE_HALF_M
    X = P["X"][s] + reg.get("correction_east_m", 0.0); Y = P["Y"][s] + reg.get("correction_north_m", 0.0)
    Xa, Ya = P["X"] + reg.get("correction_east_m", 0.0), P["Y"] + reg.get("correction_north_m", 0.0)
    xmin, xmax, ymin, ymax = Xa.min(), Xa.max(), Ya.min(), Ya.max()

    trees = [t for t in sc.field_trees(a.site, a.field_frame) if t["footprint"] == str(a.footprint)
             and np.isfinite(t["x"]) and np.isfinite(t["dbh_cm"]) and t["dbh_cm"] > 0]
    rows = []
    for t in trees:
        row = dict(label=t["label"], footprint=t["footprint"], dbh_tape_cm=t["dbh_cm"], dbh_ouster_cm=float("nan"),
                   n_slice=0, n_inliers=0, arc_deg=float("nan"), seed_shift_m=float("nan"), detected=False, reason="")
        if not (xmin + SEARCH_M <= t["x"] <= xmax - SEARCH_M and ymin + SEARCH_M <= t["y"] <= ymax - SEARCH_M):
            row["reason"] = "outside walk"; rows.append(row); continue
        m = np.hypot(X - t["x"], Y - t["y"]) <= SEARCH_M
        row["n_slice"] = int(m.sum())
        if m.sum() < MIN_INLIERS:
            row["reason"] = "too few slice points"; rows.append(row); continue
        xy = np.c_[X[m], Y[m]]
        cell = np.floor(xy / DENSE_CELL_M).astype(np.int64)
        u, inv, cnt = np.unique(cell, axis=0, return_inverse=True, return_counts=True)
        dense = (u[cnt.argmax()] + 0.5) * DENSE_CELL_M
        row["seed_shift_m"] = float(np.hypot(dense[0] - t["x"], dense[1] - t["y"]))
        near = np.hypot(xy[:, 0] - dense[0], xy[:, 1] - dense[1]) <= DIAM_RANGE_CM[1] / 200 + RANSAC_TOL_M
        f = fit_stem(xy[near], rng) if near.sum() >= 3 else None
        if f is None:
            row["reason"] = "no circle"; rows.append(row); continue
        row.update(dbh_ouster_cm=f["d_cm"], n_inliers=f["n_inliers"], arc_deg=f["arc_deg"])
        gates = [(f["n_inliers"] >= MIN_INLIERS, "< 30 inliers"), (f["arc_deg"] >= MIN_ARC_DEG, "< 120 deg arc"),
                 (DIAM_RANGE_CM[0] <= f["d_cm"] <= DIAM_RANGE_CM[1], "diameter outside 5-100 cm")]
        failed = [why for ok, why in gates if not ok]
        row["detected"] = not failed; row["reason"] = "; ".join(failed)
        rows.append(row)
    if rows:
        with open(out / "dbh_per_tree.csv", "w", newline="") as fo:
            w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    inwalk = [r for r in rows if r["reason"] != "outside walk"]
    ref = np.array([r["dbh_tape_cm"] for r in inwalk]); est = np.array([r["dbh_ouster_cm"] if r["detected"] else np.nan for r in inwalk])
    summary = dict(site=a.site, footprint=str(a.footprint), dbh_height_m=h0, n_trees_in_walk=len(inwalk),
                   n_detected=int(np.isfinite(est).sum()),
                   reasons={k: sum(r["reason"] == k for r in inwalk) for k in sorted({r["reason"] for r in inwalk})})
    if np.isfinite(est).sum() >= 3:
        st = sc.agreement_stats(ref, est)
        st["accuracy_class"] = sc.classify(st["rmse"], RMSE_PASS_CM, RMSE_MARGINAL_CM, st["rmse_ci"])
        st["completeness_class"] = ("PASS" if st["completeness_pct"] >= COMPLETE_PASS else
                                    "MARGINAL" if st["completeness_pct"] >= COMPLETE_MARGINAL else "FAIL")
        summary["agreement_cm"] = st
    (out / "dbh_summary.json").write_text(json.dumps(summary, indent=2))
    a_ = summary.get("agreement_cm")
    print(f"footprint {a.footprint}: {summary['n_detected']}/{summary['n_trees_in_walk']} stems detected; "
          + (f"bias {a_['bias']:+.1f} cm RMSE {a_['rmse']:.1f} cm  {a_['accuracy_class']}" if a_ else "n < 3")
          + f"  reasons {summary['reasons']}")


if __name__ == "__main__":
    main()
