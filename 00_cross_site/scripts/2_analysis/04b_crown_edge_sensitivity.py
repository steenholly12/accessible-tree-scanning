"""Step 4b - SENSITIVITY for 04: is the Ouster's wider crown a sparse-edge effect? (PREREGISTRATION s13, 2026-10-20)

WHY: the overlap (08/08b) put the crown-width disagreement in a 0.5-1.5 m fringe at 2-4 m that the drone doesn't
see. If the Ouster's +0.6 m across-row bias disappears once sparsely sampled edge cells are excluded, the crown
FAIL comes from how an edge is defined (both sensors agree on the dense crown), and the Arboretum crown rule
should carry a minimum-return rule. If the bias stays, the two views really see different crowns.

WHAT IT DOES
 1. Reruns 04 for every confirmatory footprint with --ouster-min-returns k (k = 2, 5, 10) into
    footprints/fpNN/crown_sensitivity/kK/ (the primary 04 output is untouched).
 2. Pools the crown pairs per k exactly as pool_results does (footprint cluster bootstrap).
 3. Returns per voxel in the 08 fringe: Ouster voxels at 2-4 m with no drone voxel within 0.5 m, vs Ouster voxels
    the drone also sees (median and share with <= 2 returns).

OUTPUT: results/<site>/2_analysis/pooled/crown_edge_sensitivity.json
USAGE:  py 04b_crown_edge_sensitivity.py --site bartleson   (GSL machine)
"""
import argparse
import csv
import importlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import os  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

step4 = importlib.import_module("04_crown_agreement")
o = importlib.import_module("08_sensor_overlap")
KS = (2, 5, 10)
METRICS = (("across_row_width", "across_drone", "across_ouster"), ("along_row_width", "along_drone", "along_ouster"),
           ("equivalent_area_diameter", "eqd_drone", "eqd_ouster"))


def pooled(rows):
    fp = [r["footprint"] for r in rows]; res = dict(n_pairs=len(rows))
    for name, kd, ko in METRICS:
        s = sc.agreement_stats(np.array([float(r[kd]) for r in rows]), np.array([float(r[ko]) for r in rows]), clusters=fp)
        s["agreement_class"] = step4.crown_class(s)[0]
        res[name] = {k: s[k] for k in ("bias", "bias_ci", "rmse", "rel_rmse_pct", "rel_rmse_pct_ci", "ccc", "ccc_ci", "agreement_class")}
    return res


def fringe_density(site, fp, walk, structures, dtm):
    """Returns per Ouster voxel at 2-4 m: fringe (no drone voxel within 0.5 m) vs shared."""
    cx, cy = sc.gedi_centre(site, fp)
    xyz = sc.read_las_xyz(sc.drone_clip(site, fp)); rr, cc = dtm.rowcol(xyz[:, 0], xyz[:, 1])
    Hd = xyz[:, 2] - dtm.a[rr.astype(int), cc.astype(int)]
    P = dict(np.load(walk / "ouster_normalized.npz"))
    kd = ~sc.structure_points(xyz[:, 0], xyz[:, 1], Hd, structures); ko = ~sc.structure_points(P["X"], P["Y"], P["H"], structures)
    r, c, z, ok = o.point_cells(xyz[:, 0], xyz[:, 1], Hd, cx, cy); D = o.voxelize(r, c, z, ok & kd)
    r, c, z, ok = o.point_cells(P["X"], P["Y"], P["H"], cx, cy); ok &= ko & (P["H"] >= 2.0) & (P["H"] < 4.0)
    cnt = np.bincount((z[ok] * o.N + r[ok]) * o.N + c[ok], minlength=o.NZ * o.N * o.N).reshape(o.NZ, o.N, o.N)
    near = o.dilate(D, int(round(o.TOL_XY_M / o.RES)), int(round(o.TOL_Z_M / o.RES)))
    return cnt[(cnt > 0) & ~near], cnt[(cnt > 0) & near]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); a = ap.parse_args()
    dirs = sc.site_dirs(a.site); pilot = set(sc.site_value(a.site, "pilot_footprints"))
    walks = {sc.fp_of_dir(w.name.split("_", 1)[1]): w for w in dirs["walks"].glob("O*_fp*")}
    fps = sorted((f for f in walks if f not in pilot), key=sc.fp_key)
    out = dict(site=a.site, footprints=fps, ks=KS, by_k={})

    base = []
    for f in fps:
        for r in csv.DictReader(open(dirs["analysis"] / "footprints" / sc.fp_dir_name(f) / "crown_pairs.csv")):
            r["footprint"] = f; base.append(r)
    out["by_k"]["0 (primary)"] = pooled(base)
    od = lambda f, k: dirs["analysis"] / "footprints" / sc.fp_dir_name(f) / "crown_sensitivity" / f"k{k}"
    run = lambda fk: subprocess.run([sys.executable, str(Path(__file__).with_name("04_crown_agreement.py")), "--site", a.site,
                                     "--ouster-dir", walks[fk[0]], "--footprint", fk[0], "--out", od(*fk),
                                     "--ouster-min-returns", str(fk[1])], check=True, capture_output=True, cwd=Path(__file__).parent)
    with ThreadPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) as ex:    # independent 04 runs
        list(ex.map(run, [(f, k) for k in KS for f in fps]))
    for k in KS:
        rows = []
        for f in fps:
            for r in csv.DictReader(open(od(f, k) / "crown_pairs.csv")):
                r["footprint"] = f; rows.append(r)
        out["by_k"][str(k)] = pooled(rows)

    structures = sc.non_tree_structures(True, a.site); dtm = sc.Raster(sc.site_value(a.site, "dtm"))
    fr, sh = [], []
    for f in fps:
        x, y = fringe_density(a.site, f, walks[f], structures, dtm); fr.append(x); sh.append(y)
    fr, sh = np.concatenate(fr), np.concatenate(sh)
    out["returns_per_voxel_2_4m"] = dict(
        fringe=dict(n_voxels=int(len(fr)), median=float(np.median(fr)), share_le2=float(np.mean(fr <= 2))),
        shared=dict(n_voxels=int(len(sh)), median=float(np.median(sh)), share_le2=float(np.mean(sh <= 2))))
    (dirs["pooled"] / "crown_edge_sensitivity.json").write_text(json.dumps(out, indent=2))

    for k, v in out["by_k"].items():
        s = v["across_row_width"]; e = v["equivalent_area_diameter"]
        print(f"k = {k:12s} pairs {v['n_pairs']:3d}  across-row bias {s['bias']:+.2f} rel {s['rel_rmse_pct']:.1f}% "
              f"CCC {s['ccc']:.2f} {s['agreement_class']:18s} | eq.diam bias {e['bias']:+.2f} rel {e['rel_rmse_pct']:.1f}% CCC {e['ccc']:.2f}")
    print("returns per voxel, 2-4 m:", out["returns_per_voxel_2_4m"])


if __name__ == "__main__":
    main()
