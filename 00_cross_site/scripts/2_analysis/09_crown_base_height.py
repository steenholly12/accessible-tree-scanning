"""Step 9 - Crown base height (the "ladder" metric): does the walked Ouster see crown bases the drone can't?

WHY (PREREGISTRATION.md s7, specified in s13 2026-10-20): crown base height (CBH) is the gap between the ground and
the live crown, the ladder-fuel link in fire work (Andersen et al. 2005). A sensor looking up from below should
see crown bases best, so this is the structural metric where the walked lidar is expected to differ from the
drone. Exploratory: no thresholds, reported descriptively.

WHAT IT DOES (per footprint, for every Ouster-drone crown pair from 04)
 1. Both sensors are profiled inside the DRONE crown polygon (04's 0.5 m crown cells), so they share one horizontal
    extent and only the vertical answer is compared. Heights: drone = Z - site DTM; Ouster = its own ground.
 2. Occupancy per 0.25 m layer = share of the polygon's cells holding >= 1 return in that layer.
 3. CBH = bottom of the lowest layer at or above 0.5 m from which occupancy stays >= 10% in every layer up to the
    sensor's crown top (95th percentile of its returns in the polygon). Sensitivity: 5% and 20%.
 4. Ouster vs drone: bias, RMSE, CCC (agreement_stats), and the share of crowns at the 0.5 m floor.

INPUT: 04's crown_labels.npz + crown_pairs.csv in --fp-dir.  OUTPUT (in --fp-dir): cbh_pairs.csv, cbh_summary.json
USAGE
  py 09_crown_base_height.py --site bartleson --footprint 10 --drone "<DRONE_DATA>/drone_20260829_fp10_r25m.las" \
     --ouster-dir ../../results/bartleson/1_georeferencing/walks/O02_fp10 \
     --fp-dir ../../results/bartleson/2_analysis/footprints/fp10
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

LAYER_M = 0.25
FLOOR_M = 0.5
THRESHOLDS = (0.05, 0.10, 0.20)
PRIMARY_THR = 0.10
TOP_PCT = 95


def cbh(H, cell, n_cells, thr):
    """Crown base height from point heights H and their polygon-cell index (0..n_cells-1)."""
    if len(H) < 20:
        return float("nan"), float("nan")
    top = float(np.percentile(H, TOP_PCT))
    nl = int(np.ceil(top / LAYER_M))
    if nl * LAYER_M <= FLOOR_M:
        return float("nan"), top
    occ = np.zeros((nl, n_cells), bool)
    k = (H >= 0) & (H < nl * LAYER_M)
    occ[(H[k] // LAYER_M).astype(int), cell[k]] = True
    share = occ.mean(1)
    first = int(round(FLOOR_M / LAYER_M))
    ok = share[first:nl] >= thr
    if not ok[-1]:                         # the crown top layer itself is sparse: walk down to the last dense layer
        dense = np.flatnonzero(ok)
        if not len(dense):
            return float("nan"), top
        ok = ok[:dense[-1] + 1]
    gap = np.flatnonzero(~ok)              # CBH = just above the highest sparse layer below the crown
    return (first + (gap[-1] + 1 if len(gap) else 0)) * LAYER_M, top


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--footprint", required=True); ap.add_argument("--drone", required=True)
    ap.add_argument("--ouster-dir", required=True); ap.add_argument("--fp-dir", required=True)
    sc.add_site_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); fd = Path(a.fp_dir)
    structures = sc.non_tree_structures(not a.keep_structures, a.site)

    L = np.load(fd / "crown_labels.npz"); cr = L["crowns_drone"]; wx0, wy0, res = float(L["wx0"]), float(L["wy0"]), float(L["res"])
    pairs = list(csv.DictReader(open(fd / "crown_pairs.csv"))) if (fd / "crown_pairs.csv").exists() else []

    xyz = sc.read_las_xyz(a.drone); dtm = sc.Raster(sc.site_value(a.site, "dtm"))
    rr, cc = dtm.rowcol(xyz[:, 0], xyz[:, 1]); Hd = xyz[:, 2] - dtm.a[rr.astype(int), cc.astype(int)]
    reg = json.loads((Path(a.ouster_dir) / "registration.json").read_text())
    P = dict(np.load(Path(a.ouster_dir) / "ouster_normalized.npz"))
    Xo = P["X"] + reg.get("correction_east_m", 0.0); Yo = P["Y"] + reg.get("correction_north_m", 0.0)

    def labelled(X, Y, H):
        keep = ~sc.structure_points(X, Y, H, structures)
        r = ((wy0 - Y) // res).astype(int); c = ((X - wx0) // res).astype(int)
        ok = keep & (r >= 0) & (c >= 0) & (r < cr.shape[0]) & (c < cr.shape[1])
        lab = np.zeros(len(X), np.int32); lab[ok] = cr[r[ok], c[ok]]
        return lab, r * cr.shape[1] + c

    lab_d, flat_d = labelled(xyz[:, 0], xyz[:, 1], Hd)
    lab_o, flat_o = labelled(Xo, Yo, P["H"])
    order_d, order_o = np.argsort(lab_d, kind="stable"), np.argsort(lab_o, kind="stable")
    bounds = lambda lab, order, k: order[np.searchsorted(lab[order], k):np.searchsorted(lab[order], k, side="right")]

    rows = []
    for p in pairs:
        k = int(p["drone_crown"]); cells = np.flatnonzero(cr.ravel() == k)
        idx = {f: i for i, f in enumerate(cells)}
        row = dict(drone_crown=k, ouster_crown=int(p["ouster_crown"]), field_label=p["field_label"], n_cells=len(cells))
        for name, lab, order, flat, H in (("drone", lab_d, order_d, flat_d, Hd), ("ouster", lab_o, order_o, flat_o, P["H"])):
            sel = bounds(lab, order, k)
            ci = np.array([idx[f] for f in flat[sel]], int)
            row[f"n_pts_{name}"] = len(sel)
            for thr in THRESHOLDS:
                b, top = cbh(H[sel], ci, len(cells), thr)
                row[f"cbh_{name}_{int(thr * 100)}"] = b
            row[f"top_{name}"] = top
        rows.append(row)
    if rows:
        with open(fd / "cbh_pairs.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    summary = dict(site=a.site, footprint=str(a.footprint), n_pairs=len(rows),
                   settings=dict(layer_m=LAYER_M, floor_m=FLOOR_M, thresholds=THRESHOLDS, primary=PRIMARY_THR, top_pct=TOP_PCT),
                   by_threshold={})
    for thr in THRESHOLDS:
        t = int(thr * 100)
        d = np.array([r[f"cbh_drone_{t}"] for r in rows], float); o = np.array([r[f"cbh_ouster_{t}"] for r in rows], float)
        ok = np.isfinite(d) & np.isfinite(o)
        s = sc.agreement_stats(d, o) if ok.sum() >= 3 else "NOT ESTIMABLE (n < 3)"
        summary["by_threshold"][f"{t}%"] = dict(
            agreement=s, n_both=int(ok.sum()), mean_drone=float(np.nanmean(d)) if np.isfinite(d).any() else float("nan"),
            mean_ouster=float(np.nanmean(o)) if np.isfinite(o).any() else float("nan"),
            share_at_floor_drone=float(np.mean(d[np.isfinite(d)] <= FLOOR_M)) if np.isfinite(d).any() else float("nan"),
            share_at_floor_ouster=float(np.mean(o[np.isfinite(o)] <= FLOOR_M)) if np.isfinite(o).any() else float("nan"))
    (fd / "cbh_summary.json").write_text(json.dumps(summary, indent=2))
    print(f"footprint {a.footprint}: {len(rows)} crown pairs")
    for k, v in summary["by_threshold"].items():
        s = v["agreement"]
        txt = s if isinstance(s, str) else f"bias {s['bias']:+.2f} RMSE {s['rmse']:.2f} CCC {s['ccc']:.2f}"
        print(f"  {k:4s} n {v['n_both']:3d} drone {v['mean_drone']:.2f} Ouster {v['mean_ouster']:.2f}  {txt}  "
              f"at floor: drone {v['share_at_floor_drone']:.0%} Ouster {v['share_at_floor_ouster']:.0%}")


if __name__ == "__main__":
    main()
