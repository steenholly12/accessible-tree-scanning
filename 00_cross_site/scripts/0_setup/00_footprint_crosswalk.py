"""Step 0 - Crosswalk between Bartleson field footprint numbers and GEDI shots.

WHY (PREREGISTRATION.md 2.4): field footprints are numbered in the field by
reading order on the Field Maps map (top->bottom, left->right), while GEDI
products and Ouster clip names use GEDI shot labels. Every cross-sensor join
needs one authoritative table. It is built from coordinates, not from names:
each field footprint's tree centroid is matched to the nearest GEDI shot.

Sources searched, in order: GEDI V3 clipped quality shots (Kara's
GEDI_VERSION_3_OUPUTS), then Kara's V2 ArcGIS selection (selected_footprints.gpkg)
for any footprint with no V3 shot within MAX_DIST_M.
Output: the site's crosswalk (slo_common.SITES; Bartleson results/0_setup/footprint_crosswalk.csv).
Field positions default to as_logged, which reproduces the frozen 2026-10-19 Bartleson crosswalk; the
centroids only pick the nearest shot, so the ~2 m datum shift does not change any match there.
USAGE: py 00_footprint_crosswalk.py --site arboretum --field-frame nad83
"""
import argparse
import csv
import json
import sqlite3
from collections import defaultdict

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

MAX_DIST_M = 12.5   # a field footprint centroid must fall inside the 25 m GEDI footprint


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap)
    ap.add_argument("--field-frame", choices=sc.FIELD_FRAMES, default="as_logged")
    a = ap.parse_args()
    fp = defaultdict(list)
    for t in sc.field_trees(a.site, a.field_frame):
        if np.isfinite(t["x"]):
            fp[t["footprint"]].append(t)
    v3 = list(csv.DictReader(open(sc.site_value(a.site, "gedi_shots"), encoding="utf-8-sig")))
    v3 = [dict(version="V3", shot=s["shot_number"], date=s["date"], beam=s["beam"], lat=float(s["lat"]),
               lon=float(s["lon"]), rh98=s["rh98"]) for s in v3]
    v2 = []
    src = sc.SITES[a.site].get("gedi_v2")
    if src and str(src).endswith(".geojson"):      # Arboretum: Kara's V2 test-run shots (the positions the plots were laid out on)
        v2 = [dict(version="V2", shot=f["properties"]["filename"], date=str(f["properties"]["date"])[:10], beam=f["properties"]["beam"],
                   lat=float(f["properties"]["lat"]), lon=float(f["properties"]["lon"]), rh98=f["properties"]["rh98"])
              for f in json.load(open(src, encoding="utf-8"))["features"]]
    elif src:
        con = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
        v2 = [dict(version="V2", shot=f"{r[0]}", date=r[1][:10], beam=r[2], lat=r[3], lon=r[4], rh98=r[5])
              for r in con.execute("select filename, date, beam, lat, lon, rh98 from FindExistingLocationsOutput")]
    rows = []
    for k in sorted(fp, key=sc.fp_key):
        x = float(np.mean([t["x"] for t in fp[k]])); y = float(np.mean([t["y"] for t in fp[k]]))
        best = None
        for pool in (v3, v2):
            if not pool:
                continue
            gx, gy = sc.project(a.site, np.array([s["lat"] for s in pool]), np.array([s["lon"] for s in pool]))
            # (column names say epsg6423 for the frozen Bartleson file; values are in the site's drone frame)
            d = np.hypot(gx - x, gy - y); i = int(d.argmin())
            if d[i] <= MAX_DIST_M:
                best = dict(pool[i], dist=float(d[i])); break
        rows.append(dict(field_footprint=k, n_field_trees=len(fp[k]), centroid_x_epsg6423=round(x, 2),
                         centroid_y_epsg6423=round(y, 2),
                         gedi_version=best["version"] if best else "NONE",
                         gedi_shot_or_granule=best["shot"] if best else "",
                         gedi_date=best["date"] if best else "", gedi_beam=best["beam"] if best else "",
                         gedi_rh98=best["rh98"] if best else "",
                         dist_centroid_to_shot_m=round(best["dist"], 1) if best else ""))
    out = sc.SITES[a.site]["crosswalk"]; out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
