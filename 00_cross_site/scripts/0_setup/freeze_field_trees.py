"""Freeze the Bartleson field-tree list inside this repo (PREREGISTRATION 12.1; s13 2026-10-21).

WHY: the field trees were read live from Kara Davis's `ground_height_comparison.csv`, an output of her Dalponte
notebook. She re-ran it on 2026-10-21 (14:24) and the new file keeps only the 120 trees her segmentation matched inside
the 25 m GEDI circles (it had 204). Nothing in it was wrong, but our inputs moved without warning: rerunning 02 would
have shrunk the pooled height set from 147 to ~105 trees. The field list is field data, so it should not depend on a
segmentation run at all. This script rebuilds the 2026-10-20 list from sources that don't move, and every script
reads the frozen copy from now on.

SOURCES (per tree)
  label, footprint, field height  - our 2026-10-20 run (results/bartleson/2_analysis/all_trees/height_per_tree.csv,
                                    204 trees), which read the then-current Kara file
  DBH (tape, 10 cm)               - our 2026-10-20 06 outputs (footprints/*/dbh_per_tree.csv), else Kara's current file
  position (as logged, EPSG:6423) - the raw Field Maps export data/br_ground_trees.csv (Arrow lat/lon; agrees with Kara's
                                    positions to <= 5 mm on all 110 shared trees); else Kara's current file. The raw
                                    export lost the "x.10" rows (spreadsheet "3.10" -> 3.1); "x.1" rows were checked to be x.1.
  in_gedi_circle                  - our own test: <= 12.5 m from the footprint's GEDI centre (for detection, 11)
Checks: field heights equal Kara's current file on every shared tree; positions agree <= 0.01 m.

OUTPUT: results/0_setup/field_trees_bartleson_frozen.csv
USAGE:  py freeze_field_trees.py
"""
import csv
import math

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

OUT = sc.SETUP_RESULTS / "field_trees_bartleson_frozen.csv"


def main():
    heights = {r["label"]: r for r in csv.DictReader(open(sc.BART_ANALYSIS / "all_trees" / "height_per_tree.csv"))}
    dbh = {}
    for f in (sc.BART_ANALYSIS / "footprints").glob("fp*/dbh_per_tree.csv"):
        for r in csv.DictReader(open(f)):
            dbh[r["label"]] = float(r["dbh_tape_cm"])
    raw = {r["Tree_Label"].strip(): r for r in csv.DictReader(open(sc.KARA_REPO / "data" / "br_ground_trees.csv", encoding="latin-1"))}
    kara = {t["label"]: t for t in sc.bartleson_field_trees("as_logged", source="kara_live")}
    rows, pos_check, h_check = [], [], []
    for lab, h in heights.items():
        if lab in raw and raw[lab]["Latitude"].strip():
            x, y = sc.ll2ca5(float(raw[lab]["Latitude"]), float(raw[lab]["Longitude"])); src = "raw Field Maps export"
            if lab in kara:
                pos_check.append(math.hypot(x - kara[lab]["x"], y - kara[lab]["y"]))
        elif lab in kara:
            x, y = kara[lab]["x"], kara[lab]["y"]; src = "Kara ground_height_comparison (2026-10-21)"
        else:
            x = y = float("nan"); src = "none"
        if lab in kara:
            h_check.append(abs(float(h["h_field"]) - kara[lab]["h_field"]))
        d = dbh.get(lab, kara[lab]["dbh_cm"] if lab in kara else float("nan"))
        try:
            cx, cy = sc.gedi_centre("bartleson", h["footprint"])
            inside = math.hypot(x + sc.ARROW_TO_NAD83_E - cx, y + sc.ARROW_TO_NAD83_N - cy) <= 12.5
        except Exception:
            inside = False
        rows.append(dict(label=lab, footprint=h["footprint"], h_field=h["h_field"], dbh_cm=d,
                         h_drone_seg_20261020=h["h_drone_seg"], x_as_logged=x, y_as_logged=y, position_source=src,
                         in_gedi_circle=inside))
    pos_check, h_check = np.array(pos_check), np.array(h_check)
    assert h_check.max() < 1e-6, "field heights differ from Kara's current file"
    assert pos_check.max() < 0.01, "positions differ from Kara's current file"
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    n_pos = sum(math.isfinite(r["x_as_logged"]) for r in rows)
    print(f"{len(rows)} trees, {n_pos} with positions ({sum(r['position_source'].startswith('raw') for r in rows)} raw, "
          f"{sum(r['position_source'].startswith('Kara') for r in rows)} Kara); no position: "
          f"{[r['label'] for r in rows if not math.isfinite(r['x_as_logged'])]}")
    print(f"checks: heights equal on {len(h_check)} shared trees; positions max {pos_check.max() * 1000:.1f} mm on {len(pos_check)}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
