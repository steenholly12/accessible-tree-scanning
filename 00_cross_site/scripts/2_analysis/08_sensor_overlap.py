"""Step 8 - Sensor overlap: where does each sensor see structure the other misses? (exploratory)

WHY (PREREGISTRATION.md s13, 2026-10-20, "7a"): 05 asks whether the union of the two sensors beats the
best single sensor by more than between-place sampling noise. It does not say WHERE they differ, and
column occupancy collapses the vertical layers (one return marks a whole column). This answers the
practical question behind the cross-site deliverable (PREREGISTRATION 11): if a program can afford only
one sensor, how much of the 3-D vegetation does it miss, in which layer, and is that more than the
registration / capture-date noise? Descriptive only - no PASS/FAIL.

WHAT IT DOES (per footprint)
 1. Heights as in 05: drone = Z - Kara's 1 m DTM; Ouster = its own step-1 ground. 0.25 m voxels on the
    05 grid, 0.1-8 m (the ground layer < 0.1 m is excluded; it is full for both sensors).
 2. Domain = the 12.5 m footprint circle, limited to 1 m cells with >= 10 Ouster returns (walk coverage),
    so ground the walk never reached is not counted as "drone only".
 3. Tolerance: a voxel is seen by the other sensor if the other has a voxel within 0.5 m horizontally and
    0.25 m vertically (worst walk placement ~0.42 m, rounded up to the grid). Strict = zero tolerance.
 4. missed_if_drone_only  = Ouster voxels with no drone voxel within tolerance / (drone voxels + those);
    missed_if_ouster_only = the mirror image; jaccard_strict = shared voxels / union.
    For all columns, under crown (drone CHM >= 1.0 m, the 04 crown threshold) and open.
 5. Noise floor: share of Ouster voxels > 0.5 m above the highest drone CHM cell within tolerance. The
    drone sees the canopy top from above, so these cannot be occlusion (SLAM noise, placement, or change
    between 8/29 and 10/13). Mirror check: drone voxels above the same CHM (should be ~0).
 6. Density sensitivity: the denser sensor is thinned at random to the sparser one's point count.

OUTPUT (in --out): overlap_bands.csv (variant x column class x band), overlap_profile.csv (per 0.25 m
layer, primary tolerance, all columns), overlap_summary.json
USAGE
  py 08_sensor_overlap.py --drone "<DRONE_DATA>/footprint_clips/drone_20260829_fp10_r25m.las" \
     --chm "<SharePoint>/GitHub_Repository/Rasters/bart_chm_0.25m_clipped.tif" \
     --ouster-dir ../../results/bartleson/1_georeferencing/walks/O02_fp10 --footprint 10 \
     --out ../../results/bartleson/2_analysis/footprints/fp10
"""
import argparse
import csv
import importlib
import json
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

step5 = importlib.import_module("05_near_ground_structure")   # same grid as 05

RES = step5.RES                       # 0.25 m
FOOTPRINT_R = step5.FOOTPRINT_R       # 12.5 m
# Height bands per site (slo_common.SITES 'overlap_bands'): Bartleson stops at 8 m (lemons <= ~5 m); the Arboretum
# continues the doubling to its 36 m Ouster ceiling (s13 2026-11-09). Read from --site at import, so 08b gets the same.
_SITE = next((sys.argv[i + 1] for i, x in enumerate(sys.argv[:-1]) if x == "--site"), "bartleson")
BANDS = [tuple(b) for b in sc.SITES[_SITE].get("overlap_bands", [(0.1, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, 8.0)])]
H_MIN, H_MAX = BANDS[0][0], BANDS[-1][1]
COVER_CELL_M, COVER_MIN = 1.0, 10
TOL_XY_M, TOL_Z_M = 0.5, 0.25
NOISE_ABOVE_M = 0.5
CROWN_CHM_M = 1.0
MATERIAL = 0.10                       # same 10% "large enough to matter" as the height tolerance (s4.3)
SEED = 20261019

N = int(round(2 * FOOTPRINT_R / RES))
NZ = int(round(H_MAX / RES))


def band_name(lo, hi):
    return f"> {lo:g} m" if hi == H_MAX else f"{lo:g}-{hi:g} m"


def point_cells(X, Y, H, cx, cy):
    """Row, column, layer of each point, and whether it falls in the grid and 0.1-8 m."""
    r = ((cy + FOOTPRINT_R - Y) // RES).astype(int); c = ((X - (cx - FOOTPRINT_R)) // RES).astype(int)
    z = (H // RES).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < N) & (c < N) & (H >= H_MIN) & (H < H_MAX)
    return r, c, z, ok


def voxelize(r, c, z, keep):
    G = np.zeros((NZ, N, N), bool)
    G[z[keep], r[keep], c[keep]] = True
    return G


def disc_offsets(k):
    return [(dr, dc) for dr in range(-k, k + 1) for dc in range(-k, k + 1) if dr * dr + dc * dc <= k * k]


def dilate(G, kxy, kz):
    """True where G is True within kxy voxels horizontally (disc) and kz voxels vertically."""
    if kxy == 0 and kz == 0:
        return G
    P = np.pad(G, ((kz, kz), (kxy, kxy), (kxy, kxy)))
    out = np.zeros_like(G)
    for dz in range(-kz, kz + 1):
        for dr, dc in disc_offsets(kxy):
            out |= P[kz + dz:kz + dz + NZ, kxy + dr:kxy + dr + N, kxy + dc:kxy + dc + N]
    return out


def neighbourhood_max(a, k):
    P = np.pad(a, k, constant_values=-np.inf)
    return np.max([P[k + dr:k + dr + N, k + dc:k + dc + N] for dr, dc in disc_offsets(k)], axis=0)


def band_metrics(D, O, classes, kxy, kz):
    Dd, Od = dilate(D, kxy, kz), dilate(O, kxy, kz)
    rows = []
    for cname, cm in classes:
        for lo, hi in BANDS:
            k0, k1 = int(round(lo / RES)) if lo > H_MIN else 0, int(round(hi / RES))
            Db, Ob = D[k0:k1][:, cm], O[k0:k1][:, cm]
            nD, nO = int(Db.sum()), int(Ob.sum())
            nO_un, nD_un = int((Ob & ~Dd[k0:k1][:, cm]).sum()), int((Db & ~Od[k0:k1][:, cm]).sum())
            both, union = int((Db & Ob).sum()), int((Db | Ob).sum())
            ratio = lambda a, b: a / b if b else float("nan")
            rows.append(dict(column_class=cname, band=band_name(lo, hi), n_columns=int(cm.sum()),
                             n_drone=nD, n_ouster=nO, n_ouster_unmatched=nO_un, n_drone_unmatched=nD_un,
                             missed_if_drone_only=ratio(nO_un, nD + nO_un),
                             missed_if_ouster_only=ratio(nD_un, nO + nD_un),
                             jaccard_strict=ratio(both, union)))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--drone", required=True, help="drone footprint clip (.las, EPSG:6423)")
    ap.add_argument("--chm", help="drone CHM, 0.25 m, for crown class and noise floor (default: the site's chm_025)")
    ap.add_argument("--ouster-dir", required=True, help="01/01b folder: ouster_normalized.npz + registration.json")
    ap.add_argument("--footprint", required=True); ap.add_argument("--gedi-label", type=int)
    ap.add_argument("--out", required=True)
    sc.add_site_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    structures = sc.non_tree_structures(not a.keep_structures, a.site)
    cx, cy = sc.gedi_centre(a.site, a.footprint, a.gedi_label)

    # heights, exactly as in 05
    xyz = sc.read_las_xyz(a.drone); dtm = sc.Raster(sc.site_value(a.site, "dtm"))
    rr, cc = dtm.rowcol(xyz[:, 0], xyz[:, 1])
    Xd, Yd, Hd = xyz[:, 0], xyz[:, 1], xyz[:, 2] - dtm.a[rr.astype(int), cc.astype(int)]
    reg = json.loads((Path(a.ouster_dir) / "registration.json").read_text())
    if not reg.get("usable_for_ouster_arms", True):
        raise SystemExit("Walk excluded by the registration-quality rule: " + reg["usable_reason"])
    P = dict(np.load(Path(a.ouster_dir) / "ouster_normalized.npz"))
    Xo = P["X"] + reg.get("correction_east_m", 0.0); Yo = P["Y"] + reg.get("correction_north_m", 0.0); Ho = P["H"]
    kd = ~sc.structure_points(Xd, Yd, Hd, structures); ko = ~sc.structure_points(Xo, Yo, Ho, structures)

    # domain: footprint circle x Ouster coverage
    yc = cy + FOOTPRINT_R - (np.arange(N) + 0.5) * RES; xc = cx - FOOTPRINT_R + (np.arange(N) + 0.5) * RES
    XX, YY = np.meshgrid(xc, yc)
    inside = np.hypot(XX - cx, YY - cy) <= FOOTPRINT_R
    k = int(round(COVER_CELL_M / RES)); nb = N // k
    ro, co = ((cy + FOOTPRINT_R - Yo) // COVER_CELL_M).astype(int), ((Xo - (cx - FOOTPRINT_R)) // COVER_CELL_M).astype(int)
    okc = (ro >= 0) & (co >= 0) & (ro < nb) & (co < nb)
    counts = np.bincount(ro[okc] * nb + co[okc], minlength=nb * nb).reshape(nb, nb)
    covered = np.kron(counts >= COVER_MIN, np.ones((k, k), bool))
    dom = inside & covered

    # column classes from the drone CHM
    chm = sc.mask_raster_structures(sc.Raster(a.chm or sc.site_value(a.site, "chm_025")), structures)
    r_, c_ = chm.rowcol(XX, YY); r_, c_ = np.floor(r_).astype(int), np.floor(c_).astype(int)
    inr = (r_ >= 0) & (c_ >= 0) & (r_ < chm.a.shape[0]) & (c_ < chm.a.shape[1])
    chm_col = np.full((N, N), np.nan); chm_col[inr] = chm.a[r_[inr], c_[inr]]
    crown = np.nan_to_num(chm_col, nan=np.inf) >= CROWN_CHM_M          # masked structure cells count as crown
    classes = [("all", dom), ("under_crown", dom & crown), ("open", dom & ~crown)]

    rd, cd, zd, okd = point_cells(Xd, Yd, Hd, cx, cy); okd &= kd
    ro_, co_, zo, oko = point_cells(Xo, Yo, Ho, cx, cy); oko &= ko
    ind = np.zeros(len(okd), bool); ind[okd] = dom[rd[okd], cd[okd]]
    ino = np.zeros(len(oko), bool); ino[oko] = dom[ro_[oko], co_[oko]]
    D, O = voxelize(rd, cd, zd, okd), voxelize(ro_, co_, zo, oko)
    kxy, kz = int(round(TOL_XY_M / RES)), int(round(TOL_Z_M / RES))

    rows = [dict(variant="primary", **r) for r in band_metrics(D, O, classes, kxy, kz)]
    rows += [dict(variant="strict", **r) for r in band_metrics(D, O, classes, 0, 0)]
    # density-matched: thin the denser sensor (points inside the domain, 0.1-8 m) to the sparser count
    nd_pts, no_pts = int(ind.sum()), int(ino.sum()); rng = np.random.default_rng(SEED)
    thin = "ouster" if no_pts > nd_pts else "drone"
    idx = np.flatnonzero(ino if thin == "ouster" else ind)
    drop = rng.choice(idx, len(idx) - min(nd_pts, no_pts), replace=False)
    if thin == "ouster":
        k2 = oko.copy(); k2[drop] = False; Dt, Ot = D, voxelize(ro_, co_, zo, k2)
    else:
        k2 = okd.copy(); k2[drop] = False; Dt, Ot = voxelize(rd, cd, zd, k2), O
    rows += [dict(variant="density_matched", **r) for r in band_metrics(Dt, Ot, classes, kxy, kz)]
    with open(out / "overlap_bands.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # noise floor: voxels > 0.5 m above the highest drone CHM within the tolerance
    top = neighbourhood_max(np.nan_to_num(chm_col, nan=np.inf), kxy) + NOISE_ABOVE_M
    bottom = np.maximum(np.arange(NZ) * RES, H_MIN)[:, None, None]
    above = (bottom > top[None]) & dom[None]
    Dm, Om = D & dom[None], O & dom[None]
    noise_floor = float((O & above).sum() / max(Om.sum(), 1))
    drone_above = float((D & above).sum() / max(Dm.sum(), 1))

    # vertical profile (primary tolerance, all columns)
    Dd, Od = dilate(D, kxy, kz), dilate(O, kxy, kz)
    prof = []
    for z in range(NZ):
        nD, nO = int(Dm[z].sum()), int(Om[z].sum())
        nO_un, nD_un = int((Om[z] & ~Dd[z]).sum()), int((Dm[z] & ~Od[z]).sum())
        prof.append(dict(h_low=max(z * RES, H_MIN), h_high=(z + 1) * RES, n_drone=nD, n_ouster=nO,
                         n_both_strict=int((Dm[z] & Om[z]).sum()), n_ouster_unmatched=nO_un, n_drone_unmatched=nD_un,
                         n_ouster_above_canopy=int((O[z] & above[z]).sum()),
                         missed_if_drone_only=nO_un / (nD + nO_un) if nD + nO_un else float("nan"),
                         missed_if_ouster_only=nD_un / (nO + nD_un) if nO + nD_un else float("nan")))
    with open(out / "overlap_profile.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prof[0])); w.writeheader(); w.writerows(prof)

    in_circle = lambda X, Y: np.hypot(X - cx, Y - cy) <= FOOTPRINT_R
    above_hmax = dict(drone=int((kd & (Hd >= H_MAX) & in_circle(Xd, Yd)).sum()),
                      ouster=int((ko & (Ho >= H_MAX) & in_circle(Xo, Yo)).sum()))
    summary = dict(site=a.site, footprint=str(a.footprint), gedi_centre=[cx, cy], structures_removed=[s["id"] for s in structures],
                   settings=dict(res_m=RES, h_min_m=H_MIN, h_max_m=H_MAX, tol_xy_m=TOL_XY_M, tol_z_m=TOL_Z_M,
                                 cover_cell_m=COVER_CELL_M, cover_min_returns=COVER_MIN, crown_chm_m=CROWN_CHM_M,
                                 noise_above_m=NOISE_ABOVE_M, seed=SEED),
                   domain_columns=int(dom.sum()), circle_columns=int(inside.sum()),
                   coverage_share=float(dom.sum() / inside.sum()), under_crown_share=float((dom & crown).sum() / dom.sum()),
                   points_in_domain=dict(drone=nd_pts, ouster=no_pts), density_matched_thinned=thin,
                   points_above_h_max=above_hmax,
                   noise_floor_ouster_above_canopy=noise_floor, drone_above_canopy_check=drone_above,
                   drone_file=str(a.drone), ouster_dir=str(a.ouster_dir))
    (out / "overlap_summary.json").write_text(json.dumps(summary, indent=2))

    print(f"footprint {a.footprint}: domain {dom.sum()} columns ({summary['coverage_share']:.0%} of the circle), "
          f"under crown {summary['under_crown_share']:.0%}; points drone {nd_pts:,} ouster {no_pts:,}")
    print(f"noise floor (Ouster above drone canopy) {noise_floor:.3%}; drone above own CHM {drone_above:.3%}")
    print(f"{'class':12s} {'band':9s} {'missed if drone only':>21s} {'missed if Ouster only':>22s} {'Jaccard':>8s}")
    for r in rows:
        if r["variant"] == "primary":
            print(f"{r['column_class']:12s} {r['band']:9s} {r['missed_if_drone_only']:21.3f} "
                  f"{r['missed_if_ouster_only']:22.3f} {r['jaccard_strict']:8.3f}")


if __name__ == "__main__":
    main()
