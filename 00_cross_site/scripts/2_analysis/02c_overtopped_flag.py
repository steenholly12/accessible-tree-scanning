"""Step 2c - Flag field trees that are overtopped by a neighbour's crown (s13 2026-11-10, author option A; post hoc).

WHY: the Arboretum audit (11/10) found that all 10 largest height errors are small understory trees: the lidar height
("highest point within the height radius of the trunk", 4.1) is the crown of a taller neighbour above them. That is a
tree-matching error, not a sensor error, and both lidars share it. This flags such trees from POSITIONS AND CROWNS
ONLY, never from the tree's own height or error, so the flag cannot select trees by how wrong they are.

RULE (fixed before running)
  The drone crown covering the trunk position (04's drone segmentation, 0.5 m crown-label grid) is a neighbour's if
  its treetop is more than the site height radius from the trunk AND closer to the trunk of a TALLER measured tree
  (field height) than to this one. A trunk under no drone crown is not overtopped.
  Revision 1 (s13 2026-11-10, after seeing the first flags, before any rerun): the first rule also flagged a tree
  whose crown top lay beyond half the crown diameter, and did not require the neighbour to be taller; it flagged
  the tallest tree on site (14.1, a 23.7 m palm with an offset head) and a 15.3 m cedar beside shorter ones.
  Comparing field heights selects on the reference value, not on the tree's error.
  The pooled height result keeps the registered all-trees numbers; "excluding_overtopped" is reported beside it.

OUTPUT: footprints/fpNN/overtopped.csv
USAGE:  py 02c_overtopped_flag.py --site arboretum      (after 04_crown_agreement has run for every footprint)
"""
import argparse
import csv
import os  # noqa: E402
import sys  # noqa: E402

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site as rs  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); R = sc.site_value(a.site, "height_radius_m")
    trees = [t for t in sc.field_trees(a.site, a.field_frame) if np.isfinite(t["x"])]
    total = flagged = 0
    for name, fp, _, _, has_field, _ in rs.walks(a.site):
        if not has_field:
            continue
        fd = D["analysis"] / "footprints" / sc.fp_dir_name(fp)
        lab, crowns = fd / "crown_labels.npz", fd / "crowns_drone.csv"
        if not (lab.exists() and crowns.exists()):
            print(f"fp{fp}: no 04 output, skipped"); continue
        L = np.load(lab); G, x0, y0, res = L["crowns_drone"], float(L["wx0"]), float(L["wy0"]), float(L["res"])
        C = {int(r["crown_id"]): r for r in csv.DictReader(open(crowns))}
        mine = [t for t in trees if t["footprint"] == fp]
        rows = []
        for t in mine:
            r_, c_ = int((y0 - t["y"]) // res), int((t["x"] - x0) // res)
            cid = int(G[r_, c_]) if 0 <= r_ < G.shape[0] and 0 <= c_ < G.shape[1] else 0
            row = dict(label=t["label"], footprint=fp, crown_id=cid, top_dist_m="", crown_eq_diam_m="",
                       nearest_taller_tree_to_top_m="", overtopped=False, reason="no drone crown at trunk")
            if cid in C:
                tx, ty = float(C[cid]["top_x"]), float(C[cid]["top_y"]); eq = float(C[cid]["eq_diam_m"])
                d = float(np.hypot(tx - t["x"], ty - t["y"]))
                taller = [o for o in trees if o["label"] != t["label"] and np.isfinite(o["h_field"])
                          and np.isfinite(t["h_field"]) and o["h_field"] > t["h_field"]]
                other = min((np.hypot(tx - o["x"], ty - o["y"]) for o in taller), default=np.inf)
                a_ = other < d
                row.update(top_dist_m=round(d, 2), crown_eq_diam_m=round(eq, 2), nearest_taller_tree_to_top_m=round(float(other), 2),
                           overtopped=bool(d > R and a_),
                           reason="own crown (top within radius)" if d <= R else
                                  ("taller neighbour's crown" if a_ else "own crown (offset top)"))
            rows.append(row)
        with open(fd / "overtopped.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["label"]); w.writeheader(); w.writerows(rows)
        n = sum(r["overtopped"] for r in rows); total += len(rows); flagged += n
        print(f"fp{fp}: {n}/{len(rows)} overtopped")
    print(f"{a.site}: {flagged}/{total} field trees overtopped")


if __name__ == "__main__":
    main()
