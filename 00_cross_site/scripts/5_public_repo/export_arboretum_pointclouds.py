"""Export per-plot Arboretum point clouds (drone + backpack lidar) for the public repository, and check them.

What it makes, for each analysed Arboretum plot (1, 2, 3, 5, 6): two LAS 1.2 files clipped to a 25 m circle around
the plot centre (the GEDI shot the plot was laid out on), in EPSG:32610 (UTM zone 10N, metres):
    plotN_drone_lidar.las     YellowScan drone lidar, 2025-04-23 flight (all points in the circle, full flight file)
    plotN_backpack_lidar.las  Ouster backpack walk, 2026-10-27, as georeferenced by K. Davis, thinned to one point
                              per 5 cm voxel and shifted vertically onto the drone ground model (arb_dtm1.tif)

How it checks itself (written to pointcloud_check.json / .md): from the exported points it recomputes the two plot
numbers the poster uses, with the same rules as the analysis scripts, and compares them with the published values:
    canopy cover   share of 0.25 m columns inside 12.5 m with a return > 1.3 m (2_analysis/10_canopy_cover.py)
    P98 height     98th percentile of heights above ground inside 12.5 m (2_analysis/07_gedi_footprints.py)
The published values came from the lab computer's inputs (our own walk placement), so small differences are expected;
the check says how small.

Inputs (not in the repository): SLO_SHAREPOINT = the lab's shared library.
    py export_arboretum_pointclouds.py --out <folder>
"""
import argparse
import csv
import json
import os
import struct
from pathlib import Path

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parents[3]
SHARE = Path(os.environ.get("SLO_SHAREPOINT", ROOT / "external_data" / "shared_library"))
DRONE = SHARE / "Arboretum/25-04-23_Arboretum.las"   # the full flight; the ArcPro "Extract LAS" copy stops at
                                                     # z = 125.2 m and cuts the tallest crowns (found 2026-12-03)
WALKS = SHARE / "Arboretum/Arb Ouster Files"
DTM = SHARE / "GitHub_Repository/Rasters/Arb Drone LiDAR Rasters/arb_dtm1.tif"
RESULTS = ROOT / "03_arboretum/results/2_analysis"
PLOT_WALK = {"1": "O1", "2": "O2", "3": "O3", "5": "O6", "6": "O5"}     # ouster_inventory.csv
CLIP_R, CHECK_R, RES, CUT, VOXEL = 25.0, 12.5, 0.25, 1.3, 0.05


def las_header(path):
    h = open(path, "rb").read(375)
    off, = struct.unpack("<I", h[96:100]); rec, = struct.unpack("<H", h[105:107])
    n = struct.unpack("<Q", h[247:255])[0] if h[25] >= 4 else struct.unpack("<I", h[107:111])[0]
    scale = np.array(struct.unpack("<3d", h[131:155])); offs = np.array(struct.unpack("<3d", h[155:179]))
    return off, rec, n, scale, offs


def read_within(path, centres, r, chunk=5_000_000):
    """XYZ of points within r of any centre (chunked memmap; LAS 1.2-1.4, any point format)."""
    off, rec, n, scale, offs = las_header(path)
    raw = np.memmap(path, dtype=np.uint8, mode="r", offset=off, shape=(n, rec))
    out = {k: [] for k in centres}
    for i in range(0, n, chunk):
        xyz = raw[i:i + chunk, :12].copy().view("<i4").reshape(-1, 3) * scale + offs
        for k, (cx, cy) in centres.items():
            m = (xyz[:, 0] - cx) ** 2 + (xyz[:, 1] - cy) ** 2 <= r * r
            if m.any():
                out[k].append(xyz[m])
    return {k: (np.vstack(v) if v else np.zeros((0, 3))) for k, v in out.items()}


class Dtm:
    def __init__(self, path):
        with tifffile.TiffFile(path) as t:
            pg = t.pages[0]; self.a = pg.asarray().astype(float)
            tags = {k.name: k.value for k in pg.tags.values()}
        sx, sy = tags["ModelPixelScaleTag"][:2]; tp = tags["ModelTiepointTag"]
        self.x0, self.y0, self.dx, self.dy = tp[3] - tp[0] * sx, tp[4] + tp[1] * sy, sx, sy
        nod = tags.get("GDAL_NODATA")
        if nod is not None:
            self.a[self.a == float(str(nod).strip("\x00"))] = np.nan

    def at(self, x, y):
        r = ((self.y0 - y) / self.dy).astype(int); c = ((x - self.x0) / self.dx).astype(int)
        ok = (r >= 0) & (c >= 0) & (r < self.a.shape[0]) & (c < self.a.shape[1])
        z = np.full(len(x), np.nan); z[ok] = self.a[r[ok], c[ok]]
        return z


def walk_ground_offset(xyz, dtm, cell=1.0):
    """Vertical shift that puts the walk's ground (lowest point per 1 m cell) on the drone DTM (median over cells)."""
    ij = np.floor(xyz[:, :2] / cell).astype(np.int64)
    key = ij[:, 0] * 10_000_000 + ij[:, 1]
    order = np.lexsort((xyz[:, 2], key)); k = key[order]
    first = np.r_[True, k[1:] != k[:-1]]
    low = xyz[order][first]
    d = dtm.at(low[:, 0], low[:, 1]) - low[:, 2]
    return float(np.nanmedian(d)), int(np.isfinite(d).sum())


def voxel_thin(xyz, v):
    key = np.floor(xyz / v).astype(np.int64)
    _, idx = np.unique(key, axis=0, return_index=True)
    return xyz[np.sort(idx)]


def cover(X, Y, H, cx, cy):
    n = int(round(2 * CHECK_R / RES))
    c = np.floor((X - (cx - CHECK_R)) / RES).astype(int); r = np.floor(((cy + CHECK_R) - Y) / RES).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < n) & (c < n) & (H > CUT)
    cnt = np.zeros((n, n)); np.add.at(cnt, (r[ok], c[ok]), 1)
    xc = cx - CHECK_R + (np.arange(n) + 0.5) * RES; yc = cy + CHECK_R - (np.arange(n) + 0.5) * RES
    XX, YY = np.meshgrid(xc, yc)
    return float((cnt[np.hypot(XX - cx, YY - cy) <= CHECK_R] >= 1).mean())


def write_las(path, xyz, source_id):
    """Minimal LAS 1.2, point format 0, 1 mm scale."""
    scale = np.array([0.001, 0.001, 0.001]); offs = np.floor(xyz.min(axis=0))
    q = np.round((xyz - offs) / scale).astype("<i4")
    rec = np.zeros(len(xyz), dtype=[("x", "<i4"), ("y", "<i4"), ("z", "<i4"), ("i", "<u2"), ("b", "u1"), ("c", "u1"),
                                    ("a", "i1"), ("u", "u1"), ("p", "<u2")])
    rec["x"], rec["y"], rec["z"] = q[:, 0], q[:, 1], q[:, 2]; rec["b"] = 0b00001001; rec["p"] = source_id
    hdr = bytearray(227)
    hdr[0:4] = b"LASF"; hdr[24], hdr[25] = 1, 2
    hdr[26:58] = b"accessible-tree-scanning".ljust(32, b"\0"); hdr[58:90] = b"export_arboretum_pointclouds.py".ljust(32, b"\0")
    struct.pack_into("<HHHIIBHI", hdr, 90, 336, 2026, 227, 227, 0, 0, 20, len(xyz))
    struct.pack_into("<5I", hdr, 111, len(xyz), 0, 0, 0, 0)
    struct.pack_into("<3d3d", hdr, 131, *scale, *offs)
    mx, mn = xyz.max(axis=0), xyz.min(axis=0)
    struct.pack_into("<6d", hdr, 179, mx[0], mn[0], mx[1], mn[1], mx[2], mn[2])
    with open(path, "wb") as f:
        f.write(hdr); f.write(rec.tobytes())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    ap.add_argument("--drone", default=str(DRONE), help="local copy of the full drone LAS"); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    shots = {r["field_footprint"]: r for r in csv.DictReader(open(RESULTS / "gedi/gedi_shots.csv"))
             if r["primary_set"] == "True" and r["field_footprint"] in PLOT_WALK}
    centres = {fp: (float(r["x"]), float(r["y"])) for fp, r in shots.items()}
    dtm = Dtm(DTM)
    print("reading drone cloud ...")
    drone = read_within(Path(a.drone), centres, CLIP_R)
    rows = []
    for fp in sorted(centres, key=int):
        cx, cy = centres[fp]
        d = drone[fp]
        walk = next(WALKS.glob(f"drone_georef_{PLOT_WALK[fp]}_*leveled.las"))
        print(f"plot {fp}: reading {walk.name} ...")
        w = read_within(walk, {fp: (cx, cy)}, CLIP_R)[fp]
        dz, ncell = walk_ground_offset(w, dtm)
        w = w + np.array([0, 0, dz])
        w_thin = voxel_thin(w, VOXEL)
        Hd = d[:, 2] - dtm.at(d[:, 0], d[:, 1]); Hw = w_thin[:, 2] - dtm.at(w_thin[:, 0], w_thin[:, 1])
        kd = np.isfinite(Hd) & (np.hypot(d[:, 0] - cx, d[:, 1] - cy) <= CHECK_R)
        kw = np.isfinite(Hw) & (np.hypot(w_thin[:, 0] - cx, w_thin[:, 1] - cy) <= CHECK_R)
        pub = json.loads((RESULTS / f"footprints/fp{int(fp):02d}/canopy_cover.json").read_text())["1.3 m, k>=1 (primary)"]
        r = dict(plot=fp, walk=PLOT_WALK[fp], centre_east=cx, centre_north=cy,
                 drone_points=len(d), backpack_points_raw=len(w), backpack_points_exported=len(w_thin),
                 backpack_vertical_shift_m=round(dz, 3), backpack_ground_cells=ncell,
                 cover_drone=round(cover(d[kd, 0], d[kd, 1], Hd[kd], cx, cy), 3), cover_drone_published=round(pub["drone"], 3),
                 cover_backpack=round(cover(w_thin[kw, 0], w_thin[kw, 1], Hw[kw], cx, cy), 3),
                 cover_backpack_published=round(pub["ouster"], 3),
                 p98_drone=round(float(np.percentile(Hd[kd], 98)), 2), p98_drone_published=round(float(shots[fp]["drone_p98"]), 2),
                 p98_backpack=round(float(np.percentile(Hw[kw], 98)), 2),
                 p98_backpack_published=round(float(shots[fp]["ouster_p98"]), 2) if shots[fp]["ouster_p98"] != "nan" else None)
        rows.append(r); print(json.dumps(r))
        write_las(out / f"plot{fp}_drone_lidar.las", d, 1)
        write_las(out / f"plot{fp}_backpack_lidar.las", w_thin, 2)
    (out / "pointcloud_check.json").write_text(json.dumps(rows, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
