"""Arboretum prep - drone treetops and crowns with the chosen segmentation (setting C), in Kara's table format.

WHY: at Bartleson the drone height arm (02), the structure check (00b) and the crown port check (04) read Kara
Davis's lidR treetops (outputs/Bartleson Tree Segmentation/dalponte_0.5m/tree_heights.csv). No such run exists
for the Arboretum, so this script makes the equivalent table with our 04 port (validated against Kara's crowns at
Bartleson) and the Arboretum settings logged in PREREGISTRATION s13 on 2026-10-22 (setting C: window 6.55 m,
crown cap 15.4 m; slo_common.SITES['arboretum']['seg']). Drone CHM only; no Ouster data, no field trees.

Columns as Kara's file: treeID, x, y (treetop cell centre, site CRS), height_m (smoothed treetop height, as in her
notebook), crown_area_m2, crown_diam_m (equivalent-area diameter), flag ("ok").

OUTPUT: 03_arboretum/results/0_prep/drone_treetops_C.csv (= SITES['arboretum']['kara_treetops'])
USAGE:  py arboretum_drone_treetops.py
"""
import csv
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("crown04", HERE.parent / "2_analysis" / "04_crown_agreement.py")
C4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(C4)
SITE = "arboretum"


def main():
    seg = C4.apply_site_segmentation(SITE)
    R = sc.chm_050_raster(SITE); res = R.dx
    sm, tops, cr = C4.segment(R.a, res)
    area = np.bincount(cr.ravel(), minlength=len(tops) + 1) * res * res
    out = Path(sc.SITES[SITE]["kara_treetops"]); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["treeID", "x", "y", "height_m", "crown_area_m2", "crown_diam_m", "flag"])
        for k, (r, c) in enumerate(tops, 1):
            a = float(area[k])
            w.writerow([k, f"{R.x0 + (c + 0.5) * res:.2f}", f"{R.y0 - (r + 0.5) * res:.2f}", f"{sm[r, c]:.3f}",
                        f"{a:.2f}", f"{2 * math.sqrt(a / math.pi):.3f}", "ok"])
    meta = dict(site=SITE, settings=seg, grid_m=res, chm=str(Path(sc.SITES[SITE]["chm_025"]).name) + " aggregated by max to 0.5 m",
                n_treetops=len(tops), crown_diam_median_m=float(np.median(2 * np.sqrt(area[1:] / math.pi))),
                treetop_height_range_m=[float(sm[r, c]) for r, c in (min(tops, key=lambda t: sm[t]), max(tops, key=lambda t: sm[t]))])
    out.with_suffix(".json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1)); print("wrote", out)


if __name__ == "__main__":
    main()
