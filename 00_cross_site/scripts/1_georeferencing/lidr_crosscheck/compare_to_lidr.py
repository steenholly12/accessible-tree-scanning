"""lidR cross-check, part 2: our numpy ground/CHM vs Kara's lidR route on the same leveled walk (run lidr_chm.R first).

WHY: see lidr_chm.R. Reports (1) ground: our 2nd-percentile ground minus the lidR CSF/TIN DTM, (2) canopy cells and
(3) lidR treetops: our max-height raster minus lidR p2r(0) and p2r(0.2). Our ground is the one 01b writes into every
ouster_normalized.npz, so a bias here carries into every Ouster height arm.

USAGE: py compare_to_lidr.py --out ../../../results/bartleson/1_georeferencing/lidr_crosscheck/O01
"""
import argparse
import csv
import importlib
import json
from pathlib import Path

import numpy as np
import tifffile

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import slo_common as sc  # noqa: E402

step1 = importlib.import_module("01_ouster_drone_registration")
INNER_M, TT_R = 19.0, 0.75


def stats(d):
    return dict(n=int(d.size), mean=round(float(d.mean()), 3), median=round(float(np.median(d)), 3),
                rmsd=round(float(np.sqrt((d ** 2).mean())), 3), p5=round(float(np.percentile(d, 5)), 3),
                p95=round(float(np.percentile(d, 95)), 3))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True); a = ap.parse_args(); out = Path(a.out)
    meta = json.loads((out / "lidr_meta.json").read_text())
    st = tifffile.imread(out / "lidr_stack.tif")
    if st.shape[0] == 3:
        st = np.moveaxis(st, 0, -1)
    p2r02, p2r0, dtm = st[..., 0], st[..., 1], st[..., 2]
    xc, yc = meta["centre"]; x0, y1, res, n = meta["x0"], meta["y1"], meta["res"], meta["n"]

    xyz = sc.read_las_xyz(meta["las"])
    k = np.hypot(xyz[:, 0] - xc, xyz[:, 1] - yc) < 20; X, Y, Z = xyz[k].T
    H, G = step1.ouster_ground_normalize(X, Y, Z)
    ok = (H >= 0) & (H <= 8)
    c = ((X[ok] - x0) / res).astype(int); r = ((y1 - Y[ok]) / res).astype(int); v = (c >= 0) & (c < n) & (r >= 0) & (r < n)
    ours = np.full((n, n), -np.inf); np.maximum.at(ours, (r[v], c[v]), H[ok][v]); ours[np.isinf(ours)] = np.nan

    CX, CY = np.meshgrid(x0 + (np.arange(n) + .5) * res, y1 - (np.arange(n) + .5) * res)
    gi = ((CX - X.min()) // 1).astype(int).clip(0, G.shape[0] - 1); gj = ((CY - Y.min()) // 1).astype(int).clip(0, G.shape[1] - 1)
    inside = np.hypot(CX - xc, CY - yc) < INNER_M
    canopy = inside & (p2r0 > 1) & (ours > 1)
    tt = []
    for t in csv.DictReader(open(out / "lidr_treetops.csv")):
        x, y = float(t["x"]), float(t["y"])
        if np.hypot(x - xc, y - yc) <= INNER_M - 1:
            w = np.hypot(CX - x, CY - y) <= TT_R
            tt.append((np.nanmax(ours[w]), np.nanmax(p2r0[w]), np.nanmax(p2r02[w])))
    tt = np.array(tt)
    res_ = dict(las=meta["las"], what="ours minus lidR (positive = our heights higher / our ground higher)",
                ground_ours_minus_csf_tin=stats((G[gi, gj] - dtm)[inside & np.isfinite(dtm)]),
                canopy_cells_vs_p2r0=stats((ours - p2r0)[canopy]), canopy_cells_vs_p2r02=stats((ours - p2r02)[canopy]),
                treetops_vs_p2r0=stats(tt[:, 0] - tt[:, 1]), treetops_vs_p2r02=stats(tt[:, 0] - tt[:, 2]),
                treetop_height_range_m=[round(float(tt[:, 1].min()), 2), round(float(tt[:, 1].max()), 2)])
    (out / "lidr_crosscheck.json").write_text(json.dumps(res_, indent=2))
    print(json.dumps(res_, indent=1))


if __name__ == "__main__":
    main()
