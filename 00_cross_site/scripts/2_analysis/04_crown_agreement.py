"""Step 4 - Crown width: does the walked Ouster see the same crowns as the drone?

WHY (PREREGISTRATION.md section 6, ERROR_THRESHOLDS.md section 4): there is no
field crown measurement, so this is a cross-sensor AGREEMENT test, not an
accuracy test. The Ouster sees crowns from below, the drone from above; if the
two give the same crown width, crown width is sensor-robust. It does not show
either sensor is correct.

BIAS GUARD: each sensor is segmented independently, with the same code and the
same parameters. The Ouster crown is never cut out with the drone polygon,
because that would build agreement in.

WHAT IT DOES
 1. Rasterizes the corrected Ouster cloud (step-1 shift applied) as max height
    per cell on the drone CHM grid. Window = Ouster extent + 12 m, so drone
    crowns at the clip edge are whole (12 m > lmf radius 2.5 m + max_cr 10 m).
 2. Segments drone and Ouster rasters with the same port of Kara Davis's lidR
    workflow (tree_segmentation_dalponte.ipynb -> dalponte_0.5m): 3x3 median
    smooth, lmf(ws = 5 m, hmin = 2 m), dalponte2016(th_tree 2, th_seed 0.45,
    th_cr 0.55, max_cr 10 m). The port is checked against Kara's own drone
    crowns in port_check.json; if it does not reproduce them, the results are
    not used.
 3. Row azimuth for the footprint = axial circular mean of the field-tree
    nearest-neighbour vectors (PREREGISTRATION 6 step 3), checked against the
    dominant CHM orientation (structure tensor) and by eye in quicklook.png.
 4. Pairs Ouster and drone crowns one-to-one by treetop distance <= 1.10 m
    (half the median crown radius), and links drone crowns to field trees
    (<= 4.0 m, PREREGISTRATION 2.2). Only pairs whose two crowns lie wholly
    inside the Ouster coverage are compared (otherwise the clip edge truncates
    the Ouster crown).
 5. Width = 2nd-98th percentile extent of the crown's cell centres projected on
    the across-row (primary) and along-row axes, plus one cell (cell-edge
    extent). Equivalent-area diameter = 2 sqrt(A / pi). Ouster point-based
    across-row width (points > 1 m) is reported as a sensitivity check.
 6. Agreement (drone = reference): relative RMS difference and Lin's CCC; the
    class is the worse of the two (both must meet a class).

NOT DONE HERE: crown volume (alpha shape) needs the drone point cloud, which is
not in the SharePoint library (GSL E: drive).

USAGE
  py 04_crown_agreement.py --chm "<...>/Rasters/bart_chm_0.5m_clipped.tif" \
     --ouster-dir ../../results/bartleson/1_georeferencing/walks/O01_fp09 --footprint 9 \
     --out ../../results/bartleson/2_analysis/footprints/fp09
"""
import argparse
import csv
import json
import math
import struct
import warnings
import zlib
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

# Kara's drone segmentation (tree_segmentation_dalponte.ipynb, cfg cell) - reused unchanged for both sensors
SMOOTH_K = 3
LMF_WS_M, LMF_HMIN_M = 5.0, 2.0
TH_TREE, TH_SEED, TH_CR, MAX_CR_M = 2.0, 0.45, 0.55, 10.0
BUFFER_M = 12.0
# Kara's tree_heights.csv the port was validated against (input_manifest_2026-10-20; changed upstream 2026-10-21)
PORT_REFERENCE_SHA256 = {"bartleson": "998066e3b28c55c37fe4692867babbb3d04c86b11fb731f9ab367ce7a792ecfa"}
# Frozen rules. Site-specific ones come from slo_common.SITES: crown_pair_max_m (half the median crown radius,
# PREREGISTRATION 3, 6 step 2), match_cap_m (2.2), crown_primary (6 step 3).
TRIM_PCT = (2, 98)        # PREREGISTRATION 6 step 3
POINT_MIN_H = 1.0
# Frozen thresholds (ERROR_THRESHOLDS.md section 4)
REL_PASS, REL_MARGINAL = 10.0, 22.0
CCC_PASS, CCC_MARGINAL = 0.95, 0.90
# Coverage: an Ouster cell counts as observed with >= this many returns
COVER_MIN_PTS = 10
AZIMUTH_CHECK_DEG = 15.0


# ---------------------------------------------------------------- segmentation (port of lidR)
def focal_median(a, k=SMOOTH_K):
    """terra::focal(fun = median, na.rm = TRUE): NA cells are filled when any neighbour has data."""
    p = k // 2
    win = np.lib.stride_tricks.sliding_window_view(np.pad(a, p, constant_values=np.nan), (k, k))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(win, axis=(-2, -1))


def lmf(a, res, ws=LMF_WS_M, hmin=LMF_HMIN_M):
    """lidR::lmf on raster cells: a cell is a treetop if it is >= every cell whose centre lies within
    ws/2 m, and >= hmin. Of equal-height maxima within one window only the first (row-major) is kept."""
    R = ws / 2 / res; Ri = int(math.floor(R))
    offs = [(dr, dc) for dr in range(-Ri, Ri + 1) for dc in range(-Ri, Ri + 1)
            if (dr or dc) and dr * dr + dc * dc <= R * R]
    A = np.where(np.isfinite(a), a, -np.inf); P = np.pad(A, Ri, constant_values=-np.inf)
    wmax = np.full(A.shape, -np.inf)
    for dr, dc in offs:
        np.maximum(wmax, P[Ri + dr:Ri + dr + A.shape[0], Ri + dc:Ri + dc + A.shape[1]], out=wmax)
    cand = np.argwhere((A >= wmax) & (A >= hmin))      # row-major order
    tops = []
    for r, c in cand:
        if not any(A[r2, c2] == A[r, c] and (r2 - r) ** 2 + (c2 - c) ** 2 <= R * R for r2, c2 in tops):
            tops.append((int(r), int(c)))
    return tops


def dalponte2016(a, tops, res):
    """Line-by-line port of lidR's C_dalponte2016 (seeded region growing, 4-neighbour, synchronous
    sweeps in row-major order, border cells never grown; max_cr in pixels as in Kara's notebook)."""
    I = np.where(np.isfinite(a), a, -np.inf); nr, nc = I.shape
    max_cr = math.ceil(MAX_CR_M / res)
    crowns = np.zeros(I.shape, np.int32)
    sr = np.array([t[0] for t in tops]); scol = np.array([t[1] for t in tops])
    for k, (r, c) in enumerate(tops, 1):
        crowns[r, c] = k
    hseed = I[sr, scol].astype(float); s = hseed.copy(); n = np.ones(len(tops))
    grown = True
    while grown:
        grown = False; tmp = crowns.copy()
        rr, cc = np.nonzero(crowns[1:-1, 1:-1])
        for r, c in zip(rr + 1, cc + 1):
            i = crowns[r, c] - 1; hs = hseed[i]
            for a2, b2 in ((r - 1, c), (r, c - 1), (r, c + 1), (r + 1, c)):
                v = I[a2, b2]
                if (v > TH_TREE and v > hs * TH_SEED and v > (s[i] / n[i]) * TH_CR and v <= hs * 1.05
                        and abs(sr[i] - a2) < max_cr and abs(scol[i] - b2) < max_cr and tmp[a2, b2] == 0):
                    tmp[a2, b2] = i + 1; s[i] += v; n[i] += 1; grown = True
        crowns = tmp
    return crowns


def apply_site_segmentation(site):
    """Set the segmentation settings from slo_common.SITES[site]['seg'] (Bartleson = the values above, unchanged;
    Arboretum = setting C, s13 2026-10-22). Module-level so dalponte2016 and importers (04b) see the same values."""
    global SMOOTH_K, LMF_WS_M, LMF_HMIN_M, TH_TREE, TH_SEED, TH_CR, MAX_CR_M
    s = sc.SITES[site]["seg"]
    SMOOTH_K, LMF_WS_M, LMF_HMIN_M = s["smooth_k"], s["ws"], s["hmin"]
    TH_TREE, TH_SEED, TH_CR, MAX_CR_M = s["th_tree"], s["th_seed"], s["th_cr"], s["max_cr"]
    return s


def segment(raw, res):
    # settings passed explicitly: the defaults of focal_median/lmf were bound when the module loaded
    sm = focal_median(raw, SMOOTH_K); tops = lmf(sm, res, ws=LMF_WS_M, hmin=LMF_HMIN_M)
    return sm, tops, dalponte2016(sm, tops, res)


# ---------------------------------------------------------------- geometry helpers
def shift_or(m, fill):
    P = np.pad(m, 1, constant_values=fill)
    return [P[1 + dr:1 + dr + m.shape[0], 1 + dc:1 + dc + m.shape[1]] for dr in (-1, 0, 1) for dc in (-1, 0, 1)]


def dilate(m):
    return np.logical_or.reduce(shift_or(m, False))


def erode(m):
    return np.logical_and.reduce(shift_or(m, False))


def axial_mean_bearing(vx, vy):
    """Axial (direction-free) circular mean of vectors -> compass bearing 0-180 deg, and resultant length R."""
    th = np.arctan2(vy, vx); C, S = np.cos(2 * th).mean(), np.sin(2 * th).mean()
    phi = 0.5 * math.atan2(S, C)                          # math angle from east
    return (90 - math.degrees(phi)) % 180, float(math.hypot(C, S))


def chm_row_bearing(D, res):
    """Row bearing from the CHM: hedge edges give gradients across the row, so the row runs
    perpendicular to the dominant gradient orientation (structure tensor)."""
    A = np.where(np.isfinite(D), D, 0.0)
    gr, gc = np.gradient(A, res); gx, gy = gc, -gr        # east, north
    phi = 0.5 * math.atan2(2 * (gx * gy).sum(), (gx ** 2).sum() - (gy ** 2).sum())
    return (90 - math.degrees(phi + math.pi / 2)) % 180


def axial_diff(a, b):
    d = abs(a - b) % 180
    return min(d, 180 - d)


def widths(x, y, bearing, res):
    b = math.radians(bearing)
    along = x * math.sin(b) + y * math.cos(b); across = x * math.cos(b) - y * math.sin(b)
    ext = lambda p: float(np.percentile(p, TRIM_PCT[1]) - np.percentile(p, TRIM_PCT[0]))
    return ext(across) + res, ext(along) + res


# ---------------------------------------------------------------- outputs
def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[i].tobytes() for i in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def panel(chm, crowns, cover, tops_paired, bearing, centre_rc, scale=4):
    g = np.clip(np.nan_to_num(chm, nan=0.0) / 6.0, 0, 1)
    img = np.repeat((g * 255).astype(np.uint8)[..., None], 3, axis=2)
    edge = crowns != 0
    edge &= np.logical_or.reduce([s != crowns for s in shift_or(crowns, 0)])
    img[edge] = (230, 60, 40)
    cov_edge = cover & ~erode(cover); img[cov_edge] = (40, 160, 230)
    r0, c0 = centre_rc; b = math.radians(bearing)
    for t in np.linspace(-40, 40, 400):                    # row-direction line through the footprint centre
        r, c = int(round(r0 - t * math.cos(b))), int(round(c0 + t * math.sin(b)))
        if 0 <= r < img.shape[0] and 0 <= c < img.shape[1]:
            img[r, c] = (250, 210, 0)
    for r, c in tops_paired:
        img[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2] = (60, 220, 90)
    return np.kron(img, np.ones((scale, scale, 1), np.uint8))


def crown_table(crowns, sm, tops, wx0, wy0, res, bearing):
    rows = []
    for k, (r, c) in enumerate(tops, 1):
        rr, cc = np.nonzero(crowns == k)
        x = wx0 + (cc + 0.5) * res; y = wy0 - (rr + 0.5) * res
        w_across, w_along = widths(x, y, bearing, res)
        rows.append(dict(crown_id=k, top_x=wx0 + (c + 0.5) * res, top_y=wy0 - (r + 0.5) * res,
                         top_row=r, top_col=c, height_m=float(sm[r, c]), n_cells=len(rr),
                         area_m2=len(rr) * res * res, eq_diam_m=2 * math.sqrt(len(rr) * res * res / math.pi),
                         width_across_m=w_across, width_along_m=w_along))
    return rows


def crown_class(s):
    """Both statistics must meet a class: the result is the worse of the two (PREREGISTRATION 6)."""
    a = sc.classify(s["rel_rmse_pct"], REL_PASS, REL_MARGINAL, s["rel_rmse_pct_ci"])
    lo, hi = s["ccc_ci"]
    b = sc.classify(1 - s["ccc"], 1 - CCC_PASS, 1 - CCC_MARGINAL, (1 - hi, 1 - lo))
    order = ["PASS", "MARGINAL", "FAIL", "NOT ESTIMABLE"]
    base = max(a.split(" (")[0], b.split(" (")[0], key=order.index)
    return base + (" (uncertain)" if "(uncertain)" in a + b and base != "NOT ESTIMABLE" else ""), a, b


def port_check(a, X, Y, structures, tops_d, cr_d, wx0, wy0, res):
    """Kara's lidR drone crowns vs this port, inside the Ouster extent (Bartleson; unchanged from 2026-10-20)."""
    kara, drop = [], {s["id"] for s in structures}
    with open(sc.site_value(a.site, "kara_treetops"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            x, y = float(row["x"]), float(row["y"])
            if row["treeID"] not in drop and X.min() <= x <= X.max() and Y.min() <= y <= Y.max():
                kara.append((x, y, float(row["height_m"]), float(row["crown_area_m2"])))
    mine = [(wx0 + (cc + 0.5) * res, wy0 - (rr + 0.5) * res, rr, cc) for rr, cc in tops_d]
    mine = [m for m in mine if X.min() <= m[0] <= X.max() and Y.min() <= m[1] <= Y.max()]
    pm = sc.match_one_to_one([m[:2] for m in mine], [k[:2] for k in kara], 0.3)
    area_diff = [int((cr_d == cr_d[mine[i][2], mine[i][3]]).sum()) * res * res - kara[j][3] for i, j, _ in pm]
    port = dict(n_treetops_port=len(mine), n_treetops_kara=len(kara), n_same_cell=len(pm),
                pct_same_cell=100 * len(pm) / max(len(kara), 1),
                crown_area_diff_m2_median=float(np.median(area_diff)) if area_diff else float("nan"),
                crown_area_identical_pct=100 * float(np.mean(np.abs(area_diff) < 1e-6)) if area_diff else float("nan"),
                rule="Port is accepted if >= 95% of Kara's treetops are reproduced in the same cell and "
                     "the median crown-area difference is 0.")
    port["accepted"] = bool(port["pct_same_cell"] >= 95 and port["crown_area_diff_m2_median"] == 0)
    return port


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chm", help="drone CHM on Kara's segmentation grid (default: the site's chm_050)")
    ap.add_argument("--ouster-dir", required=True, help="step-1 folder: ouster_normalized.npz + registration.json")
    ap.add_argument("--footprint", required=True, help="field footprint number (for row azimuth + field links)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--azimuth-csv", help="default: results/<site>/2_analysis/row_azimuth.csv")
    ap.add_argument("--ouster-min-returns", type=int, default=0,
                    help="SENSITIVITY (s13): Ouster cells with fewer returns above 1 m than this are treated as empty")
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    a.azimuth_csv = a.azimuth_csv or str(sc.site_dirs(a.site)["analysis"] / "row_azimuth.csv")
    structures = sc.non_tree_structures(not a.keep_structures, a.site)
    pair_max, field_match = sc.site_value(a.site, "crown_pair_max_m"), sc.site_value(a.site, "match_cap_m")
    primary = sc.site_value(a.site, "crown_primary")
    seg = apply_site_segmentation(a.site)

    reg = json.loads((Path(a.ouster_dir) / "registration.json").read_text())
    if not reg.get("usable_for_ouster_arms", True):        # PREREGISTRATION 2.5
        raise SystemExit("Clip excluded by the registration-quality rule: " + reg["usable_reason"])
    P = dict(np.load(Path(a.ouster_dir) / "ouster_normalized.npz"))
    X = P["X"] + reg["correction_east_m"]; Y = P["Y"] + reg["correction_north_m"]; H = P["H"]
    keep = ~sc.structure_points(X, Y, H, structures); X, Y, H = X[keep], Y[keep], H[keep]

    chm = sc.mask_raster_structures(sc.Raster(a.chm) if a.chm else sc.chm_050_raster(a.site), structures); res = chm.dx
    rmin = max(int((chm.y0 - (Y.max() + BUFFER_M)) // res), 0); rmax = min(int((chm.y0 - (Y.min() - BUFFER_M)) // res) + 1, chm.a.shape[0])
    cmin = max(int((X.min() - BUFFER_M - chm.x0) // res), 0); cmax = min(int((X.max() + BUFFER_M - chm.x0) // res) + 1, chm.a.shape[1])
    D = chm.a[rmin:rmax, cmin:cmax]; wx0 = chm.x0 + cmin * res; wy0 = chm.y0 - rmin * res

    # 1. Ouster raster (max height) + coverage on the same grid
    r = ((wy0 - Y) // res).astype(int); c = ((X - wx0) // res).astype(int)
    flat = r * D.shape[1] + c
    O = np.full(D.size, -np.inf); np.maximum.at(O, flat, H); O[np.isinf(O)] = np.nan; O = O.reshape(D.shape)
    cnt = np.bincount(flat, minlength=D.size).reshape(D.shape)
    if a.ouster_min_returns:          # s13 sensitivity: sparse crown-edge cells keep only their below-crown height
        hi = H > POINT_MIN_H
        n_hi = np.bincount(flat[hi], minlength=D.size).reshape(D.shape)
        low = np.full(D.size, -np.inf); np.maximum.at(low, flat[~hi], H[~hi]); low[np.isinf(low)] = np.nan
        sparse = (n_hi > 0) & (n_hi < a.ouster_min_returns)
        O = np.where(sparse, low.reshape(D.shape), O)
    cover = erode(erode(dilate(cnt >= COVER_MIN_PTS)))     # close 1-cell holes, then step 1 cell in from the edge
    O = np.where(dilate(cnt >= COVER_MIN_PTS), O, np.nan)  # no Ouster crown can grow outside what it saw

    # 2. Segment both sensors with the same code
    sm_d, tops_d, cr_d = segment(D, res)
    sm_o, tops_o, cr_o = segment(O, res)

    # Port check against Kara's lidR crowns, inside the Ouster extent (window edges are >= 12 m away)
    if sc.SITES[a.site].get("kara_treetops_is_port"):
        port = dict(accepted=True, skipped=True, settings=seg,
                    rule="No Kara lidR crowns at this site: its drone treetops are made by this same port "
                         "(0_setup/arboretum_drone_treetops.py), so comparing them would be circular. The port itself "
                         "was validated at Bartleson (port_check.json there; s13 2026-10-20).")
    elif sc.sha256_file(sc.site_value(a.site, "kara_treetops")) != PORT_REFERENCE_SHA256.get(a.site):
        # Kara re-ran her segmentation on 2026-10-21 (window 4.25 m, treetops capped at 7 m), so her live file is no longer
        # the reference this port was validated against (s13 2026-10-22). Comparing with it would test her new settings,
        # not the port. The port's validation stands: 100% of treetops in the same cell, crown-area difference 0, in every
        # run up to commit a209200 (2026-10-21 17:45).
        port = dict(accepted=True, skipped=True, settings=seg, reference_sha256_validated=PORT_REFERENCE_SHA256.get(a.site),
                    rule="Reference changed upstream after validation; port validated 2026-10-20/21 against the frozen "
                         "reference (input_manifest_2026-10-20). Code and settings unchanged since.")
    else:
        port = port_check(a, X, Y, structures, tops_d, cr_d, wx0, wy0, res)
        port["settings"] = seg
    (out / "port_check.json").write_text(json.dumps(port, indent=2))

    # 3. Row azimuth for this footprint
    ft = [t for t in sc.field_trees(a.site, a.field_frame) if t["footprint"] == str(a.footprint) and np.isfinite(t["x"])]
    fxy = np.array([[t["x"], t["y"]] for t in ft])
    dd = np.hypot(*(fxy[:, None, :] - fxy[None, :, :]).transpose(2, 0, 1)); np.fill_diagonal(dd, np.inf)
    nn = fxy[dd.argmin(1)] - fxy
    bearing, Rlen = axial_mean_bearing(nn[:, 0], nn[:, 1])
    cx, cy = fxy.mean(0); cr0, cc0 = int((wy0 - cy) // res), int((cx - wx0) // res); h = int(15 / res)
    chm_bearing = chm_row_bearing(D[max(cr0 - h, 0):cr0 + h, max(cc0 - h, 0):cc0 + h], res)
    az = dict(footprint=str(a.footprint), n_trees=len(ft), bearing_field_nn_deg=round(bearing, 1),
              resultant_length=round(Rlen, 3), bearing_chm_deg=round(chm_bearing, 1),
              diff_deg=round(axial_diff(bearing, chm_bearing), 1),
              check=("OK" if axial_diff(bearing, chm_bearing) <= AZIMUTH_CHECK_DEG else "CHECK BY EYE"),
              used_deg=round(bearing, 1), source="field NN axial mean (PREREGISTRATION 6 step 3)")
    old = []
    if Path(a.azimuth_csv).exists():
        with open(a.azimuth_csv) as f:
            old = [row for row in csv.DictReader(f) if row["footprint"] != az["footprint"]]
    with open(a.azimuth_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(az)); w.writeheader(); w.writerows(sorted(old + [az], key=lambda q: sc.fp_key(q["footprint"])))

    # 4. Crown tables, pairing, field links
    td = crown_table(cr_d, sm_d, tops_d, wx0, wy0, res, bearing)
    to = crown_table(cr_o, sm_o, tops_o, wx0, wy0, res, bearing)
    for rows, cr in ((td, cr_d), (to, cr_o)):
        for q in rows:
            q["inside_coverage"] = bool(cover[cr == q["crown_id"]].all())
    pairs = sc.match_one_to_one([(q["top_x"], q["top_y"]) for q in td], [(q["top_x"], q["top_y"]) for q in to], pair_max)
    flinks = {i: (ft[j]["label"], dist) for i, j, dist in
              sc.match_one_to_one([(q["top_x"], q["top_y"]) for q in td], fxy, field_match)}

    # Ouster point-based across-row width (sensitivity: the plan's wording is "points > 1 m")
    keep = (H > POINT_MIN_H) & (r >= 0) & (c >= 0) & (r < D.shape[0]) & (c < D.shape[1])
    lab_pts = np.zeros(len(H), np.int32); lab_pts[keep] = cr_o[r[keep], c[keep]]

    prs = []
    for i, j, dist in pairs:
        qd, qo = td[i], to[j]
        if not (qd["inside_coverage"] and qo["inside_coverage"]):
            continue
        m = lab_pts == qo["crown_id"]
        w_pts = widths(X[m], Y[m], bearing, 0.0)[0] if m.sum() >= 20 else float("nan")
        lab, fdist = flinks.get(i, ("", float("nan")))
        prs.append(dict(drone_crown=qd["crown_id"], ouster_crown=qo["crown_id"], top_dist_m=dist,
                        field_label=lab, field_dist_m=fdist,
                        h_drone=qd["height_m"], h_ouster=qo["height_m"],
                        across_drone=qd["width_across_m"], across_ouster=qo["width_across_m"],
                        along_drone=qd["width_along_m"], along_ouster=qo["width_along_m"],
                        eqd_drone=qd["eq_diam_m"], eqd_ouster=qo["eq_diam_m"], across_ouster_points=w_pts))
    for name, rows in (("crowns_drone.csv", td), ("crowns_ouster.csv", to), ("crown_pairs.csv", prs)):
        if rows:
            with open(out / name, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # 5-6. Agreement
    n_d_in = sum(q["inside_coverage"] for q in td); n_o_in = sum(q["inside_coverage"] for q in to)
    np.savez_compressed(out / "crown_labels.npz", crowns_drone=cr_d, crowns_ouster=cr_o, cover=cover, wx0=wx0, wy0=wy0, res=res)
    summary = dict(site=a.site, footprint=str(a.footprint), primary_metric=primary, grid_m=res, row_azimuth=az, port_check=port,
                   n_drone_crowns_in_coverage=n_d_in, n_ouster_crowns_in_coverage=n_o_in, n_pairs=len(prs),
                   pct_drone_crowns_paired=100 * len(prs) / max(n_d_in, 1),
                   pct_ouster_crowns_paired=100 * len(prs) / max(n_o_in, 1),
                   metrics={}, volume="NOT COMPUTED: needs the drone point cloud (GSL E: drive)")
    arr = lambda k, sub=None: np.array([p[k] for p in (sub or prs)], float)
    linked = [p for p in prs if p["field_label"]]
    tag = lambda m: m + " (PRIMARY)" if m == primary else m
    for metric, kd, ko, sub in ((tag("across_row_width"), "across_drone", "across_ouster", None),
                                ("along_row_width", "along_drone", "along_ouster", None),
                                (tag("equivalent_area_diameter"), "eqd_drone", "eqd_ouster", None),
                                ("across_row_width, Ouster from points", "across_drone", "across_ouster_points", None),
                                ("across_row_width, field-linked crowns only", "across_drone", "across_ouster", linked),
                                ("crown_height (context)", "h_drone", "h_ouster", None)):
        if len(sub if sub is not None else prs) < 3:
            summary["metrics"][metric] = "NOT ESTIMABLE (n < 3)"; continue
        s = sc.agreement_stats(arr(kd, sub), arr(ko, sub))
        s["agreement_class"], s["class_rel_rmse"], s["class_ccc"] = crown_class(s)
        summary["metrics"][metric] = s
    if not port["accepted"]:
        summary["WARNING"] = "Port check failed - do not report these results until the segmentation port is fixed."
    (out / "crown_summary.json").write_text(json.dumps(summary, indent=2))

    centre = (cr0, cc0)
    pd_rc = [(td[p["drone_crown"] - 1]["top_row"], td[p["drone_crown"] - 1]["top_col"]) for p in prs]
    po_rc = [(to[p["ouster_crown"] - 1]["top_row"], to[p["ouster_crown"] - 1]["top_col"]) for p in prs]
    gap = np.full((D.shape[0] * 4, 8, 3), 255, np.uint8)
    write_png(out / "quicklook.png", np.concatenate([panel(sm_d, cr_d, cover, pd_rc, bearing, centre), gap,
                                                     panel(sm_o, cr_o, cover, po_rc, bearing, centre)], axis=1))

    print(json.dumps(port, indent=1)); print("row azimuth:", az)
    print(f"crowns in coverage: drone {n_d_in}, Ouster {n_o_in}; pairs {len(prs)}")
    print(f"{'metric':45s} {'n':>3s} {'bias':>6s} {'RMSE':>5s} {'rel%':>5s} {'CCC':>5s}  class")
    for k, s in summary["metrics"].items():
        if isinstance(s, str):
            print(f"{k:45s} {s}"); continue
        print(f"{k:45s} {s['n']:3d} {s['bias']:6.2f} {s['rmse']:5.2f} {s['rel_rmse_pct']:5.1f} {s['ccc']:5.2f}  {s['agreement_class']}")


if __name__ == "__main__":
    main()
