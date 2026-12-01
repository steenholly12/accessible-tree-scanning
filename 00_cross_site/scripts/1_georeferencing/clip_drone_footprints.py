"""Clip the Bartleson YellowScan cloud around each field footprint (run on the GSL machine, which has E:).

WHY: the processed drone cloud (2026-08-29 flight, 447 M points, 15 GB) lives only on the GSL E:
drive. Crown width/volume (04) and near-ground structure by height band (05) need drone POINTS,
not just Kara's CHM, but only within ~25 m of each field footprint.

WHAT IT DOES
 * Footprint centres = field-tree centroids (EPSG:6423) from results/0_setup/footprint_crosswalk.csv; the
   drone cloud is in the same CRS, so no reprojection.
 * Radius 25 m = 12.5 m GEDI footprint + 12.5 m, so crowns at the footprint edge are whole.
 * Streams the LAS once in chunks and writes full point records (classification, intensity, RGB
   kept) with the original header + VLRs (CRS); point count, return counts and bounds are updated.
 * Writes clip_log.csv (points per footprint, source file, size) next to the clips.

USAGE
  py clip_drone_footprints.py --out "<DRONE_DATA>/exports/footprint_clips"
"""
import argparse
import csv
import struct
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

RADIUS_M = 25.0
CHUNK = 10_000_000


def read_header(path):
    with open(path, "rb") as f:
        h = f.read(375)
    if h[:4] != b"LASF":
        raise ValueError(f"{path} is not an uncompressed LAS file")
    minor, fmt = h[25], h[104] & 0x3F
    if minor >= 4 or fmt >= 6:
        raise ValueError("written for LAS 1.0-1.3 / point formats 0-5 (the 8/29 export is 1.2 format 3)")
    offset, = struct.unpack("<I", h[96:100]); reclen, = struct.unpack("<H", h[105:107])
    npts, = struct.unpack("<I", h[107:111])
    scale = np.array(struct.unpack("<3d", h[131:155])); off = np.array(struct.unpack("<3d", h[155:179]))
    with open(path, "rb") as f:
        head = f.read(offset)                       # header + VLRs (CRS), copied verbatim
    return head, offset, reclen, npts, scale, off


def write_las(path, head, rec, scale, off):
    h = bytearray(head)
    xyz = rec[:, :12].copy().view("<i4").reshape(-1, 3) * scale + off
    struct.pack_into("<I", h, 107, len(rec))
    rn = rec[:, 14] & 0b111                         # return number, formats 0-5
    struct.pack_into("<5I", h, 111, *[int((rn == i).sum()) for i in range(1, 6)])
    struct.pack_into("<6d", h, 179, xyz[:, 0].max(), xyz[:, 0].min(), xyz[:, 1].max(), xyz[:, 1].min(),
                     xyz[:, 2].max(), xyz[:, 2].min())
    with open(path, "wb") as f:
        f.write(h); f.write(rec.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", help="full drone cloud (default: the site's drone_las)")
    ap.add_argument("--out", help="default: the site's drone_clips"); ap.add_argument("--radius", type=float, default=RADIUS_M)
    ap.add_argument("--footprints", nargs="+", help="clip only these footprints; other clips and log rows are kept (s13 2026-11-10)")
    sc.add_site_arg(ap)
    a = ap.parse_args(); a.src = a.src or str(sc.site_value(a.site, "drone_las"))
    out = Path(a.out or sc.site_value(a.site, "drone_clips")); out.mkdir(parents=True, exist_ok=True)

    # Rows like Arboretum "4_6" (a tree shared by two plots) are not footprints: the neighbouring clips cover them
    with open(sc.site_value(a.site, "crosswalk")) as f:
        fps = [(int(r["field_footprint"]), float(r["centroid_x_epsg6423"]), float(r["centroid_y_epsg6423"]))
               for r in csv.DictReader(f) if r["field_footprint"].isdigit()
               and (not a.footprints or r["field_footprint"] in a.footprints)]
    head, offset, reclen, npts, scale, off = read_header(a.src)
    raw = np.memmap(a.src, dtype=np.uint8, mode="r", offset=offset, shape=(npts, reclen))
    picks = {k: [] for k, _, _ in fps}
    for s in range(0, npts, CHUNK):
        blk = np.asarray(raw[s:s + CHUNK])
        xy = blk[:, :8].copy().view("<i4").reshape(-1, 2) * scale[:2] + off[:2]
        for k, fx, fy in fps:
            m = (xy[:, 0] - fx) ** 2 + (xy[:, 1] - fy) ** 2 <= a.radius ** 2
            if m.any():
                picks[k].append(blk[m])
        print(f"{min(s + CHUNK, npts):,} / {npts:,} points scanned", flush=True)

    log = []
    for k, fx, fy in fps:
        name = sc.site_value(a.site, "drone_clip_name").format(fp=k).replace("_r25m", f"_r{int(a.radius)}m")
        rec = np.concatenate(picks[k]) if picks[k] else np.empty((0, reclen), np.uint8)
        if len(rec):
            write_las(out / name, head, rec, scale, off)
        log.append(dict(field_footprint=k, centre_x=fx, centre_y=fy, radius_m=a.radius, n_points=len(rec),
                        file=name if len(rec) else "", source=str(a.src)))
        print(f"footprint {k:2d}: {len(rec):,} points")
    if a.footprints and (out / "clip_log.csv").exists():          # keep the other footprints' rows
        done = {str(r["field_footprint"]) for r in log}
        log = [r for r in csv.DictReader(open(out / "clip_log.csv")) if r["field_footprint"] not in done] + log
        log.sort(key=lambda r: int(r["field_footprint"]))
    with open(out / "clip_log.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0])); w.writeheader(); w.writerows(log)


if __name__ == "__main__":
    main()
