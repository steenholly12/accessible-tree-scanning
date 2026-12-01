"""Step 1 - How well does a georeferenced Ouster clip line up with the drone CHM?

WHY (PREREGISTRATION.md section 3): every Ouster-vs-field and fused comparison
assumes the Ouster cloud sits in the right place. The Ouster OS0 has no GNSS,
so it is placed with Arrow 100-surveyed bucket GCPs in QGIS (horizontal only).
This script measures the residual horizontal offset against the drone CHM,
which is independently georeferenced, and classifies it against the frozen
thresholds. It does NOT silently fix anything: the as-georeferenced result
and the data-driven correction are both written out and both reported.

WHAT IT DOES
 1. Reads the Ouster LAS (UTM 10N), converts XY to EPSG:6423 (drone frame).
 2. Builds an Ouster ground surface (2nd percentile of Z per 1 m cell, cells
    with >= 20 points, gaps filled by neighbourhood median) and normalizes
    heights - needed because the clip's Z is still the local SLAM frame.
 3. Rasterizes Ouster max height onto the drone CHM grid (0.25 m).
 4. Shifts the Ouster raster over the drone CHM in 0.25 m steps (+/- search m)
    and records Pearson r over canopy cells (Ouster height > 1.5 m) at each
    shift. Offset = shift with max r (image cross-correlation registration).
 5. Writes: <out>/registration.json, <out>/shift_grid.csv, and
    <out>/ouster_normalized.npz (X, Y, H in EPSG:6423, unshifted) for step 2.

USAGE
  py 01_ouster_drone_registration.py --ouster "<...>/Ouster_F1_clipped_georef_pointcloud.las" \
     --chm "<...>/Rasters/bart_chm_0.25m_clipped.tif" --out ../../results/bartleson/pilots/2026-10-19/bartleson_fp09
"""
import argparse
import json
import warnings
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

# Frozen thresholds (PREREGISTRATION.md section 3) - horizontal residual, metres
REG_PASS_M = 0.60      # Arrow 100 real-time SBAS spec upper bound (30-60 cm)
# MARGINAL ceiling = half the site's median crown radius: slo_common.SITES reg_marginal_m (1.10 Bartleson, 1.68 Arboretum)
# Clip-usability rule (PREREGISTRATION.md 2.5): below this the alignment is not trustworthy
MIN_BEST_R = 0.30
MAX_OFFSET_UNCERTAINTY_M = 1.0


def ouster_ground_normalize(X, Y, Z, cell=1.0, pct=2.0, min_pts=20):
    gi = ((X - X.min()) // cell).astype(int); gj = ((Y - Y.min()) // cell).astype(int)
    G = np.full((gi.max() + 1, gj.max() + 1), np.nan)
    key = gi * 100000 + gj; order = np.argsort(key, kind="stable")
    k_sorted = key[order]; z_sorted = Z[order]
    uniq, start, cnt = np.unique(k_sorted, return_index=True, return_counts=True)
    for k, s, c in zip(uniq, start, cnt):
        if c >= min_pts:
            G[k // 100000, k % 100000] = np.percentile(z_sorted[s:s + c], pct)
    for _ in range(20):                                     # fill gaps
        nan = np.isnan(G)
        if not nan.any():
            break
        pad = np.pad(G, 1, constant_values=np.nan)
        nb = np.stack([pad[a:a + G.shape[0], b:b + G.shape[1]] for a in range(3) for b in range(3)])
        with warnings.catch_warnings():          # all-NaN neighbourhoods are expected far from data
            warnings.simplefilter("ignore", RuntimeWarning)
            fill = np.nanmedian(nb, axis=0)
        G[nan] = fill[nan]
    return Z - G[gi, gj], G


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ouster", required=True); ap.add_argument("--chm", help="drone CHM, 0.25 m (default: the site's chm_025)")
    ap.add_argument("--out", required=True); ap.add_argument("--search", type=float, default=6.0)
    ap.add_argument("--hmax", type=float, default=8.0, help="drop Ouster points above this height (noise)")
    ap.add_argument("--marginal", type=float, help="override the site's MARGINAL ceiling (m)")
    sc.add_site_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    a.chm = a.chm or str(sc.site_value(a.site, "chm_025"))
    a.marginal = a.marginal if a.marginal is not None else sc.site_value(a.site, "reg_marginal_m")

    xyz = sc.read_las_xyz(a.ouster)
    X, Y = sc.utm10_to_ca5(xyz[:, 0], xyz[:, 1]); Z = xyz[:, 2]
    H, G = ouster_ground_normalize(X, Y, Z)
    keep = (H > -0.5) & (H < a.hmax)
    np.savez_compressed(out / "ouster_normalized.npz", X=X[keep], Y=Y[keep], H=H[keep])

    chm = sc.Raster(a.chm)
    r, c = chm.rowcol(X[keep], Y[keep]); r = r.astype(int); c = c.astype(int)
    inside = (r >= 0) & (c >= 0) & (r < chm.a.shape[0]) & (c < chm.a.shape[1])
    flat = r[inside] * chm.a.shape[1] + c[inside]
    o = np.full(chm.a.size, -np.inf); np.maximum.at(o, flat, H[keep][inside])
    o[np.isinf(o)] = np.nan; OC = o.reshape(chm.a.shape)
    r0, r1, c0, c1 = r[inside].min(), r[inside].max() + 1, c[inside].min(), c[inside].max() + 1
    O = OC[r0:r1, c0:c1]; S = int(round(a.search / chm.dx))

    grid = []
    for sr in range(-S, S + 1):
        for scl in range(-S, S + 1):
            if r0 + sr < 0 or c0 + scl < 0:
                continue
            D = chm.a[r0 + sr:r1 + sr, c0 + scl:c1 + scl]
            if D.shape != O.shape:
                continue
            m = np.isfinite(D) & np.isfinite(O) & (O > 1.5)
            if m.sum() < 200:
                continue
            # shifting the drone window by (+sr rows, +scl cols) == moving Ouster by (-sr*dy north, +scl*dx east)
            grid.append(dict(dx_east_m=scl * chm.dx, dy_north_m=-sr * chm.dy, n_cells=int(m.sum()),
                             r=float(np.corrcoef(D[m], O[m])[0, 1]), mean_drone_minus_ouster_m=float((D[m] - O[m]).mean())))
    best = max(grid, key=lambda g: g["r"])
    zero = next(g for g in grid if g["dx_east_m"] == 0 and g["dy_north_m"] == 0)
    offset = float(np.hypot(best["dx_east_m"], best["dy_north_m"]))
    near_best = [g for g in grid if g["r"] >= best["r"] - 0.02]
    spread = float(max(np.hypot(g["dx_east_m"] - best["dx_east_m"], g["dy_north_m"] - best["dy_north_m"]) for g in near_best))

    res = dict(
        ouster_file=str(a.ouster), chm_file=str(a.chm), n_points_used=int(keep.sum()),
        ouster_ground_z_range_local=[float(np.nanmin(G)), float(np.nanmax(G))],
        r_at_zero_shift=zero["r"], best_r=best["r"],
        correction_east_m=best["dx_east_m"], correction_north_m=best["dy_north_m"],
        horizontal_offset_as_georeferenced_m=offset,
        offset_uncertainty_m=spread,
        classification_as_georeferenced=sc.classify(offset, REG_PASS_M, a.marginal,
                                                    (max(offset - spread, 0.0), offset + spread)),
        thresholds_m=dict(pass_max=REG_PASS_M, marginal_max=a.marginal),
        usable_for_ouster_arms=bool(best["r"] >= MIN_BEST_R and spread <= MAX_OFFSET_UNCERTAINTY_M),
        usable_reason=f"best_r {best['r']:.2f} (min {MIN_BEST_R}), uncertainty {spread:.2f} m (max {MAX_OFFSET_UNCERTAINTY_M})",
        note="Offset = shift that maximizes Ouster-vs-drone CHM correlation over canopy cells; "
             "uncertainty = radius of shifts within 0.02 r of the peak.")
    (out / "registration.json").write_text(json.dumps(res, indent=2))
    with open(out / "shift_grid.csv", "w") as f:
        f.write(",".join(grid[0]) + "\n")
        for g in grid:
            f.write(",".join(str(v) for v in g.values()) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
