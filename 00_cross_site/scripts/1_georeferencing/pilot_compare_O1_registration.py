"""Pilot check (2026-10-20): does the rigid drone registration (01b) agree with Kara's hand georeferencing of O1?

Kara's O1_georef file is a point-for-point rigid 2D transform of her _leveled file (fitted here by least
squares). 01b was run on the same _leveled file, so the two placements can be compared exactly:
the same points are pushed through both transforms and the displacement is measured over the footprint.

Placements compared (all in EPSG:6423):
  kara_as_georef   - Kara's QGIS transform (UTM 10N) converted to EPSG:6423
  kara_corrected   - the same plus the step-1 shift (pilot_2026-10-19/bartleson_fp09/registration.json)
  rigid_01b        - 01b (rotation + shift search against the drone CHM)

Pass criteria (fixed before running, 2026-10-20): RMS displacement rigid_01b vs kara_corrected <= 0.6 m
and heading difference <= 1 deg; 01b unambiguous (margin >= 0.05 r); 01b canopy r >= kara_corrected.
Canopy r uses the step-1 metric (Pearson r over 0.25 m cells with Ouster height > 1.5 m).
"""
import json
import math
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

D = sc.OUSTER_DATA / "Bartleson" / "Raw_Bartleson_Files_10_13_2026"
LEV = D / "125cm_min_range_O1_good_20261013_1346_16_leveled.las"
GEO = D / "Georeferenced_Footprints_LAS" / "O1_georef_20261013_1346_16.las"
RIGID = sc.BART_PILOTS / "2026-10-20" / "O1_rigid_from_kara_leveled"
STEP1 = sc.BART_PILOTS / "2026-10-19" / "bartleson_fp09" / "registration.json"
CHM = sc.SHAREPOINT / "GitHub_Repository" / "Rasters" / "bart_chm_0.25m_clipped.tif"
FP9 = (1768815.6, 678831.71)


def heading(x0, y0, x1, y1):
    """Rotation (deg, counter-clockwise) of a 2D map, from matched point sets."""
    A = np.c_[x0 - x0.mean(), y0 - y0.mean()]; B = np.c_[x1 - x1.mean(), y1 - y1.mean()]
    return math.degrees(math.atan2((A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]).sum(), (A * B).sum()))


def canopy_r(chm, X, Y, H):
    r, c = chm.rowcol(X, Y); r = r.astype(int); c = c.astype(int)
    ok = (r >= 0) & (c >= 0) & (r < chm.a.shape[0]) & (c < chm.a.shape[1])
    flat = r[ok] * chm.a.shape[1] + c[ok]
    o = np.full(chm.a.size, -np.inf); np.maximum.at(o, flat, H[ok]); cells = np.isfinite(o) & (o > 1.5)
    d = chm.a.ravel()[cells]; m = np.isfinite(d)
    return float(np.corrcoef(d[m], o[cells][m])[0, 1]), int(m.sum())


def main():
    lev = sc.read_las_xyz(LEV)[::20]; geo = sc.read_las_xyz(GEO)[::20]
    Mx = np.c_[lev[:, :2], np.ones(len(lev))]
    cx, *_ = np.linalg.lstsq(Mx, geo[:, 0], rcond=None); cy, *_ = np.linalg.lstsq(Mx, geo[:, 1], rcond=None)
    fit_res = float(np.abs(np.c_[Mx @ cx, Mx @ cy] - geo[:, :2]).max())

    reg = json.loads((RIGID / "registration.json").read_text()); s1 = json.loads(STEP1.read_text())
    P = dict(np.load(RIGID / "ouster_normalized.npz"))           # 01b-placed points (+ height)
    x0, y0 = reg["local_origin_xy"]; h = math.radians(reg["heading_deg"])
    # recover the local coordinates of the 01b points, then push them through Kara's transform
    dx, dy = P["X"] - reg["origin_east"], P["Y"] - reg["origin_north"]
    lx = x0 + dx * math.cos(h) + dy * math.sin(h); ly = y0 - dx * math.sin(h) + dy * math.cos(h)
    kx, ky = sc.utm10_to_ca5(cx[0] * lx + cx[1] * ly + cx[2], cy[0] * lx + cy[1] * ly + cy[2])
    place = dict(kara_as_georef=(kx, ky), kara_corrected=(kx + s1["correction_east_m"], ky + s1["correction_north_m"]),
                 rigid_01b=(P["X"], P["Y"]))

    fp = np.hypot(P["X"] - FP9[0], P["Y"] - FP9[1]) <= 12.5       # footprint area only
    chm = sc.Raster(CHM); out = dict(kara_transform_fit_max_residual_m=fit_res, placements={}, vs_rigid_01b={})
    for k, (X, Y) in place.items():
        r, n = canopy_r(chm, X, Y, P["H"])
        out["placements"][k] = dict(canopy_r=r, canopy_cells=n,
                                    heading_vs_local_deg=heading(lx[::50], ly[::50], X[::50], Y[::50]) % 360)
        if k != "rigid_01b":
            dd = np.hypot(X[fp] - P["X"][fp], Y[fp] - P["Y"][fp])
            out["vs_rigid_01b"][k] = dict(rms_m=float(np.sqrt((dd ** 2).mean())), median_m=float(np.median(dd)),
                                          max_m=float(dd.max()),
                                          mean_shift_east_m=float((X[fp] - P["X"][fp]).mean()),
                                          mean_shift_north_m=float((Y[fp] - P["Y"][fp]).mean()),
                                          heading_diff_deg=(out["placements"][k]["heading_vs_local_deg"] - reg["heading_deg"] + 180) % 360 - 180)
    vc = out["vs_rigid_01b"]["kara_corrected"]
    out["criteria"] = dict(
        rms_vs_kara_corrected_le_0p6m=vc["rms_m"] <= 0.6, heading_diff_le_1deg=abs(vc["heading_diff_deg"]) <= 1.0,
        unambiguous=not reg["ambiguous"],
        canopy_r_ge_kara_corrected=out["placements"]["rigid_01b"]["canopy_r"] >= out["placements"]["kara_corrected"]["canopy_r"])
    out["pass"] = all(out["criteria"].values())
    (RIGID / "compare_to_kara.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
