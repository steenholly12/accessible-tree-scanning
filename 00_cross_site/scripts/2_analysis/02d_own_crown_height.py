"""Step 2d - Own-crown tree heights: crown ownership instead of a search circle (s13 2026-11-16; ADOPTED as the primary
height arm by the author on 2026-11-16, post hoc; the registered search-circle result is reported beside it).

WHY: the 11/16 Kara reconciliation showed the Arboretum height error is dominated by crown attribution: the
"highest point within the height radius of the trunk" (4.1) often lands on a taller neighbour's crown, and the 02c
overtopped flag misses 10 such trees (two trees sharing one crown, unsurveyed neighbours, trunks in canopy gaps,
search circles spilling into the next crown). Standard practice in field-to-lidar tree linking is one-to-one
tree <-> crown matching, with unmatched field trees counted as omissions (Kaartinen et al. 2012; Eysn et al. 2015).
Understory (overtopped) trees are mostly NOT observable from above (detection < 50% vs ~90% for overstory), so the
honest drone answer for them is "not observed", not a lower number.

RULE (positions and crowns only; field heights are never used):
  crowns   04's drone crowns (crown_labels.npz 'crowns_drone', crowns_drone.csv top_x/top_y/eq_diam_m)
  owner    the crown containing a trunk (or with its edge within EDGE_TOL_M) is a candidate for that trunk; each
           crown is owned by the candidate trunk nearest its treetop, one-to-one
  sanity   the treetop must lie within max(crown radius, MIN_LEAN_M) of the owner's trunk (lean tolerance);
           otherwise the crown belongs to someone else (e.g. an unsurveyed neighbour) and the tree is unowned
  heights  drone  = treetop height of the owned crown (max of the 0.25 m CHM inside the crown)
           Ouster = several top definitions inside the owned crown, for comparison (see TOPS)
  unowned  status 'not visible from above' (shares a crown with a tree nearer its top, under no crown, or the
           crown top is too far away): excluded from the height accuracy, counted in completeness
OUTPUT: <site analysis>/own_crown/own_crown_per_tree.csv, own_crown_summary.json
ADOPTED SETTINGS (s13 2026-11-16): --ambig-m 1.0, --erode-m 0.5, crown AND radius, Ouster top = ADOPTED_OUSTER_TOP.
Per footprint it also writes footprints/fpNN/own_crown.csv (label, own_status, h_drone_own, h_ouster_own), which
pool_results.py pools as the primary height arm.
USAGE:  py 02d_own_crown_height.py --site arboretum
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

EDGE_TOL_M = 0.5      # trunk may sit up to one 0.5 m crown-grid cell outside its crown (position + grid error)
MIN_LEAN_M = 1.0      # smallest lean tolerance (small crowns)
VOX = 0.25            # noise-filter voxel (m)
ADOPTED_OUSTER_TOP = "ivf3_max"   # isolated-voxel filter (0.25 m voxels with >= 3 returns), then the highest point


def ouster_tops(H, X, Y):
    """Top definitions on the points inside one crown."""
    h = np.sort(H)
    out = dict(p90=float(np.percentile(h, 90)), p95=float(np.percentile(h, 95)), p99=float(np.percentile(h, 99)),
               p995=float(np.percentile(h, 99.5)), p999=float(np.percentile(h, 99.9)),
               k5=float(h[-5]) if len(h) >= 5 else float("nan"), k20=float(h[-20]) if len(h) >= 20 else float("nan"),
               max=float(h[-1]))
    # isolated-voxel filter: keep points whose 0.25 m voxel holds >= 3 returns, then take the max
    v = np.stack([np.floor(X / VOX), np.floor(Y / VOX), np.floor(H / VOX)], 1).astype(np.int64)
    _, inv, cnt = np.unique(v, axis=0, return_inverse=True, return_counts=True)
    keep = cnt[inv.ravel()] >= 3
    out["ivf3_max"] = float(H[keep].max()) if keep.any() else float("nan")
    # highest 0.25 m column whose top 0.25 m layer holds >= 5 returns (cell-based, density-independent in rule)
    out["n_points"] = int(len(h))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap)
    ap.add_argument("--ambig-m", type=float, default=1.0, help="ambiguity margin (m); 0 = nearest trunk always owns")
    ap.add_argument("--erode-m", type=float, default=0.5, help="shrink crowns by this much before reading the Ouster (m)")
    ap.add_argument("--no-within-radius", dest="within_radius", action="store_false",
                    help="read the whole crown instead of crown AND site height radius (adopted default: within radius)")
    ap.add_argument("--tag", default="", help="output subfolder suffix for variants")
    a = ap.parse_args()
    D = sc.site_dirs(a.site); chm = sc.Raster(sc.site_value(a.site, "chm_025")); Rh = sc.site_value(a.site, "height_radius_m")
    trees = [t for t in sc.field_trees(a.site, a.field_frame) if np.isfinite(t["x"])]
    walkdir = D["walks"]
    rows = []
    for name, fp, _, _, has_field, _ in rs.walks(a.site):
        if not has_field:
            continue
        fd = D["analysis"] / "footprints" / sc.fp_dir_name(fp)
        if not (fd / "crown_labels.npz").exists():
            print(f"fp{fp}: no 04 output, skipped"); continue
        L = np.load(fd / "crown_labels.npz"); G, x0, y0, res = L["crowns_drone"], float(L["wx0"]), float(L["wy0"]), float(L["res"])
        C = {int(r["crown_id"]): r for r in csv.DictReader(open(fd / "crowns_drone.csv"))}
        mine = [t for t in trees if t["footprint"] == fp]
        # candidate crowns per trunk: crown under the trunk, else any crown within EDGE_TOL_M
        k = int(math.ceil(EDGE_TOL_M / res))
        cand = {}
        for i, t in enumerate(mine):
            r_, c_ = int((y0 - t["y"]) // res), int((t["x"] - x0) // res)
            ids = set()
            if 0 <= r_ < G.shape[0] and 0 <= c_ < G.shape[1] and G[r_, c_] > 0:
                ids.add(int(G[r_, c_]))
            else:
                win = G[max(r_ - k, 0):r_ + k + 1, max(c_ - k, 0):c_ + k + 1]
                ids |= {int(v) for v in np.unique(win) if v > 0}
            cand[i] = ids & set(C)
        # ownership: each crown -> nearest candidate trunk to its treetop; one-to-one (closest pairs first)
        pairs = []
        for i, ids in cand.items():
            for cid in ids:
                d = math.hypot(float(C[cid]["top_x"]) - mine[i]["x"], float(C[cid]["top_y"]) - mine[i]["y"])
                pairs.append((d, i, cid))
        # ownership per crown: nearest candidate trunk to the treetop; AMBIGUOUS if the runner-up trunk is within
        # a.ambig_m of the same distance (the combined position uncertainty): then nobody owns it
        by_crown = {}
        for d, i, cid in pairs:
            by_crown.setdefault(cid, []).append((d, i))
        own, ambiguous = {}, set()
        for cid, lst in by_crown.items():
            lst.sort()
            if len(lst) >= 2 and a.ambig_m > 0 and lst[1][0] - lst[0][0] < a.ambig_m:
                ambiguous |= {i for _, i in lst}; continue
            d, i = lst[0]
            lean = max(float(C[cid]["eq_diam_m"]) / 2, MIN_LEAN_M)
            if d <= lean and (i not in own or d < own[i][1]):
                own[i] = (cid, d)
        # Ouster points for this footprint's walk
        P = None
        if walkdir is not None and (walkdir / name / "ouster_normalized.npz").exists():
            Z = np.load(walkdir / name / "ouster_normalized.npz"); reg = json.loads((walkdir / name / "registration.json").read_text())
            P = (Z["X"] + reg["correction_east_m"], Z["Y"] + reg["correction_north_m"], Z["H"])
        for i, t in enumerate(mine):
            row = dict(label=t["label"], footprint=fp, h_field=t["h_field"], status="", crown_id="", top_dist_m="", h_drone_own="")
            if i not in own:
                row["status"] = ("ambiguous shared crown" if i in ambiguous else
                                 "not visible from above" if cand[i] else "no crown at trunk")
                rows.append(row); continue
            cid, d = own[i]
            m = G == cid
            for _ in range(int(round(a.erode_m / res))):      # shrink the crown by the placement uncertainty (Ouster only)
                m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
            if not m.any():
                m = G == cid
            rr, cc = np.nonzero(m)
            cx, cy = x0 + (cc + 0.5) * res, y0 - (rr + 0.5) * res
            # drone = highest RAW 0.25 m CHM cell inside the (unshrunk) crown, the same "highest point" as 4.1
            fr, fc = np.nonzero(G == cid)
            sub = np.array([[0.25, 0.25], [0.25, 0.75], [0.75, 0.25], [0.75, 0.75]])
            px = (x0 + (fc[:, None] + sub[None, :, 1]) * res).ravel(); py_ = (y0 - (fr[:, None] + sub[None, :, 0]) * res).ravel()
            R_, C_ = chm.rowcol(px, py_); R_, C_ = np.floor(R_).astype(int), np.floor(C_).astype(int)
            okc = (R_ >= 0) & (C_ >= 0) & (R_ < chm.a.shape[0]) & (C_ < chm.a.shape[1])
            if a.within_radius:                                # crown AND the site height radius (4.1 restricted to own crown)
                okc &= (px - t["x"]) ** 2 + (py_ - t["y"]) ** 2 <= Rh ** 2
            vals = chm.a[R_[okc], C_[okc]]
            h_raw = float(np.nanmax(vals)) if okc.any() and np.isfinite(vals).any() else float("nan")
            row.update(status="own crown", crown_id=cid, top_dist_m=round(d, 2), h_drone_own=h_raw,
                       h_drone_seed=float(C[cid]["height_m"]))
            if P is not None:
                X, Y, H = P
                # points inside the crown: grid lookup
                ci = ((X - x0) // res).astype(np.int64); ri = ((y0 - Y) // res).astype(np.int64)
                bb = (ri >= rr.min()) & (ri <= rr.max()) & (ci >= cc.min()) & (ci <= cc.max())
                if bb.any():
                    sel = np.nonzero(bb)[0]; sel = sel[m[ri[sel], ci[sel]]]
                    if a.within_radius:
                        sel = sel[(X[sel] - t["x"]) ** 2 + (Y[sel] - t["y"]) ** 2 <= Rh ** 2]
                    if len(sel) >= 50:
                        for kname, v in ouster_tops(H[sel], X[sel], Y[sel]).items():
                            row["ou_" + kname] = v
            rows.append(row)
    # per-footprint file for pool_results (primary height arm)
    if not a.tag:
        for fp in sorted({r["footprint"] for r in rows}, key=sc.fp_key):
            with open(D["analysis"] / "footprints" / sc.fp_dir_name(fp) / "own_crown.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["label", "own_status", "h_drone_own", "h_ouster_own"])
                for r in rows:
                    if r["footprint"] == fp:
                        w.writerow([r["label"], r["status"], r["h_drone_own"], r.get("ou_" + ADOPTED_OUSTER_TOP, "")])
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k.startswith("ou_"), k))
    out = D["analysis"] / ("own_crown" + a.tag); out.mkdir(parents=True, exist_ok=True)
    with open(out / "own_crown_per_tree.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    pilots = set(sc.SITES[a.site].get("pilot_footprints", ()))

    def stats(a_, b_, rr):
        e = [float(r[a_]) - float(r[b_]) for r in rr if r.get(a_) not in ("", None) and r.get(b_) not in ("", None)
             and math.isfinite(float(r[a_])) and math.isfinite(float(r[b_]))]
        if not e:
            return dict(n=0)
        return dict(n=len(e), bias=round(st.mean(e), 3), rmse=round(math.sqrt(st.mean([x * x for x in e])), 3),
                    n_abs_gt_3m=sum(abs(x) > 3 for x in e))
    pool = [r for r in rows if r["footprint"] not in pilots]
    own_rows = [r for r in pool if r["status"] == "own crown"]
    summ = dict(site=a.site, pilot_excluded=sorted(pilots), n_trees=len(pool), n_own_crown=len(own_rows),
                status_counts={s: sum(r["status"] == s for r in pool) for s in {r["status"] for r in pool}},
                drone_own_vs_field=stats("h_drone_own", "h_field", own_rows), drone_seed_vs_field=stats("h_drone_seed", "h_field", own_rows))
    for kname in ["p90", "p95", "p99", "p995", "p999", "k20", "k5", "max", "ivf3_max"]:
        summ[f"ouster_{kname}_vs_drone_own"] = stats("ou_" + kname, "h_drone_own", own_rows)
        summ[f"ouster_{kname}_vs_field"] = stats("ou_" + kname, "h_field", own_rows)
    (out / "own_crown_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
