"""Step 11 - Detection rate: what share of the field trees does each sensor find? (PREREGISTRATION 5; run 2026-10-21)

WHY: in the capability map, "can the sensor find the tree?" comes before "how tall is it?". Section 5 was specified
but never run. 04 already segmented both sensors with the same code (lmf + Dalponte port), so this only scores
its treetops against the field trees.

WHAT IT DOES (per confirmatory footprint, then pooled; pilot excluded)
 0. Field trees = every SURVEYED tree with a position, height or not. Bartleson: Kara's full list
    data/clipped_ground_trees_br.csv (134 trees; Arrow lat/lon + datum shift). The height file used elsewhere keeps only
    trees with a hypsometer height (120), which would drop 6 surveyed trees in footprint 11 from the denominator.
 1. Segmentation arm: field trees of the footprint matched one-to-one to a sensor treetop within the site cap
    (2.2: 4.0 m Bartleson). Detection = matched / field trees. Median match distance reported.
 2. Ouster point arm (Section 5): field tree observed if >= 50 Ouster points lie within 1.5 m of it.
 3. Commission (not classed - not every tree in the circle was surveyed): treetops > 2 m tall whose top lies in the
    25 m footprint circle with no field match.
 4. Classes on the pooled detection rate: PASS >= 90%, MARGINAL 70-90%, FAIL < 70% (ERROR_THRESHOLDS 3).

OUTPUT: footprints/fpNN/detection.json; pooled/detection_pooled.json
USAGE:  py 11_detection_rate.py --site bartleson
"""
import argparse
import csv
import json
import math

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site  # noqa: E402

FOOTPRINT_R, PT_RADIUS, PT_MIN, TOP_MIN_H = 12.5, 1.5, 50, 2.0


def surveyed_trees(site, frame):
    """All surveyed trees with a position (label, footprint, x, y), heights not required."""
    if site != "bartleson":
        return sc.field_trees(site, frame)
    dx, dy = (sc.ARROW_TO_NAD83_E, sc.ARROW_TO_NAD83_N) if frame == "nad83" else (0.0, 0.0)
    hfile = {t["label"]: t for t in sc.field_trees(site, frame)}   # fallback position (already shifted)
    out = []
    for r in csv.DictReader(open(sc.KARA_REPO / "data" / "clipped_ground_trees_br.csv", encoding="utf-8-sig")):
        lab = r["Tree_Label"].strip()
        if lab in sc.NON_TREE_LABELS:
            continue
        if r["esrignss_latitude"]:
            x, y = sc.project(site, float(r["esrignss_latitude"]), float(r["esrignss_longitude"])); x, y = x + dx, y + dy
        elif lab in hfile:                     # 9.12, 9.14: no lat/lon in the export, position in the height file
            x, y = hfile[lab]["x"], hfile[lab]["y"]
        else:
            continue
        out.append(dict(label=lab, footprint=lab.split(".")[0], x=x, y=y))
    return out


def det_class(rate):
    return "PASS" if rate >= 0.90 else ("MARGINAL" if rate >= 0.70 else "FAIL")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); cap = sc.site_value(a.site, "match_cap_m"); pilot = set(sc.site_value(a.site, "pilot_footprints"))
    field = surveyed_trees(a.site, a.field_frame); res = []
    for name, fp, label, las, has_field, _ in run_site.walks(a.site):
        if not has_field:
            continue
        fd = D["analysis"] / "footprints" / sc.fp_dir_name(fp); cx, cy = sc.gedi_centre(a.site, fp)
        trees = [t for t in field if t["footprint"] == str(fp) and np.isfinite(t["x"])]
        fxy = [(t["x"], t["y"]) for t in trees]
        r = dict(footprint=fp, walk=name, pilot=fp in pilot, n_field=len(trees))
        for s in ("drone", "ouster"):
            tops = [q for q in csv.DictReader(open(fd / f"crowns_{s}.csv")) if float(q["height_m"]) > TOP_MIN_H]
            txy = [(float(q["top_x"]), float(q["top_y"])) for q in tops]
            pairs = sc.match_one_to_one(fxy, txy, cap); matched = {j for _, j, _ in pairs}
            in_fp = [j for j, (x, y) in enumerate(txy) if math.hypot(x - cx, y - cy) <= FOOTPRINT_R]
            r[s] = dict(detected=len(pairs), rate=len(pairs) / len(trees) if trees else float("nan"),
                        median_match_m=float(np.median([d for *_, d in pairs])) if pairs else float("nan"),
                        tops_in_footprint=len(in_fp), unmatched_tops_in_footprint=sum(j not in matched for j in in_fp),
                        missed=[trees[i]["label"] for i in range(len(trees)) if i not in {p[0] for p in pairs}])
        P = np.load(D["walks"] / name / "ouster_normalized.npz"); X, Y = P["X"], P["Y"]
        near = np.hypot(X - cx, Y - cy) <= FOOTPRINT_R + 3; X, Y = X[near], Y[near]
        seen = [int((np.hypot(X - x, Y - y) <= PT_RADIUS).sum()) >= PT_MIN for x, y in fxy]
        r["ouster_points"] = dict(observed=int(sum(seen)), rate=sum(seen) / len(seen) if seen else float("nan"))
        (fd / "detection.json").write_text(json.dumps(r, indent=2)); res.append(r)
        print(f"fp{fp:>3s} field {len(trees):2d}  drone {r['drone']['detected']:2d} ({r['drone']['rate']:.0%})  "
              f"ouster {r['ouster']['detected']:2d} ({r['ouster']['rate']:.0%})  ouster pts {r['ouster_points']['rate']:.0%}  "
              f"unmatched tops D {r['drone']['unmatched_tops_in_footprint']} O {r['ouster']['unmatched_tops_in_footprint']}"
              + ("  (pilot)" if r["pilot"] else ""))
    conf = [r for r in res if not r["pilot"]]; nf = sum(r["n_field"] for r in conf)
    pooled = dict(site=a.site, n_footprints=len(conf), n_field_trees=nf, cap_m=cap)
    for s in ("drone", "ouster"):
        n = sum(r[s]["detected"] for r in conf); rates = [r[s]["rate"] for r in conf]
        pooled[s] = dict(detected=n, rate=n / nf, cls=det_class(n / nf), min_footprint_rate=min(rates),
                         unmatched_tops_in_footprints=sum(r[s]["unmatched_tops_in_footprint"] for r in conf),
                         missed={r["footprint"]: r[s]["missed"] for r in conf if r[s]["missed"]})
    n = sum(r["ouster_points"]["observed"] for r in conf)
    pooled["ouster_points"] = dict(observed=n, rate=n / nf, cls=det_class(n / nf))
    (D["pooled"] / "detection_pooled.json").write_text(json.dumps(pooled, indent=2))
    print(json.dumps(pooled, indent=1))


if __name__ == "__main__":
    main()
