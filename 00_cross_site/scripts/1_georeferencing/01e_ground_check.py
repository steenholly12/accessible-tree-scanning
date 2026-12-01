"""Step 1e - Check a placed walk's ground against the drone DTM (leveling + ground filter, independent of the canopy fit).

WHY: 01b places a walk by matching CANOPY heights, and normalizes the Ouster heights on its own ground (2nd
percentile per 1 m cell, 01.ouster_ground_normalize). If the leveling left a tilt, or the ground filter caught
below-ground noise or low shrubs, every Ouster height is off by that much, and the canopy fit would not show it.
The drone DTM is independent (different sensor, flight, ground filter), so the two ground surfaces should differ
only by a constant (the SLAM cloud has an arbitrary vertical origin). Added for the Arboretum (s13 2026-10-30):
sloped ground under tall, dense canopy is where a 1 m percentile ground is most likely to fail.

WHAT IT DOES
 1. Rebuilds the walk exactly as 01b did (same LAS, same --level RANSAC, same 20 m radius, same ground grid) and
    moves each 1 m ground cell to EPSG:32610 with the transform in registration.json.
 2. Samples the drone DTM (1 m) at each cell centre within --check-radius of the plot centre.
 3. Removes the median difference (vertical datum), then reports: residual median absolute deviation (MAD),
    the 95th percentile of |residual|, and the plane fitted to the residuals (leftover tilt, deg).

PASS rule (set before running, from the instrument): leftover tilt <= 0.5 deg and residual MAD <= 0.15 m. 0.15 m is
the 0.10-0.12 m Ouster ground-layer thickness measured at Bartleson (s13 2026-10-21) plus the drone's own ground
noise; 0.5 deg is ~0.1 m of height over a 12.5 m footprint radius. The result says how much of an Ouster height
error could come from the ground, before any tree is compared.

USAGE
  py 01e_ground_check.py --site arboretum --walk ../../../03_arboretum/results/1_georeferencing/walks/O01_fp01
"""
import argparse
import csv
import importlib
import json
import math
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

step1 = importlib.import_module("01_ouster_drone_registration")
step1b = importlib.import_module("01b_register_slam_to_drone")

MAX_TILT_DEG, MAX_MAD_M = 0.5, 0.15


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--walk", required=True, help="walk folder written by 01b (holds registration.json)")
    ap.add_argument("--radius", type=float, default=20.0, help="same as 01b --radius")
    ap.add_argument("--check-radius", type=float, default=12.5, help="compare cells within this of the plot centre (m)")
    sc.add_site_arg(ap)
    a = ap.parse_args(); walk = Path(a.walk)
    reg = json.loads((walk / "registration.json").read_text())

    xyz = sc.read_las_xyz(reg["las"])
    if reg["leveled_here"]:
        xyz, _ = step1b.level_ransac(xyz)
    m0 = np.array(reg["local_origin_xy"])
    if reg.get("level_to_dtm"):                     # 01b --level-to-dtm rotation, same centre
        ctr = np.array([m0[0], m0[1], reg["dtm_level_centre_z"]])
        xyz = (xyz - ctr) @ np.array(reg["dtm_level_rotation"]).T + ctr
    P = xyz[np.hypot(xyz[:, 0] - m0[0], xyz[:, 1] - m0[1]) < a.radius]
    _, G = step1.ouster_ground_normalize(P[:, 0], P[:, 1], P[:, 2])
    gi, gj = np.mgrid[0:G.shape[0], 0:G.shape[1]]
    lx = P[:, 0].min() + (gi + 0.5) - m0[0]; ly = P[:, 1].min() + (gj + 0.5) - m0[1]   # 1 m cell centres, local
    t = math.radians(reg["heading_deg"])
    X = reg["origin_east"] + lx * math.cos(t) - ly * math.sin(t)
    Y = reg["origin_north"] + lx * math.sin(t) + ly * math.cos(t)

    with open(sc.site_value(a.site, "crosswalk")) as f:
        fc = next((float(r["centroid_x_epsg6423"]), float(r["centroid_y_epsg6423"]))
                  for r in csv.DictReader(f) if r["field_footprint"] == reg["footprint"])
    dtm = sc.Raster(str(sc.site_value(a.site, "dtm")))
    r, c = dtm.rowcol(X, Y); r = np.floor(r).astype(int); c = np.floor(c).astype(int)
    inside = (r >= 0) & (c >= 0) & (r < dtm.a.shape[0]) & (c < dtm.a.shape[1])
    D = np.full(G.shape, np.nan); D[inside] = dtm.a[r[inside], c[inside]]
    m = np.isfinite(G) & np.isfinite(D) & (np.hypot(X - fc[0], Y - fc[1]) <= a.check_radius)
    d = G[m] - D[m]; offset = float(np.median(d)); res = d - offset
    A = np.c_[X[m] - fc[0], Y[m] - fc[1], np.ones(m.sum())]
    coef, *_ = np.linalg.lstsq(A, res, rcond=None)
    tilt = math.degrees(math.atan(math.hypot(coef[0], coef[1])))
    mad = float(np.median(np.abs(res - np.median(res))))
    out = dict(walk=walk.name, footprint=reg["footprint"], n_cells=int(m.sum()), vertical_offset_m=offset,
               residual_mad_m=mad, residual_p95_abs_m=float(np.percentile(np.abs(res), 95)),
               residual_median_m=float(np.median(res)), leftover_tilt_deg=tilt,
               tilt_direction_deg=float(math.degrees(math.atan2(coef[1], coef[0]))),
               drone_relief_m=float(np.ptp(D[m])), rule=f"tilt <= {MAX_TILT_DEG} deg and MAD <= {MAX_MAD_M} m",
               passed=bool(tilt <= MAX_TILT_DEG and mad <= MAX_MAD_M))
    (walk / "ground_check.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
