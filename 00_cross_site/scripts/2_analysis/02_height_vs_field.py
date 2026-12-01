"""Step 2 - Tree height: drone vs field, Ouster vs field, drone+Ouster vs field.

WHY (PREREGISTRATION.md section 4): height is the primary metric. The question
is not "does lidar correlate with the hypsometer" (correlation measures
association, not agreement - Bland & Altman 1986) but "is each sensor's error
small enough to stand in for the field measurement", judged against error
thresholds fixed before analysis, and "does fusing the two lidars beat the
best single sensor".

HEIGHT EXTRACTION RULES (frozen)
 * Field: hypsometer total height (GT height), Bartleson field layer.
 * Drone: max CHM (0.25 m, Kara's lidR CSF/TIN workflow) within 1.5 m of the
   field position. Secondary: Kara's Dalponte-segmented treetop (seg_height_m).
 * Ouster: 99.5th percentile of normalized point height within 1.5 m of the
   field position, after applying the step-1 correction. Requires >= 50 points
   and the full 1.5 m circle inside the clip, otherwise "not observed".
   'ouster_as_georef' = same rule without the correction (reported, not primary).
 * Fused: max(drone, Ouster) for trees observed by both.

USAGE
  # drone vs field, all Bartleson footprints
  py 02_height_vs_field.py --chm "<...>/bart_chm_0.25m_clipped.tif" --out ../../results/bartleson/2_analysis/all_trees
  # add Ouster + fused for one footprint (needs a placed walk from 01b)
  py 02_height_vs_field.py --chm ... --footprints 10 --ouster-dir ../../results/bartleson/1_georeferencing/walks/O02_fp10 \
     --out ../../results/bartleson/2_analysis/footprints/fp10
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

# Extraction radius = site height_radius_m (Bartleson 1.5 m, ~1/3 of the 4.37 m median crown; slo_common.SITES)
OUSTER_PCT = 99.5
OUSTER_MIN_PTS = 50
# Frozen thresholds (PREREGISTRATION.md section 4)
REL_RMSE_PASS, REL_RMSE_MARGINAL = 10.0, 20.0     # % of mean field height
COMPLETE_PASS, COMPLETE_MARGINAL = 90.0, 70.0     # % of field trees observed


def rematch_segmented(trees, structures, site):
    """Segmented-treetop arm: Kara's matching used the as-logged positions and includes structures, so
    re-match to her Dalponte treetops with the same rule (one-to-one within the site cap; PREREGISTRATION 2.2),
    after removing confirmed non-tree structures (00b)."""
    drop = {s["id"] for s in structures}
    with open(sc.site_value(site, "kara_treetops"), encoding="utf-8-sig") as f:
        tops = [(float(r["x"]), float(r["y"]), float(r["height_m"])) for r in csv.DictReader(f) if r["treeID"] not in drop]
    for t in trees:
        t["h_drone_seg"] = float("nan")
    ok = [t for t in trees if np.isfinite(t["x"])]
    for i, j, _ in sc.match_one_to_one([(t["x"], t["y"]) for t in ok], [q[:2] for q in tops], sc.site_value(site, "match_cap_m")):
        ok[i]["h_drone_seg"] = tops[j][2]


def ouster_height(P, x, y, sx, sy, radius):
    X, Y, H = P["X"] + sx, P["Y"] + sy, P["H"]
    if not (X.min() + radius <= x <= X.max() - radius and Y.min() + radius <= y <= Y.max() - radius):
        return float("nan"), 0
    m = (X - x) ** 2 + (Y - y) ** 2 <= radius ** 2
    if m.sum() < OUSTER_MIN_PTS:
        return float("nan"), int(m.sum())
    return float(np.percentile(H[m], OUSTER_PCT)), int(m.sum())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chm", help="drone CHM, 0.25 m (default: the site's chm_025)"); ap.add_argument("--out", required=True)
    ap.add_argument("--footprints", nargs="*", help="field footprint numbers (default: all)")
    ap.add_argument("--ouster-dir", help="folder with step-1 ouster_normalized.npz + registration.json")
    ap.add_argument("--radius", type=float, help="SENSITIVITY only: extraction radius (m) instead of the site's height_radius_m "
                    "(Arboretum 1.5 m check, s13 2026-10-22)")
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    radius = a.radius or sc.site_value(a.site, "height_radius_m")

    structures = sc.non_tree_structures(not a.keep_structures, a.site)
    chm = sc.mask_raster_structures(sc.Raster(a.chm or sc.site_value(a.site, "chm_025")), structures)
    trees = [t for t in sc.field_trees(a.site, a.field_frame) if np.isfinite(t["h_field"])]
    if a.field_frame != "as_logged" or structures:
        rematch_segmented(trees, structures, a.site)
    if a.footprints:
        trees = [t for t in trees if t["footprint"] in set(a.footprints)]
    P = None
    if a.ouster_dir:
        P = dict(np.load(Path(a.ouster_dir) / "ouster_normalized.npz"))
        reg = json.loads((Path(a.ouster_dir) / "registration.json").read_text())
        sx, sy = reg["correction_east_m"], reg["correction_north_m"]
        if not reg.get("usable_for_ouster_arms", True):     # PREREGISTRATION.md 2.5
            print("Footprint excluded from Ouster arms by the registration-quality rule:", reg["usable_reason"])
            P = None
        elif structures:
            keep = ~sc.structure_points(P["X"] + sx, P["Y"] + sy, P["H"], structures)
            P = {k: v[keep] for k, v in P.items()}

    rows = []
    for t in trees:
        row = dict(label=t["label"], footprint=t["footprint"], h_field=t["h_field"],
                   h_drone=chm.max_within(t["x"], t["y"], radius), h_drone_seg=t["h_drone_seg"])
        if P is not None:
            row["h_ouster"], row["ouster_pts"] = ouster_height(P, t["x"], t["y"], sx, sy, radius)
            row["h_ouster_as_georef"], _ = ouster_height(P, t["x"], t["y"], 0.0, 0.0, radius)
            row["h_fused"] = (max(row["h_drone"], row["h_ouster"])
                              if np.isfinite(row["h_drone"]) and np.isfinite(row["h_ouster"]) else float("nan"))
        rows.append(row)

    with open(out / "height_per_tree.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    ref = np.array([r["h_field"] for r in rows]); fp = [r["footprint"] for r in rows]
    clusters = fp if len(set(fp)) > 1 else None
    methods = ["h_drone", "h_drone_seg"] + (["h_ouster", "h_ouster_as_georef", "h_fused"] if P is not None else [])
    if P is not None:   # restrict every method to trees inside the Ouster clip, so all arms share one sample
        inclip = np.array([np.isfinite(r["h_ouster"]) or np.isfinite(r["h_ouster_as_georef"]) or r["ouster_pts"] > 0
                           for r in rows])
    summary = dict(site=a.site, n_field_trees=len(rows), footprints=sorted(set(fp), key=sc.fp_key), field_frame=a.field_frame,
                   structures_removed=[s["id"] for s in structures], methods={})
    for mth in methods:
        est = np.array([r[mth] for r in rows], float)
        rf = ref.copy()
        if P is not None:
            rf = np.where(inclip, rf, np.nan); est = np.where(inclip, est, np.nan)
        s = sc.agreement_stats(rf, est, clusters=clusters)
        s["accuracy_class"] = sc.classify(s["rel_rmse_pct"], REL_RMSE_PASS, REL_RMSE_MARGINAL, s["rel_rmse_pct_ci"])
        s["completeness_class"] = ("PASS" if s["completeness_pct"] >= COMPLETE_PASS else
                                   "MARGINAL" if s["completeness_pct"] >= COMPLETE_MARGINAL else "FAIL")
        summary["methods"][mth] = s

    if P is not None:   # sensor-vs-sensor agreement and the pre-registered reference check (s4.5)
        d = np.array([r["h_drone"] for r in rows]); o = np.array([r["h_ouster"] for r in rows])
        so = sc.agreement_stats(d, o)
        summary["ouster_vs_drone"] = so
        best_vs_field = max(summary["methods"]["h_drone"]["ccc"], summary["methods"]["h_ouster"]["ccc"])
        summary["reference_check"] = dict(
            ccc_lidar_vs_lidar=so["ccc"], best_ccc_lidar_vs_field=best_vs_field,
            field_reference_flagged=bool(so["ccc"] > best_vs_field),
            rule="Flag the hypsometer as the limiting reference if the two lidars agree with each "
                 "other (CCC) better than either agrees with the field (Wang et al. 2019).")
        dr, fu = summary["methods"]["h_drone"], summary["methods"]["h_fused"]
        summary["fusion_decision"] = dict(
            drone_rmse=dr["rmse"], fused_rmse=fu["rmse"], fused_rmse_ci=fu["rmse_ci"],
            worthwhile=bool(fu["rmse_ci"][1] < dr["rmse"]),
            rule="Fusion is worthwhile for height only if the upper 95% CI of fused RMSE is below the "
                 "best single-sensor RMSE (PREREGISTRATION.md s4.4).")
    (out / "height_summary.json").write_text(json.dumps(summary, indent=2))

    print(f"{'method':22s} {'n':>3s} {'bias':>6s} {'MAE':>5s} {'RMSE':>5s} {'rel%':>5s} {'CCC':>5s}  accuracy  complete")
    for mth, s in summary["methods"].items():
        print(f"{mth:22s} {s['n']:3d} {s['bias']:6.2f} {s['mae']:5.2f} {s['rmse']:5.2f} {s['rel_rmse_pct']:5.1f} "
              f"{s['ccc']:5.2f}  {s['accuracy_class']:8s}  {s['completeness_class']} ({s['completeness_pct']:.0f}%)")
    for k in ("ouster_vs_drone", "reference_check", "fusion_decision"):
        if k in summary:
            v = summary[k]
            print(k, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()
                      if not kk.endswith("_ci") and kk != "rule"})


if __name__ == "__main__":
    main()
