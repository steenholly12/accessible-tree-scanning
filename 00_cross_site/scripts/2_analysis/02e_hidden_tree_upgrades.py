"""Step 2e - Two upgrades for trees that 02d leaves unmeasured (s13 2026-11-16; SENSITIVITY, post hoc, rules fixed
before running; never used to change the primary arm without an author decision).

Input: 02d's own_crown/own_crown_per_tree.csv. Only trees WITHOUT their own crown are touched.

UPGRADE A - split merged drone crowns with tree tops (drone, from above)
  For each 04 drone crown that holds >= 1 unowned trunk (status 'ambiguous shared crown' or 'not visible from above'):
  local maxima of the RAW 0.25 m CHM inside the crown (a cell is a top if it is the highest within PEAK_R_M and
  >= 2 m), then tops <-> ALL field trunks inside the crown, one-to-one nearest first (cap = site height radius).
  A top is AMBIGUOUS (no owner) if the runner-up trunk is within AMBIG_M of the same distance. A top already
  owned in 02d keeps its owner. Height = the top's CHM value. Trees with no top: unchanged status.

UPGRADE B - hidden understory trees seen from below (Ouster)
  For each unowned trunk in a walked plot: Ouster returns within COL_R_M of the trunk, counted in 0.5 m layers
  from 1.0 m up. Running maximum M of the layer counts below. A GAP starts at the first layer whose count and the
  next layer's count are both < GAP_FRAC x M (1.0 m of near-empty space) AND a layer above the gap is again
  >= GAP_FRAC x M (an overtopping crown exists above). Understory height = top of the last layer below the gap.
  No such gap: 'cannot separate from the crown above'. Field heights are never used.

OUTPUT: <site>/results/2_analysis/own_crown_upgrades/upgrades_per_tree.csv, upgrades_summary.json
USAGE:  py 02e_hidden_tree_upgrades.py --site arboretum
"""
import argparse
import csv
import json
import math
import os  # noqa: E402
import statistics as st
import sys  # noqa: E402

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site as rs  # noqa: E402

PEAK_R_M = 1.5     # local-maximum window radius (3 m window, as in the 11/16 single-tree test)
AMBIG_M = 1.0      # same ambiguity margin as 02d
COL_R_M = 1.0      # Ouster column radius around the trunk
LAYER_M = 0.5
GAP_FRAC = 0.10


def upgrade_a(site, trees, own):
    D = sc.site_dirs(site); chm = sc.Raster(sc.site_value(site, "chm_025")); cap = sc.site_value(site, "height_radius_m")
    out = {}
    for name, fp, _, _, has_field, _ in rs.walks(site):
        if not has_field:
            continue
        fd = D["analysis"] / "footprints" / sc.fp_dir_name(fp)
        if not (fd / "crown_labels.npz").exists():
            continue
        L = np.load(fd / "crown_labels.npz"); G, x0, y0, res = L["crowns_drone"], float(L["wx0"]), float(L["wy0"]), float(L["res"])
        mine = [t for t in trees if t["footprint"] == fp]
        cid_of = {}
        for t in mine:
            r_, c_ = int((y0 - t["y"]) // res), int((t["x"] - x0) // res)
            cid_of[t["label"]] = int(G[r_, c_]) if 0 <= r_ < G.shape[0] and 0 <= c_ < G.shape[1] else 0
        for cid in sorted({c for lab, c in cid_of.items() if c > 0 and own.get(lab, {}).get("status") != "own crown"}):
            trunks = [t for t in mine if cid_of[t["label"]] == cid]
            rr, cc = np.nonzero(G == cid)
            xs = np.arange(x0 + rr.size * 0 + cc.min() * res, x0 + (cc.max() + 1) * res, 0.25) + 0.125
            ys = np.arange(y0 - (rr.max() + 1) * res, y0 - rr.min() * res, 0.25) + 0.125
            gx, gy = np.meshgrid(xs, ys)
            R_, C_ = chm.rowcol(gx.ravel(), gy.ravel()); R_, C_ = np.floor(R_).astype(int), np.floor(C_).astype(int)
            ok = (R_ >= 0) & (C_ >= 0) & (R_ < chm.a.shape[0]) & (C_ < chm.a.shape[1])
            v = np.full(gx.size, np.nan); v[ok] = chm.a[R_[ok], C_[ok]]; v = v.reshape(gx.shape)
            gi = np.floor((y0 - gy) / res).astype(int).clip(0, G.shape[0] - 1); gj = np.floor((gx - x0) / res).astype(int).clip(0, G.shape[1] - 1)
            v = np.where(G[gi, gj] == cid, v, np.nan)
            k = int(round(PEAK_R_M / 0.25)); peaks = []
            for i in range(v.shape[0]):
                for j in range(v.shape[1]):
                    h = v[i, j]
                    if np.isfinite(h) and h >= 2 and h >= np.nanmax(v[max(i - k, 0):i + k + 1, max(j - k, 0):j + k + 1]):
                        peaks.append((gx[i, j], gy[i, j], float(h)))
            pairs = sorted((math.hypot(p[0] - t["x"], p[1] - t["y"]), ti, pi) for ti, t in enumerate(trunks) for pi, p in enumerate(peaks))
            used_t, used_p = set(), set()
            for d, ti, pi in pairs:
                if d > cap or ti in used_t or pi in used_p:
                    continue
                ds = sorted(math.hypot(peaks[pi][0] - t["x"], peaks[pi][1] - t["y"]) for t in trunks)
                used_p.add(pi)
                if len(ds) >= 2 and ds[1] - ds[0] < AMBIG_M:
                    continue                                   # ambiguous top: nobody gets it
                used_t.add(ti)
                lab = trunks[ti]["label"]
                if own.get(lab, {}).get("status") != "own crown":
                    out[lab] = dict(a_status="own top after split", a_height=peaks[pi][2], a_top_dist_m=round(d, 2), a_n_peaks=len(peaks))
    return out


def upgrade_b(site, trees, own):
    D = sc.site_dirs(site); out = {}
    for name, fp, _, _, has_field, _ in rs.walks(site):
        if not has_field or not (D["walks"] / name / "ouster_normalized.npz").exists():
            continue
        Z = np.load(D["walks"] / name / "ouster_normalized.npz"); reg = json.loads((D["walks"] / name / "registration.json").read_text())
        X, Y, H = Z["X"] + reg["correction_east_m"], Z["Y"] + reg["correction_north_m"], Z["H"]
        for t in [t for t in trees if t["footprint"] == fp and own.get(t["label"], {}).get("status", "own crown") != "own crown"]:
            m = (X - t["x"]) ** 2 + (Y - t["y"]) ** 2 <= COL_R_M ** 2
            h = H[m & (H >= 1.0)]
            if h.size < 50:
                out[t["label"]] = dict(b_status="too few Ouster returns"); continue
            edges = np.arange(1.0, h.max() + LAYER_M, LAYER_M); c, _ = np.histogram(h, edges)
            res = dict(b_status="cannot separate from the crown above")
            for i in range(1, len(c) - 2):
                M = c[:i].max()
                if c[i] < GAP_FRAC * M and c[i + 1] < GAP_FRAC * M and (c[i + 2:] >= GAP_FRAC * M).any():
                    res = dict(b_status="understory top below a gap", b_height=float(edges[i]), b_gap_from_m=float(edges[i]))
                    break
            out[t["label"]] = res
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site)
    own = {r["label"]: r for r in csv.DictReader(open(D["analysis"] / "own_crown" / "own_crown_per_tree.csv"))}
    trees = [t for t in sc.field_trees(a.site, a.field_frame) if np.isfinite(t["x"])]
    A, B = upgrade_a(a.site, trees, own), upgrade_b(a.site, trees, own)
    pilots = set(sc.SITES[a.site].get("pilot_footprints", ()))
    rows = []
    for lab, o in own.items():
        if o["status"] == "own crown":
            continue
        rows.append(dict(label=lab, footprint=o["footprint"], h_field=o["h_field"], status_02d=o["status"], **A.get(lab, {}), **B.get(lab, {})))
    out = D["analysis"] / "own_crown_upgrades"; out.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "upgrades_per_tree.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

    def stats(key, rr):
        e = [float(r[key]) - float(r["h_field"]) for r in rr if r.get(key) not in (None, "") and r["h_field"] not in ("", "nan")]
        return dict(n=len(e), bias=round(st.mean(e), 2), rmse=round(math.sqrt(st.mean([x * x for x in e])), 2),
                    n_abs_gt_2m=sum(abs(x) > 2 for x in e)) if e else dict(n=0)
    pool = [r for r in rows if r["footprint"] not in pilots]
    summ = dict(site=a.site, n_unowned=len(pool),
                upgrade_a=dict(n_gained=sum("a_height" in r for r in pool), vs_field=stats("a_height", pool)),
                upgrade_b=dict(n_gained=sum("b_height" in r for r in pool), vs_field=stats("b_height", pool),
                               status_counts={s: sum(r.get("b_status") == s for r in pool) for s in {r.get("b_status") for r in pool}}))
    (out / "upgrades_summary.json").write_text(json.dumps(summ, indent=1, default=str))
    print(json.dumps(summ, indent=1, default=str))
    for r in pool:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
