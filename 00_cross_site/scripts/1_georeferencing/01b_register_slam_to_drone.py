"""Step 1b - Place a raw (local-frame) Ouster SLAM cloud on the drone CHM: rotation + shift search.

WHY: only one of the ten 2026-10-13 walks (O1) was georeferenced by hand (QGIS, bucket GCPs). The
SLAM clouds have no GNSS: their frame has an arbitrary origin and heading. The drone CHM is
independently georeferenced, so the walk can be placed by finding the rotation + shift at which the
Ouster canopy best matches the drone canopy (approach (b), chosen 2026-10-20; logged in
PREREGISTRATION 13). The only prior is the field footprint centre - the same information every walk has.

WHAT IT DOES
 1. Optional leveling (--level): port of Kara Davis's 5a_ouster_las_to_chm.ipynb - RANSAC dominant
    plane (core points < 40 m from the median, 50k sample, 2000 tries, 5 cm inlier band) rotated to
    horizontal about the median point (no yaw). Skip it for an already-leveled file.
 2. Keeps points within --radius m of the walk's median XY, normalizes height with the step-1 ground
    filter (01_ouster_drone_registration.ouster_ground_normalize), max-height raster at 0.25 m.
 3. For every heading (coarse step, then a fine step around the best) rotates the Ouster raster and
    scores every shift within +/- --search m of the footprint centre with the Pearson r between
    Ouster and drone heights over the cells the Ouster saw (masked normalized cross-correlation by FFT).
 4. Ambiguity check - the orchard is a repeating grid, so a wrong tree can fit almost as well:
    second-best r among solutions > 2 m or > 10 deg from the best, and the best r at heading + 180 deg.
 5. Writes registration_rigid.json (heading, shift, r, uncertainty, ambiguity) and
    ouster_normalized.npz (X, Y in EPSG:6423, H) in the same layout as step 1, so 02/04 run unchanged.

USAGE
  py 01b_register_slam_to_drone.py --las "<OUSTER_DATA>/.../125cm_min_range_O2_20261013_1137.las" --level \
     --chm "<...>/Rasters/bart_chm_0.25m_clipped.tif" --footprint 10 \
     --out ../../results/bartleson/1_georeferencing/walks/O02_fp10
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

RES = 0.25
COARSE_DEG, FINE_DEG, FINE_HALF_DEG = 2.0, 0.1, 2.0
MIN_OVERLAP = 0.5           # share of Ouster cells that must fall on valid drone cells
AMBIG_DIST_M, AMBIG_DEG = 2.0, 10.0
AMBIG_MIN_DR = 0.05         # best r must beat any distinct solution by this much
DTM_ITER, DTM_TOL_DEG = 3, 0.1   # drone-DTM leveling: at most 3 passes, stop once the tilt left is < 0.1 deg


def level_ransac(xyz, seed=1, n_try=2000, tol=0.05, core_r=40.0, n_sub=50000):
    """Kara's leveling: rotate so the dominant (ground) plane is horizontal, about the median point."""
    ctr = np.median(xyz, 0); p = xyz - ctr
    core = p[(p[:, 0] ** 2 + p[:, 1] ** 2) < core_r ** 2]
    rng = np.random.default_rng(seed); sub = core[rng.choice(len(core), min(n_sub, len(core)), replace=False)]
    best, nb = 0, np.array([0.0, 0.0, 1.0])
    for _ in range(n_try):
        s = sub[rng.choice(len(sub), 3, replace=False)]
        n = np.cross(s[1] - s[0], s[2] - s[0]); ln = np.linalg.norm(n)
        if ln == 0:
            continue
        n /= ln; inl = int((np.abs((sub - s[0]) @ n) < tol).sum())
        if inl > best:
            best, nb = inl, n
    if nb[2] < 0:
        nb = -nb
    v = np.cross(nb, [0, 0, 1]); sn = np.linalg.norm(v); cs = nb[2]
    R = np.eye(3)
    if sn > 1e-8:
        vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        R = np.eye(3) + vx + vx @ vx * ((1 - cs) / sn ** 2)
    return p @ R.T + ctr, math.degrees(math.acos(min(cs, 1.0)))


def rot_normal_up(n):
    """Rotation taking unit vector n to +Z (Rodrigues), as in level_ransac."""
    v = np.cross(n, [0, 0, 1]); sn = np.linalg.norm(v); cs = n[2]
    if sn < 1e-12:
        return np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * ((1 - cs) / sn ** 2)


def dtm_tilt(m0, G, gx0, gy0, th, xb, yb, dtm, fc, radius, fit_radius=None):
    """Rotation that removes the plane fitted to (Ouster ground - drone DTM) over 1 m cells within `radius` of the
    walk median, in the walk's local frame. A tilt left by RANSAC leveling (which makes a sloped site's ground flat)
    shows up as that plane; the vertical datum (constant) does not matter. With `fit_radius`, the plane is fitted only
    to cells within that distance of the footprint centre `fc` (local fit, for a walk spanning plots of different
    slope; s13 2026-11-09)."""
    gi, gj = np.mgrid[0:G.shape[0], 0:G.shape[1]]
    lx = gx0 + gi + 0.5 - m0[0]; ly = gy0 + gj + 0.5 - m0[1]
    t = math.radians(th)
    X = xb + lx * math.cos(t) - ly * math.sin(t); Y = yb + lx * math.sin(t) + ly * math.cos(t)
    r, c = dtm.rowcol(X, Y); r = np.floor(r).astype(int); c = np.floor(c).astype(int)
    ins = (r >= 0) & (c >= 0) & (r < dtm.a.shape[0]) & (c < dtm.a.shape[1])
    D = np.full(G.shape, np.nan); D[ins] = dtm.a[r[ins], c[ins]]
    near = np.hypot(X - fc[0], Y - fc[1]) <= fit_radius if fit_radius else np.hypot(lx, ly) < radius
    m = np.isfinite(G) & np.isfinite(D) & near
    A = np.c_[lx[m], ly[m], np.ones(m.sum())]
    (ga, gb, _), *_ = np.linalg.lstsq(A, G[m] - D[m], rcond=None)
    n = np.array([-ga, -gb, 1.0]); n /= np.linalg.norm(n)      # normal of the excess-slope plane, local frame
    return rot_normal_up(n), math.degrees(math.acos(min(n[2], 1.0)))


def rasterize(u, v, h, half):
    """Max height on a (2*half/RES)^2 grid centred on (0, 0); row 0 = north edge."""
    n = int(round(2 * half / RES)); r = ((half - v) // RES).astype(int); c = ((u + half) // RES).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < n) & (c < n)
    T = np.full(n * n, -np.inf); np.maximum.at(T, r[ok] * n + c[ok], h[ok]); T = T.reshape(n, n)
    M = np.isfinite(T); T[~M] = 0.0
    return T, M.astype(float)


def masked_ncc(D, Dm, T, M):
    """Pearson r between drone window D and template T (over template cells M), for every placement."""
    H, W = D.shape; h, w = T.shape
    F = lambda a: np.fft.rfft2(a, (H, W))
    corr = lambda A, B: np.fft.irfft2(F(A) * np.conj(F(B)), (H, W))[:H - h + 1, :W - w + 1]
    n = corr(Dm, M); sD = corr(D, M); sD2 = corr(D * D, M)
    sT = corr(Dm, T); sT2 = corr(Dm, T * T); sDT = corr(D, T)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (sDT - sD * sT / n) / np.sqrt((sD2 - sD ** 2 / n) * (sT2 - sT ** 2 / n))
    r[n < MIN_OVERLAP * M.sum()] = np.nan
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--las", required=True); ap.add_argument("--chm", help="drone CHM, 0.25 m (default: the site's chm_025)")
    ap.add_argument("--footprint", required=True,
                    help="field footprint number (search centre), or a name such as gedi8 when --centre is given")
    ap.add_argument("--centre", nargs=2, type=float, metavar=("X", "Y"),
                    help="search centre in EPSG:6423 for a walk with no field footprint (e.g. its GEDI shot)")
    ap.add_argument("--out", required=True); ap.add_argument("--level", action="store_true")
    ap.add_argument("--level-to-dtm", action="store_true",
                    help="after placing, tilt the cloud so its ground matches the drone DTM slope, then place again (sloped sites)")
    ap.add_argument("--level-fit-radius", type=float,
                    help="with --level-to-dtm: fit the tilt only within this of the footprint centre (m), not the whole walk")
    ap.add_argument("--radius", type=float, default=20.0, help="keep points within this of the walk median (m)")
    ap.add_argument("--search", type=float, default=15.0, help="max distance of the walk centre from the footprint centre (m)")
    sc.add_site_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    a.chm = a.chm or str(sc.site_value(a.site, "chm_025"))

    if a.centre:
        fc = tuple(a.centre)
    else:
        with open(sc.site_value(a.site, "crosswalk")) as f:
            fc = next((float(r["centroid_x_epsg6423"]), float(r["centroid_y_epsg6423"]))
                      for r in csv.DictReader(f) if r["field_footprint"] == str(a.footprint))
    xyz = sc.read_las_xyz(a.las); tilt = None
    if a.level:
        xyz, tilt = level_ransac(xyz)
    m0 = np.median(xyz[:, :2], 0)
    dtm = sc.Raster(str(sc.site_value(a.site, "dtm"))) if a.level_to_dtm else None
    dtm_tilts = []                # tilt removed in each drone-DTM leveling pass (deg)
    R_dtm, z_c = np.eye(3), float(np.median(xyz[:, 2]))   # rotation centre: walk median (x, y, z)
    chm = sc.Raster(a.chm); assert abs(chm.dx - RES) < 1e-9, "expects the 0.25 m CHM"
    for it in range(1 + (DTM_ITER if a.level_to_dtm else 0)):
        if it:                    # tilt the cloud so its ground matches the drone DTM's slope, then place again
            Rk, t_deg = dtm_tilt(m0, G, gx0, gy0, th_best, xb, yb, dtm, fc, a.radius, a.level_fit_radius)
            dtm_tilts.append(t_deg)
            if t_deg < DTM_TOL_DEG:
                break
            ctr = np.array([m0[0], m0[1], z_c]); xyz = (xyz - ctr) @ Rk.T + ctr; R_dtm = Rk @ R_dtm
        keep = np.hypot(xyz[:, 0] - m0[0], xyz[:, 1] - m0[1]) < a.radius
        P = xyz[keep]; Hn, G = step1.ouster_ground_normalize(P[:, 0], P[:, 1], P[:, 2]); gx0, gy0 = P[:, 0].min(), P[:, 1].min()
        ok = (Hn > -0.5) & (Hn < sc.site_value(a.site, "ouster_hmax_m")); lx, ly, Hn = P[ok, 0] - m0[0], P[ok, 1] - m0[1], Hn[ok]
        th_best, xb, yb, r_best, rr, cc, R, sols, fine, place = search(a, chm, fc, lx, ly, Hn)

    # uncertainty (as step 1): radius of placements / headings within 0.02 r of the peak
    near = np.argwhere(R >= r_best - 0.02)
    shift_unc = float(max(np.hypot((near[:, 0] - rr) * RES, (near[:, 1] - cc) * RES)))
    th_near = [k for k, v in fine.items() if np.nanmax(v) >= r_best - 0.02]
    head_unc = float(max(min(abs(k - th_best) % 360, 360 - abs(k - th_best) % 360) for k in th_near))
    _finish(a, out, tilt, dtm_tilts, (R_dtm, z_c), m0, lx, ly, Hn, th_best, xb, yb, r_best, rr, cc, R, sols, fine, fc, shift_unc, head_unc)


def search(a, chm, fc, lx, ly, Hn):
    """Coarse + fine heading scan with an FFT shift search at each heading (steps 3 of the docstring)."""
    half_w = a.radius + a.search
    r0, c0 = chm.rowcol(fc[0] - half_w, fc[1] + half_w); r0, c0 = int(round(r0)), int(round(c0)); nw = int(round(2 * half_w / RES))
    D = chm.a[r0:r0 + nw, c0:c0 + nw]; Dm = np.isfinite(D).astype(float); D = np.nan_to_num(D)
    wx0, wy0 = chm.x0 + c0 * RES, chm.y0 - r0 * RES

    def score(theta):
        t = math.radians(theta); u = lx * math.cos(t) - ly * math.sin(t); v = lx * math.sin(t) + ly * math.cos(t)
        T, M = rasterize(u, v, Hn, a.radius)
        return masked_ncc(D, Dm, T, M)

    def place(theta, rr, cc):   # template top-left at (rr, cc) -> walk median lands here
        return wx0 + cc * RES + a.radius, wy0 - rr * RES - a.radius

    sols = []                     # (r, theta, x, y) best per heading
    for th in np.arange(0, 360, COARSE_DEG):
        R = score(th); i = np.nanargmax(R); rr, cc = np.unravel_index(i, R.shape)
        sols.append((float(R[rr, cc]), float(th), *place(th, rr, cc)))
    th0 = max(sols)[1]
    fine = {}
    for th in np.arange(th0 - FINE_HALF_DEG, th0 + FINE_HALF_DEG + 1e-9, FINE_DEG):
        fine[round(float(th) % 360, 3)] = score(th)
    th_best = max(fine, key=lambda k: np.nanmax(fine[k])); R = fine[th_best]
    rr, cc = np.unravel_index(np.nanargmax(R), R.shape); r_best = float(R[rr, cc]); xb, yb = place(th_best, rr, cc)
    return th_best, xb, yb, r_best, rr, cc, R, sols, fine, place


def _finish(a, out, tilt, dtm_tilts, dtm_rot, m0, lx, ly, Hn, th_best, xb, yb, r_best, rr, cc, R, sols, fine, fc, shift_unc, head_unc):
    """Ambiguity check, placed points and registration.json (steps 4-5 of the docstring)."""
    # ambiguity: best distinct solution (> 2 m away at the best heading, or > 10 deg off)
    yy, xx = np.mgrid[0:R.shape[0], 0:R.shape[1]]
    far = np.hypot((yy - rr) * RES, (xx - cc) * RES) > AMBIG_DIST_M
    r_far_same_heading = float(np.nanmax(np.where(far, R, np.nan)))
    ang = lambda t: min(abs(t - th_best) % 360, 360 - abs(t - th_best) % 360)
    other = [s for s in sols if ang(s[1]) > AMBIG_DEG]
    r_other_heading = max(other)[0]; flip = max(s for s in sols if ang(s[1]) > 170)
    r_second = max(r_far_same_heading, r_other_heading)

    t = math.radians(th_best)
    X = xb + lx * math.cos(t) - ly * math.sin(t); Y = yb + lx * math.sin(t) + ly * math.cos(t)
    np.savez_compressed(out / "ouster_normalized.npz", X=X, Y=Y, H=Hn)
    res = dict(
        las=str(a.las), chm=str(a.chm), footprint=str(a.footprint), leveled_here=a.level,
        leveling_tilt_deg=tilt, n_points_used=int(len(Hn)),
        # drone-DTM leveling (--level-to-dtm, s13 2026-10-30): tilt removed per pass, and the total rotation about
        # (local_origin_xy, dtm_level_centre_z) that 01e and any rebuild apply after --level
        level_to_dtm=a.level_to_dtm, dtm_level_tilts_deg=dtm_tilts, dtm_level_fit_radius_m=a.level_fit_radius,
        dtm_level_rotation=dtm_rot[0].tolist(), dtm_level_centre_z=dtm_rot[1],
        local_origin_xy=[float(m0[0]), float(m0[1])],
        heading_deg=th_best, heading_uncertainty_deg=head_unc,
        origin_east=xb, origin_north=yb, shift_uncertainty_m=shift_unc,
        dist_walk_centre_to_footprint_centre_m=float(math.hypot(xb - fc[0], yb - fc[1])),
        best_r=r_best, second_best_distinct_r=r_second, r_margin=r_best - r_second,
        r_best_same_heading_gt_2m=r_far_same_heading, r_best_other_heading_gt_10deg=r_other_heading,
        r_flip_180=flip[0], ambiguous=bool(r_best - r_second < AMBIG_MIN_DR),
        transform="X = origin_east + (x - x0) cos(h) - (y - y0) sin(h); Y = origin_north + (x - x0) sin(h) + (y - y0) cos(h); "
                  "(x0, y0) = local_origin_xy, h = heading_deg (counter-clockwise), X/Y in EPSG:6423",
        # downstream scripts (02, 04) read these: points are already placed, so no extra shift
        correction_east_m=0.0, correction_north_m=0.0,
        usable_for_ouster_arms=bool(r_best >= step1.MIN_BEST_R and shift_unc <= step1.MAX_OFFSET_UNCERTAINTY_M
                                    and r_best - r_second >= AMBIG_MIN_DR),
        usable_reason=f"best_r {r_best:.2f} (min {step1.MIN_BEST_R}), uncertainty {shift_unc:.2f} m "
                      f"(max {step1.MAX_OFFSET_UNCERTAINTY_M}), margin over distinct solution {r_best - r_second:.3f} (min {AMBIG_MIN_DR})")
    (out / "registration.json").write_text(json.dumps(res, indent=2))
    with open(out / "heading_scan.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["heading_deg", "best_r", "x", "y"]); w.writerows(sols)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
