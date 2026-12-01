"""Step 6c - Stem diameter from a stacked-slice cylinder (exploratory, post hoc; s13 2026-11-10).

WHY: 06 fits one circle in one 10 cm slice at DBH height. At the Arboretum that slice is often dominated by foliage
and twigs (06b pictures): small stems get a circle around the foliage, multi-stem trunks a circle around one part.
A trunk is a vertical tube: the same circle repeats slice after slice with centres on one (possibly leaning) axis,
while clutter changes from slice to slice. Requiring that vertical consistency is the standard TLS fix
(stacked circles / cylinder fitting, e.g. Liang et al. 2012; Olofsson et al. 2014). 06 stays the registered method.

WHAT IT DOES (rules fixed before running)
 1. Band: the site's cylinder band (Arboretum 0.8-1.8 m = DBH height +/- 0.5 m; Bartleson 0.05-0.35 m, below the
    first branches), cut in 10 cm slices; Ouster points within 0.6 m of the field position (datum-corrected).
 2. Per slice: 06's RANSAC + Kasa circle (local coordinates, seed 20261019). A slice circle is usable if it has
    >= 10 inliers, >= 90 deg of arc and diameter <= 100 cm.
 3. Axis: RANSAC over pairs of usable slices; the axis is the line through their centres; a slice agrees if its
    centre is within 5 cm of the axis at its height and its radius within 30% of the pair's mean. Lean <= 20 deg.
    The axis with most agreeing slices wins (ties: smaller radius spread). >= 5 agreeing slices needed.
 4. Diameter: the agreeing slices' inlier points are shifted onto a vertical axis (lean removed) and one circle is
    fitted to all of them (RANSAC + Kasa). Gates: >= 30 inliers, >= 120 deg arc, 5-100 cm. Otherwise NOT DETECTED.
 Classes vs tape as 06 (RMSE PASS <= 2 cm, MARGINAL 2-4 cm, FAIL > 4 cm; completeness 90 / 70 %).

OUTPUT: footprints/fpNN/dbh_cylinder_per_tree.csv, pooled/dbh_cylinder_summary.json (non-pilot plots pooled)
USAGE:  py 06c_stem_dbh_cylinder.py --site arboretum
"""
import argparse
import csv
import importlib.util
import json
import math
import os  # noqa: E402
import sys  # noqa: E402
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site as rs  # noqa: E402

spec = importlib.util.spec_from_file_location("dbh", Path(__file__).with_name("06_stem_dbh.py"))
dbh = importlib.util.module_from_spec(spec); spec.loader.exec_module(dbh)

BAND_M = {"arboretum": (0.8, 1.8), "bartleson": (0.05, 0.35)}
SLICE_M = 0.10
SLICE_MIN_INL, SLICE_MIN_ARC, RMAX = 10, 90.0, dbh.DIAM_RANGE_CM[1] / 200
AXIS_TOL_M, R_TOL, MAX_LEAN_DEG, MIN_SLICES = 0.05, 0.30, 20.0, 5


def slice_circles(pts, rng, lo, hi):
    out = []
    for z0 in np.arange(lo, hi - 1e-9, SLICE_M):
        m = (pts[:, 2] >= z0) & (pts[:, 2] < z0 + SLICE_M)
        if m.sum() < SLICE_MIN_INL:
            continue
        xy = pts[m, :2]; f = dbh.fit_stem(xy, rng)
        if f and f["n_inliers"] >= SLICE_MIN_INL and f["arc_deg"] >= SLICE_MIN_ARC and f["d_cm"] / 200 <= RMAX:
            inl = np.abs(np.hypot(xy[:, 0] - f["cx"], xy[:, 1] - f["cy"]) - f["d_cm"] / 200) <= dbh.RANSAC_TOL_M
            out.append(dict(z=z0 + SLICE_M / 2, cx=f["cx"], cy=f["cy"], r=f["d_cm"] / 200, pts=pts[m][inl]))
    return out


def best_axis(cs):
    best = None
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            a, b = cs[i], cs[j]; dz = b["z"] - a["z"]
            sx, sy = (b["cx"] - a["cx"]) / dz, (b["cy"] - a["cy"]) / dz
            if math.degrees(math.atan(math.hypot(sx, sy))) > MAX_LEAN_DEG:
                continue
            rm = (a["r"] + b["r"]) / 2
            agree = [c for c in cs if math.hypot(c["cx"] - (a["cx"] + sx * (c["z"] - a["z"])),
                                                 c["cy"] - (a["cy"] + sy * (c["z"] - a["z"]))) <= AXIS_TOL_M
                     and abs(c["r"] - rm) <= R_TOL * rm]
            key = (len(agree), -float(np.std([c["r"] for c in agree])))
            if best is None or key > best[0]:
                best = (key, agree, (a["cx"], a["cy"], a["z"], sx, sy))
    return best


def fit_tree(pts, rng, lo, hi):
    cs = slice_circles(pts, rng, lo, hi)
    res = dict(n_band=len(pts), n_slices_usable=len(cs), n_slices_axis=0, dbh_cyl_cm=float("nan"), n_inliers=0,
               arc_deg=float("nan"), lean_deg=float("nan"), detected=False, reason="")
    if len(cs) < 2:
        res["reason"] = "< 2 usable slices"; return res
    b = best_axis(cs)
    if b is None or b[0][0] < MIN_SLICES:
        res["n_slices_axis"] = 0 if b is None else b[0][0]; res["reason"] = f"< {MIN_SLICES} slices on one axis"; return res
    agree, (x0, y0, z0, sx, sy) = b[1], b[2]
    P = np.concatenate([c["pts"] for c in agree])
    xy = np.c_[P[:, 0] - sx * (P[:, 2] - z0), P[:, 1] - sy * (P[:, 2] - z0)]        # lean removed
    f = dbh.fit_stem(xy, rng)
    res.update(n_slices_axis=len(agree), lean_deg=round(math.degrees(math.atan(math.hypot(sx, sy))), 1))
    if f is None:
        res["reason"] = "no circle"; return res
    res.update(dbh_cyl_cm=f["d_cm"], n_inliers=f["n_inliers"], arc_deg=f["arc_deg"])
    gates = [(f["n_inliers"] >= dbh.MIN_INLIERS, "< 30 inliers"), (f["arc_deg"] >= dbh.MIN_ARC_DEG, "< 120 deg arc"),
             (dbh.DIAM_RANGE_CM[0] <= f["d_cm"] <= dbh.DIAM_RANGE_CM[1], "diameter outside 5-100 cm")]
    failed = [w for ok, w in gates if not ok]; res["detected"] = not failed; res["reason"] = "; ".join(failed)
    return res


def agreement(rows):
    d = [r for r in rows if r["detected"]]
    out = dict(n_trees=len(rows), n_detected=len(d), completeness_pct=round(100 * len(d) / len(rows), 1) if rows else None)
    if len(d) >= 3:
        t = np.array([r["dbh_tape_cm"] for r in d]); o = np.array([r["dbh_cyl_cm"] for r in d]); e = o - t
        rmse = float(np.sqrt(np.mean(e ** 2)))
        out.update(bias_cm=round(float(e.mean()), 1), median_err_cm=round(float(np.median(e)), 1), rmse_cm=round(rmse, 1),
                   mae_cm=round(float(np.abs(e).mean()), 1), r=round(float(np.corrcoef(t, o)[0, 1]), 2),
                   share_within_4cm=round(float((np.abs(e) <= 4).mean()), 2),
                   accuracy_class=sc.classify(rmse, dbh.RMSE_PASS_CM, dbh.RMSE_MARGINAL_CM))
    if rows:
        out["completeness_class"] = ("PASS" if out["completeness_pct"] >= dbh.COMPLETE_PASS else
                                     "MARGINAL" if out["completeness_pct"] >= dbh.COMPLETE_MARGINAL else "FAIL")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); pilot = set(sc.site_value(a.site, "pilot_footprints")); lo, hi = BAND_M[a.site]
    trees_all = sc.field_trees(a.site, a.field_frame); allrows = []
    for name, fp, _, _, has_field, _ in rs.walks(a.site):
        if not has_field:
            continue
        walk = D["walks"] / name; reg = json.loads((walk / "registration.json").read_text())
        if not reg.get("usable_for_ouster_arms", True):
            continue
        P = dict(np.load(walk / "ouster_normalized.npz")); s = (P["H"] >= lo) & (P["H"] < hi)
        X = P["X"][s] + reg.get("correction_east_m", 0.0); Y = P["Y"][s] + reg.get("correction_north_m", 0.0); H = P["H"][s]
        Xa, Ya = P["X"] + reg.get("correction_east_m", 0.0), P["Y"] + reg.get("correction_north_m", 0.0)
        xmin, xmax, ymin, ymax = Xa.min(), Xa.max(), Ya.min(), Ya.max(); del P
        old = {}
        f06 = D["analysis"] / "footprints" / sc.fp_dir_name(fp) / "dbh_per_tree.csv"
        if f06.exists():
            old = {r["label"]: r for r in csv.DictReader(open(f06))}
        rng = np.random.default_rng(dbh.SEED); rows = []
        for t in [t for t in trees_all if t["footprint"] == fp and np.isfinite(t["x"]) and np.isfinite(t["dbh_cm"]) and t["dbh_cm"] > 0]:
            if not (xmin + dbh.SEARCH_M <= t["x"] <= xmax - dbh.SEARCH_M and ymin + dbh.SEARCH_M <= t["y"] <= ymax - dbh.SEARCH_M):
                continue
            m = np.hypot(X - t["x"], Y - t["y"]) <= dbh.SEARCH_M
            r = dict(label=t["label"], footprint=fp, pilot=fp in pilot, dbh_tape_cm=t["dbh_cm"],
                     **fit_tree(np.c_[X[m], Y[m], H[m]], rng, lo, hi))
            o = old.get(t["label"], {})
            r["dbh_06_cm"] = float(o["dbh_ouster_cm"]) if o.get("detected") == "True" else float("nan")
            rows.append(r)
        out = D["analysis"] / "footprints" / sc.fp_dir_name(fp); out.mkdir(parents=True, exist_ok=True)
        if rows:
            with open(out / "dbh_cylinder_per_tree.csv", "w", newline="") as fo:
                w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        allrows += rows
        print(f"fp{fp}: {sum(r['detected'] for r in rows)}/{len(rows)} detected")
    conf = [r for r in allrows if not r["pilot"]]
    reasons = {}
    for r in conf:
        reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
    both = [r for r in conf if r["detected"] and np.isfinite(r["dbh_06_cm"])]
    summ = dict(site=a.site, band_m=[lo, hi], rules=__doc__.split("WHAT IT DOES")[1].split("OUTPUT")[0].strip(),
                pooled_non_pilot=agreement(conf), reasons=reasons,
                by_tape_size={k: agreement([r for r in conf if f(r["dbh_tape_cm"])]) for k, f in
                              (("< 20 cm", lambda v: v < 20), (">= 20 cm", lambda v: v >= 20))},
                same_stems_06_vs_06c=dict(n=len(both),
                    rmse_06_cm=round(float(np.sqrt(np.mean([(r["dbh_06_cm"] - r["dbh_tape_cm"]) ** 2 for r in both]))), 1) if both else None,
                    rmse_06c_cm=round(float(np.sqrt(np.mean([(r["dbh_cyl_cm"] - r["dbh_tape_cm"]) ** 2 for r in both]))), 1) if both else None),
                with_pilot=agreement(allrows))
    dst = D["pooled"] / "dbh_cylinder_summary.json"; dst.write_text(json.dumps(summ, indent=2))
    p = summ["pooled_non_pilot"]
    print(f"{a.site} cylinder DBH (non-pilot): {p['n_detected']}/{p['n_trees']} detected ({p.get('completeness_class')}), "
          f"bias {p.get('bias_cm')} cm, median {p.get('median_err_cm')} cm, RMSE {p.get('rmse_cm')} cm, r {p.get('r')}, "
          f"within 4 cm {p.get('share_within_4cm')}  {p.get('accuracy_class')}")
    for k, v in summ["by_tape_size"].items():
        print(f"   tape {k}: {v['n_detected']}/{v['n_trees']}  bias {v.get('bias_cm')}  RMSE {v.get('rmse_cm')}  r {v.get('r')}")
    print(f"   same stems detected by both: {summ['same_stems_06_vs_06c']}")
    print(f"   reasons: {reasons}")
    print("->", dst)


if __name__ == "__main__":
    main()
