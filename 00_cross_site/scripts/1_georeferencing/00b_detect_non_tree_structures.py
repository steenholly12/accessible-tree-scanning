"""Step 0b - Find drone detections that are structures, not trees (Bartleson), and write the removal list.

WHY (PREREGISTRATION.md s13, 2026-10-20): the orchard has wind machines (frost-protection fan towers).
The drone segmentation detects them as ~13 m "trees", and with correct positions they get matched to
neighbouring lemons (tree 8.2) or picked up by the height search circle (tree 8.3). This is a
sensor-side cleanup: no field tree is ever dropped.

DEFINITION OF A TREE (Bartleson) - all three tests must be met for a detection to be called a
NON-TREE STRUCTURE; everything else is a tree:
 1. TALLER THAN THE ORCHARD: drone top > 2 x the tallest field-measured lemon (3.90 m -> 7.8 m).
    At or below orchard height every detection is treated as a tree: the orchard is all trees, and
    lidar shape cannot separate a low structure from a lemon crown.
 2. POLE PROFILE in the drone point cloud: between 5 m and 70% of the top height (above every lemon,
    below any rotor/crown top), 90% of returns lie within 1.0 m of the object's vertical axis. A tree
    that tall carries foliage metres wide at those heights (positive control: every tall real tree
    at Bartleson - see pole_test_control in the output); a lattice tower or pole is < 0.5 m.
 3. CONFIRMED by field evidence (field record, photo, or the author's site knowledge), listed in
    CONFIRMED below with its source. Tests 1-2 only flag candidates; nothing is removed unconfirmed.

WHAT IS REMOVED for a confirmed structure: drone and Ouster points, and CHM cells, that are higher
than 4.5 m (above the lemon canopy: 99th percentile drone detection height 4.43 m) within
radius_m of the axis (99th percentile radial spread of its returns above 4.5 m, + 0.5 m buffer).
Lemon canopy beneath is kept. The detection itself is removed from the segmented-treetop list.

OUTPUT: results/bartleson/1_georeferencing/non_tree_structures.csv (read by slo_common.non_tree_structures()).

USAGE
  py 00b_detect_non_tree_structures.py --clips "<DRONE_DATA>/exports/footprint_clips"
"""
import argparse
import csv
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

TALL_FACTOR = 2.0
POLE_SPREAD_MAX_M = 1.0
SEARCH_R_M = 4.0
BUFFER_M = 0.5
# Per site (slo_common.SITES): structure_canopy_top_m, and structure_confirmed = field evidence per confirmed
# structure (Kara's Dalponte detection id -> source).


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clips", help="folder with the drone footprint clips (default: the site's drone_clips)")
    sc.add_site_arg(ap)
    a = ap.parse_args(); a.clips = a.clips or sc.site_value(a.site, "drone_clips")
    CANOPY_TOP_M = sc.site_value(a.site, "structure_canopy_top_m"); CONFIRMED = sc.SITES[a.site]["structure_confirmed"]
    OUT = sc.site_dirs(a.site)["structures"]; OUT.parent.mkdir(parents=True, exist_ok=True)

    tallest_lemon = float(np.nanmax([t["h_field"] for t in sc.field_trees(a.site)]))
    h_min = TALL_FACTOR * tallest_lemon
    with open(Path(a.clips) / "clip_log.csv") as f:
        clips = [(int(r["field_footprint"]), float(r["centre_x"]), float(r["centre_y"]), float(r["radius_m"]),
                  Path(a.clips) / r["file"]) for r in csv.DictReader(f) if r["file"]]
    with open(sc.site_value(a.site, "kara_treetops"), encoding="utf-8-sig") as f:
        tall = [r for r in csv.DictReader(f) if float(r["height_m"]) > h_min]
    dtm = sc.Raster(sc.site_value(a.site, "dtm"))

    rows, cache = [], {}
    for r in tall:
        x, y = float(r["x"]), float(r["y"])
        clip = next((c for c in clips if np.hypot(x - c[1], y - c[2]) <= c[3] - SEARCH_R_M), None)
        if clip is None:
            continue                         # outside every footprint clip: cannot affect the analysis
        if clip[0] not in cache:
            P = sc.read_las_xyz(clip[4]); rr, cc = dtm.rowcol(P[:, 0], P[:, 1])
            cache[clip[0]] = (P, P[:, 2] - dtm.a[rr.astype(int), cc.astype(int)])
        P, H = cache[clip[0]]
        near = np.hypot(P[:, 0] - x, P[:, 1] - y) <= SEARCH_R_M
        top = float(np.percentile(H[near & (H > CANOPY_TOP_M)], 99.5))
        mid = near & (H > 5.0) & (H < 0.7 * top)
        ax, ay = float(np.median(P[mid, 0])), float(np.median(P[mid, 1]))
        spread_mid = float(np.percentile(np.hypot(P[mid, 0] - ax, P[mid, 1] - ay), 90))
        above = near & (H > CANOPY_TOP_M)
        radius = float(np.percentile(np.hypot(P[above, 0] - ax, P[above, 1] - ay), 99)) + BUFFER_M
        pole = spread_mid <= POLE_SPREAD_MAX_M
        conf = CONFIRMED.get(r["treeID"], "")
        rows.append(dict(detection_id=r["treeID"], clip_footprint=clip[0], axis_x=round(ax, 2), axis_y=round(ay, 2),
                         top_m=round(top, 2), tall_threshold_m=round(h_min, 2), mid_slice_points=int(mid.sum()),
                         spread90_mid_m=round(spread_mid, 2), pole_profile=pole, radius_m=round(radius, 2),
                         min_height_m=CANOPY_TOP_M, confirmed=bool(conf), evidence=conf or "UNCONFIRMED - ask the author",
                         applied=bool(pole and conf)))
    if not rows and not OUT.exists():  # 2026-11-10: no decided list to protect (Arboretum) -> zero candidates is a result
        with open(OUT, "w", newline="") as f:
            csv.writer(f).writerow(["detection_id", "clip_footprint", "axis_x", "axis_y", "top_m", "tall_threshold_m",
                                    "mid_slice_points", "spread90_mid_m", "pole_profile", "radius_m", "min_height_m",
                                    "confirmed", "evidence", "applied"])
        print(f"No candidates above {h_min:.1f} m; wrote an empty {OUT.name} (nothing removed).")
        return
    if not rows:   # 2026-10-21: Kara's rerun capped her treetops at 7 m; never overwrite the decided list with nothing
        raise SystemExit(f"No tall treetops (> {h_min:.1f} m) in {sc.site_value(a.site, 'kara_treetops')}; "
                         f"kept the existing {OUT.name}. Check the upstream treetop file before re-detecting.")
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for q in rows:
        print({k: q[k] for k in ("detection_id", "clip_footprint", "top_m", "spread90_mid_m", "pole_profile", "radius_m", "confirmed", "applied")})


if __name__ == "__main__":
    main()
