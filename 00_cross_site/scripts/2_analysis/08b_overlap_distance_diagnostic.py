"""Step 8b - POST-HOC diagnostic for 08: how far are the "drone missed it" voxels from anything the drone saw?

WHY: 08 counts an Ouster voxel as missed by the drone if no drone voxel lies within 0.5 m. That can't tell a
thin fringe around structure both sensors see (sampling density, crown-edge smear, growth between captures)
from separate objects only one sensor has (e.g. GCP buckets on 10/13, SLAM ghosts). Re-counting the unmatched
voxels at 0.5, 1.0, 1.5, 2.0 and 3.0 m separates the two. Not pre-registered; it changes no 08 number.

OUTPUT: results/<site>/2_analysis/pooled/overlap_distance_diagnostic.csv (confirmatory footprints summed)
USAGE:  py 08b_overlap_distance_diagnostic.py [--site bartleson]   (GSL machine: needs the E: drone clips)
"""
import argparse
import csv
import importlib

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

o = importlib.import_module("08_sensor_overlap")
KS = [2, 4, 6, 8, 12]        # voxels: 0.5, 1.0, 1.5, 2.0, 3.0 m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); a = ap.parse_args()
    pilot = set(sc.site_value(a.site, "pilot_footprints")); dirs = sc.site_dirs(a.site)
    st = sc.non_tree_structures(True, a.site); dtm = sc.Raster(sc.site_value(a.site, "dtm"))
    chm = sc.mask_raster_structures(sc.Raster(sc.site_value(a.site, "chm_025")), st)
    tot = {}
    for w in sorted(dirs["walks"].glob("O*_fp*")):
        fp = sc.fp_of_dir(w.name.split("_", 1)[1])
        if fp in pilot:
            continue
        cx, cy = sc.gedi_centre(a.site, fp)
        xyz = sc.read_las_xyz(sc.drone_clip(a.site, fp))
        rr, cc = dtm.rowcol(xyz[:, 0], xyz[:, 1]); Hd = xyz[:, 2] - dtm.a[rr.astype(int), cc.astype(int)]
        P = dict(np.load(w / "ouster_normalized.npz"))
        kd = ~sc.structure_points(xyz[:, 0], xyz[:, 1], Hd, st); ko = ~sc.structure_points(P["X"], P["Y"], P["H"], st)
        r, c, z, ok = o.point_cells(xyz[:, 0], xyz[:, 1], Hd, cx, cy); D = o.voxelize(r, c, z, ok & kd)
        r, c, z, ok = o.point_cells(P["X"], P["Y"], P["H"], cx, cy); O = o.voxelize(r, c, z, ok & ko)
        yc = cy + o.FOOTPRINT_R - (np.arange(o.N) + .5) * o.RES; xc = cx - o.FOOTPRINT_R + (np.arange(o.N) + .5) * o.RES
        XX, YY = np.meshgrid(xc, yc); dom = np.hypot(XX - cx, YY - cy) <= o.FOOTPRINT_R
        ra, ca = chm.rowcol(XX, YY)
        crown = np.nan_to_num(chm.a[np.floor(ra).astype(int), np.floor(ca).astype(int)], nan=np.inf) >= o.CROWN_CHM_M
        dil = {k: o.dilate(D, k, 1) for k in KS}
        for cname, cm in (("all", dom), ("open", dom & ~crown)):
            for lo, hi in o.BANDS:
                k0, k1 = (0 if lo <= o.H_MIN else int(round(lo / o.RES))), int(round(hi / o.RES))
                sel = O[k0:k1][:, cm]
                un = [int((sel & ~dil[k][k0:k1][:, cm]).sum()) for k in KS]
                t = tot.setdefault((cname, o.band_name(lo, hi)), np.zeros(len(KS) + 2))
                t += [int(D[k0:k1][:, cm].sum()), int(sel.sum())] + un
    with open(dirs["pooled"] / "overlap_distance_diagnostic.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["column_class", "band", "drone_voxels", "ouster_voxels"] + [f"ouster_unmatched_{k * o.RES:g}m" for k in KS])
        wr.writerows([*key, *map(int, t)] for key, t in tot.items())
    print("Ouster voxels with no drone voxel within d horizontally (+/-0.25 m vertically); confirmatory footprints")
    print(f"{'class':5s} {'band':9s} {'drone':>8s} {'ouster':>8s} " + " ".join(f"{k * o.RES:>6.1f}m" for k in KS))
    for (cname, band), t in tot.items():
        print(f"{cname:5s} {band:9s} {int(t[0]):8d} {int(t[1]):8d} " + " ".join(f"{int(v):7d}" for v in t[2:]))


if __name__ == "__main__":
    main()
