"""Step 12 - Crown volume, Ouster vs drone (PREREGISTRATION 6 step 4; rules fixed in s13 2026-10-21).

WHY: crown width only sees the crown's outline. Volume is the 3-D crown, the input to fruit-tree canopy and biomass
models (Ma et al. 2025), and it is where a sensor looking up (Ouster) and one looking down (drone) should differ most:
the drone sees the top and sides, the Ouster the underside and sides. If they agree, either can supply volume.

WHAT IT DOES (every 04 crown pair, all confirmatory footprints, then pooled; pilot excluded)
 1. Both sensors' points inside the DRONE crown polygon (04's 0.5 m crown cells, as 09), height >= 0.5 m.
 2. Density-fair: each sensor thinned to one point (voxel centre) per 0.10 m voxel.
 3. Alpha-shape volume (alpha radius 0.5 m, primary): Delaunay tetrahedra with circumradius <= alpha, volumes summed.
    Convex hull (secondary). Alpha 1.0 m (sensitivity).
 4. Agreement (sc.agreement_stats, footprint-cluster bootstrap) and class: CCC >= 0.95 PASS, 0.90-0.95 MARGINAL.
 5. Post hoc, exploratory (s13 2026-10-21): the sensors see different parts of the crown (the drone is the sparse one
    inside it; a >= k returns-per-voxel rule removes drone volume, not Ouster noise). So the crown is also built from
    BOTH sensors' voxels, and each sensor's share of that combined alpha volume is reported (3-D analogue of 08).

OUTPUT: footprints/fpNN/crown_volume.csv; pooled/crown_volume_pooled.json
USAGE:  py 12_crown_volume.py --site bartleson
"""
import argparse
import csv
import json

import numpy as np
from scipy.spatial import ConvexHull, Delaunay, QhullError

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site  # noqa: E402

FLOOR_M, VOXEL_M = 0.5, 0.10
ALPHAS = {"alpha 0.5 m (primary)": 0.5, "alpha 1.0 m": 1.0}
MIN_PTS = 50


def thin(P):
    v = np.unique(np.floor(P / VOXEL_M).astype(np.int64), axis=0)
    return (v + 0.5) * VOXEL_M


def alpha_volume(P, alpha):
    # 2026-11-10 (s13): local coordinates. On raw UTM (Arboretum northing ~3.9e6 m) the 0.1 m lattice loses precision
    # in the Delaunay / circumradius algebra (alpha 0.5 m gave 0.44 m3 per crown vs 333 m3 at alpha 1.0 m).
    P = P - P.mean(0)
    try:
        tri = Delaunay(P)
    except QhullError:
        return float("nan")
    T = P[tri.simplices]                                  # [n, 4, 3]
    a, b, c, d = T[:, 0], T[:, 1], T[:, 2], T[:, 3]
    vol = np.abs(np.einsum("ij,ij->i", a - d, np.cross(b - d, c - d))) / 6.0
    # circumradius of each tetrahedron
    A = np.stack([b - a, c - a, d - a], 1); rhs = 0.5 * np.einsum("ijk,ijk->ij", A, A)
    ok = vol > 1e-12
    centre = np.full_like(a, np.nan); centre[ok] = np.linalg.solve(A[ok], rhs[ok][..., None])[..., 0]
    R = np.linalg.norm(centre, axis=1)
    return float(vol[ok & (R <= alpha)].sum())


def hull_volume(P):
    try:
        return float(ConvexHull(P - P.mean(0)).volume)
    except QhullError:
        return float("nan")


def vol_class(ccc):
    return "PASS" if ccc >= 0.95 else ("MARGINAL" if ccc >= 0.90 else "FAIL")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_structure_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); structures = sc.non_tree_structures(not a.keep_structures, a.site)
    pilot = set(sc.site_value(a.site, "pilot_footprints")); rows = []
    for name, fp, label, las, has_field, _ in run_site.walks(a.site):
        if not has_field:
            continue
        fd = D["analysis"] / "footprints" / sc.fp_dir_name(fp)
        L = np.load(fd / "crown_labels.npz"); cr = L["crowns_drone"]; wx0, wy0, res = float(L["wx0"]), float(L["wy0"]), float(L["res"])
        pairs = list(csv.DictReader(open(fd / "crown_pairs.csv")))
        _, Dd, Oo = sc.footprint_heights(a.site, fp, D["walks"] / name, structures, radius=30.0)
        lab = {}
        for s, (X, Y, H) in (("drone", Dd), ("ouster", Oo)):
            r = ((wy0 - Y) // res).astype(int); c = ((X - wx0) // res).astype(int)
            ok = (r >= 0) & (c >= 0) & (r < cr.shape[0]) & (c < cr.shape[1]) & (H >= FLOOR_M)
            l = np.zeros(len(X), np.int32); l[ok] = cr[r[ok], c[ok]]
            o = np.argsort(l, kind="stable"); lab[s] = (l, o, np.column_stack([X, Y, H]))
        fp_rows = []
        for p in pairs:
            k = int(p["drone_crown"]); row = dict(footprint=fp, drone_crown=k, field_label=p["field_label"], pilot=fp in pilot)
            TT = {}
            for s in ("drone", "ouster"):
                l, o, P = lab[s]
                sel = o[np.searchsorted(l[o], k):np.searchsorted(l[o], k, side="right")]
                T = thin(P[sel]); row[f"n_vox_{s}"] = len(T); TT[s] = T
                for lbl, al in ALPHAS.items():
                    row[f"{s}_{lbl.split(' (')[0].replace(' ', '_')}"] = alpha_volume(T, al) if len(T) >= MIN_PTS else float("nan")
                row[f"{s}_hull"] = hull_volume(T) if len(T) >= MIN_PTS else float("nan")
            U = np.unique(np.vstack([TT["drone"], TT["ouster"]]).round(3), axis=0)
            vu = alpha_volume(U, ALPHAS["alpha 0.5 m (primary)"]) if len(U) >= MIN_PTS else float("nan")
            row["combined_alpha_0.5_m"] = vu
            for s in ("drone", "ouster"):
                row[f"share_of_combined_{s}"] = row[f"{s}_alpha_0.5_m"] / vu if vu and np.isfinite(vu) else float("nan")
            fp_rows.append(row)
        with open(fd / "crown_volume.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(fp_rows[0])); w.writeheader(); w.writerows(fp_rows)
        rows += fp_rows
        print(f"fp{fp:>3s}: {len(fp_rows)} pairs  median alpha-0.5 volume drone "
              f"{np.nanmedian([r['drone_alpha_0.5_m'] for r in fp_rows]):.1f} m3, Ouster {np.nanmedian([r['ouster_alpha_0.5_m'] for r in fp_rows]):.1f} m3")

    conf = [r for r in rows if not r["pilot"]]
    pooled = dict(site=a.site, n_pairs=len(conf), settings=dict(floor_m=FLOOR_M, voxel_m=VOXEL_M, alphas=ALPHAS, min_vox=MIN_PTS), metrics={})
    for key in ("alpha_0.5_m", "alpha_1.0_m", "hull"):
        d = np.array([r[f"drone_{key}"] for r in conf]); o = np.array([r[f"ouster_{key}"] for r in conf])
        cl = np.array([r["footprint"] for r in conf]); ok = np.isfinite(d) & np.isfinite(o)
        st = sc.agreement_stats(d[ok], o[ok], clusters=cl[ok])
        st = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in st.items()}
        pooled["metrics"][key] = dict(n=int(ok.sum()), mean_drone_m3=float(d[ok].mean()), mean_ouster_m3=float(o[ok].mean()),
                                      agreement=st, cls=vol_class(st["ccc"]) + (" (uncertain)" if st.get("ccc_ci") and min(st["ccc_ci"]) < 0.90 <= st["ccc"] else ""))
    sh = {s: np.array([r[f"share_of_combined_{s}"] for r in conf]) for s in ("drone", "ouster")}
    pooled["share_of_combined_crown"] = {s: dict(median=float(np.nanmedian(v)), iqr=[float(x) for x in np.nanpercentile(v, [25, 75])])
                                         for s, v in sh.items()}
    pooled["share_of_combined_crown"]["median_gain_over_best_single"] = float(np.nanmedian(1 / np.maximum(sh["drone"], sh["ouster"]) - 1))
    (D["pooled"] / "crown_volume_pooled.json").write_text(json.dumps(pooled, indent=2, default=lambda v: [float(x) for x in v]))
    print("share of combined crown:", json.dumps(pooled["share_of_combined_crown"]))
    for k, v in pooled["metrics"].items():
        s = v["agreement"]
        print(f"{k:12s} n {v['n']:3d}  drone {v['mean_drone_m3']:5.1f}  Ouster {v['mean_ouster_m3']:5.1f} m3  bias {s['bias']:+.2f}  "
              f"rel RMSE {s['rel_rmse_pct']:.1f}%  CCC {s['ccc']:.2f} {[round(x, 2) for x in s.get('ccc_ci', [])]}  {v['cls']}")


if __name__ == "__main__":
    main()
