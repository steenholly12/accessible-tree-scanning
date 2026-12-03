"""Check the exported Arboretum point clouds against the published results (reads the LAS files back from disk).

For each plot, from the exported files, with the analysis scripts' own definitions:
    canopy cover  share of 0.25 m columns inside 12.5 m with any return > 1.3 m        (10_canopy_cover.py)
    P98 height    98th percentile of the max height per 0.25 m cell inside 12.5 m       (07_gedi_footprints.py)
and the same numbers as published (footprints/fpNN/canopy_cover.json, gedi/gedi_shots.csv).

    py check_arboretum_pointclouds.py --dir <folder with plotN_*.las>   -> pointcloud_check.md / .json in that folder
"""
import argparse
import csv
import json
import os
import struct
from pathlib import Path

import numpy as np

from export_arboretum_pointclouds import CHECK_R, CUT, DTM, PLOT_WALK, RES, RESULTS, Dtm


def read_las(path):
    h = open(path, "rb").read(227)
    off, = struct.unpack("<I", h[96:100]); rec, = struct.unpack("<H", h[105:107]); n, = struct.unpack("<I", h[107:111])
    scale = np.array(struct.unpack("<3d", h[131:155])); offs = np.array(struct.unpack("<3d", h[155:179]))
    raw = np.fromfile(path, dtype=np.uint8, offset=off).reshape(n, rec)
    return raw[:, :12].copy().view("<i4").reshape(-1, 3) * scale + offs


def cells(X, Y, H, cx, cy):
    n = int(round(2 * CHECK_R / RES))
    c = np.floor((X - (cx - CHECK_R)) / RES).astype(int); r = np.floor(((cy + CHECK_R) - Y) / RES).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < n) & (c < n)
    mx = np.full((n, n), -np.inf); np.maximum.at(mx, (r[ok], c[ok]), H[ok])
    xc = cx - CHECK_R + (np.arange(n) + 0.5) * RES; yc = cy + CHECK_R - (np.arange(n) + 0.5) * RES
    XX, YY = np.meshgrid(xc, yc); inside = np.hypot(XX - cx, YY - cy) <= CHECK_R
    return mx[inside]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); a = ap.parse_args()
    d = Path(a.dir); dtm = Dtm(DTM)
    shots = {r["field_footprint"]: r for r in csv.DictReader(open(RESULTS / "gedi/gedi_shots.csv"))
             if r["primary_set"] == "True" and r["field_footprint"] in PLOT_WALK}
    rows = []
    for fp in sorted(shots, key=int):
        cx, cy = float(shots[fp]["x"]), float(shots[fp]["y"])
        pub = json.loads((RESULTS / f"footprints/fp{int(fp):02d}/canopy_cover.json").read_text())["1.3 m, k>=1 (primary)"]
        row = dict(plot=fp)
        for sensor, key, pub_cov, pub_p98 in (("drone", "drone_lidar", pub["drone"], shots[fp]["drone_p98"]),
                                              ("backpack", "backpack_lidar", pub["ouster"], shots[fp]["ouster_p98"])):
            xyz = read_las(d / f"plot{fp}_{key}.las")
            H = xyz[:, 2] - dtm.at(xyz[:, 0], xyz[:, 1])
            k = np.isfinite(H)
            m = cells(xyz[k, 0], xyz[k, 1], H[k], cx, cy)
            have = np.isfinite(m) & (m > -np.inf)
            cov = float((m[have] > CUT).sum() / m.size)
            p98 = float(np.percentile(np.maximum(m[have], 0), 98))
            row.update({f"{sensor}_points": int(len(xyz)), f"{sensor}_cover": round(cov, 3),
                        f"{sensor}_cover_published": round(pub_cov, 3), f"{sensor}_cover_diff": round(cov - pub_cov, 3),
                        f"{sensor}_p98_m": round(p98, 2), f"{sensor}_p98_published_m": round(float(pub_p98), 2),
                        f"{sensor}_p98_diff_m": round(p98 - float(pub_p98), 2)})
        rows.append(row); print(row)
    (d / "pointcloud_check.json").write_text(json.dumps(rows, indent=2))
    lines = ["| plot | cover drone (published) | cover backpack (published) | P98 drone m (published) | P98 backpack m (published) |",
             "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['plot']} | {r['drone_cover']:.3f} ({r['drone_cover_published']:.3f}) | "
                     f"{r['backpack_cover']:.3f} ({r['backpack_cover_published']:.3f}) | "
                     f"{r['drone_p98_m']:.2f} ({r['drone_p98_published_m']:.2f}) | "
                     f"{r['backpack_p98_m']:.2f} ({r['backpack_p98_published_m']:.2f}) |")
    (d / "pointcloud_check.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
