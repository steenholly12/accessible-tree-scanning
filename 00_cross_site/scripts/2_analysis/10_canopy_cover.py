"""Step 10 - Canopy cover per footprint: drone vs Ouster (PREREGISTRATION 13, 2026-10-21).

WHY: cover is the stand-level number managers and GEDI (L2B) use, and the capability map needs a footprint-level
metric next to height. A walked scanner sees the crowns from below, the drone from above; if both give the same
cover, either can supply it. GEDI L2B cover is not in the extracted files yet (add it when downloaded).

WHAT IT DOES (per confirmatory footprint, then pooled; pilot excluded)
 1. Heights as 05 (slo_common.footprint_heights). 0.25 m columns whose centre lies in the 25 m GEDI footprint.
 2. Cover = share of columns with >= K returns above CUT m. Primary: CUT 1.3 m (breast height), K 1.
    Sensitivity: CUT 2.0 m; K 5 (the 04b edge rule, which removed the Ouster's single-return crown halo).
 3. Agreement = Ouster - drone (absolute cover). Class per footprint and on the pooled mean absolute difference:
    PASS <= 0.10, MARGINAL <= 0.20, FAIL > 0.20 (the project's 10% materiality rule).

OUTPUT: footprints/fpNN/canopy_cover.json; pooled/canopy_cover_pooled.{json,csv}
USAGE:  py 10_canopy_cover.py --site bartleson
"""
import argparse
import csv
import json

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site  # noqa: E402

RES, FOOTPRINT_R = 0.25, 12.5
PRIMARY = (1.3, 1)
VARIANTS = {"1.3 m, k>=1 (primary)": (1.3, 1), "2.0 m, k>=1": (2.0, 1), "1.3 m, k>=5 (edge rule)": (1.3, 5)}
PASS_MAX, MARGINAL_MAX = 0.10, 0.20


def cover(X, Y, H, cx, cy, cut, k):
    r, c, ok, n = sc.column_index(X, Y, cx, cy, FOOTPRINT_R, RES)
    m = ok & (H > cut); cnt = np.zeros((n, n)); np.add.at(cnt, (r[m], c[m]), 1)
    xc = cx - FOOTPRINT_R + (np.arange(n) + 0.5) * RES; yc = cy + FOOTPRINT_R - (np.arange(n) + 0.5) * RES
    XX, YY = np.meshgrid(xc, yc); inside = np.hypot(XX - cx, YY - cy) <= FOOTPRINT_R
    return float((cnt[inside] >= k).mean())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_structure_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); structures = sc.non_tree_structures(not a.keep_structures, a.site)
    pilot = set(sc.site_value(a.site, "pilot_footprints")); rows = []
    for name, fp, label, las, has_field, _ in run_site.walks(a.site):
        if not has_field:
            continue
        (cx, cy), Dd, Oo = sc.footprint_heights(a.site, fp, D["walks"] / name, structures, radius=FOOTPRINT_R + 1)
        r = dict(footprint=fp, walk=name, pilot=fp in pilot)
        for lab, (cut, k) in VARIANTS.items():
            d, o = cover(*Dd, cx, cy, cut, k), cover(*Oo, cx, cy, cut, k)
            r[lab] = dict(drone=d, ouster=o, diff=o - d, cls=sc.classify(abs(o - d), PASS_MAX, MARGINAL_MAX))
        od = D["analysis"] / "footprints" / sc.fp_dir_name(fp); od.mkdir(parents=True, exist_ok=True)
        (od / "canopy_cover.json").write_text(json.dumps(r, indent=2)); rows.append(r)
        p = r["1.3 m, k>=1 (primary)"]
        print(f"fp{fp:>3s}  drone {p['drone']:.3f}  ouster {p['ouster']:.3f}  diff {p['diff']:+.3f}  {p['cls']}"
              + ("  (pilot)" if r["pilot"] else ""))
    conf = [r for r in rows if not r["pilot"]]
    pooled = dict(site=a.site, n_footprints=len(conf), thresholds=dict(pass_max=PASS_MAX, marginal_max=MARGINAL_MAX), variants={})
    for lab in VARIANTS:
        d = np.array([r[lab]["drone"] for r in conf]); o = np.array([r[lab]["ouster"] for r in conf]); diff = o - d
        mad = float(np.abs(diff).mean())
        pooled["variants"][lab] = dict(mean_drone=float(d.mean()), mean_ouster=float(o.mean()), mean_diff=float(diff.mean()),
                                       mean_abs_diff=mad, max_abs_diff=float(np.abs(diff).max()),
                                       per_footprint_classes={c: sum(r[lab]["cls"] == c for r in conf) for c in ("PASS", "MARGINAL", "FAIL")},
                                       cls=sc.classify(mad, PASS_MAX, MARGINAL_MAX))
    out = D["pooled"]; (out / "canopy_cover_pooled.json").write_text(json.dumps(pooled, indent=2))
    with open(out / "canopy_cover_pooled.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["footprint", "pilot", "variant", "drone", "ouster", "diff", "cls"])
        for r in rows:
            for lab in VARIANTS:
                w.writerow([r["footprint"], r["pilot"], lab, *(round(r[lab][k], 4) for k in ("drone", "ouster", "diff")), r[lab]["cls"]])
    print(json.dumps(pooled["variants"], indent=1))


if __name__ == "__main__":
    main()
