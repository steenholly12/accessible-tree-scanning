"""Step 14 - Working Trees app, and every height tool on one scale: offset from the field reference per tree.

WHY (author + advisor, 2026-11-16; PREREGISTRATION s13 row of that date; audit 2026-11-16 Sections 1 and F3):
the Working Trees phone app was used beside the hypsometer and the tape at both sites but was in no analysis. And at
Bartleson every tool reads above the hypsometer by a similar amount, so a single PASS / MARGINAL / FAIL word hides
what is going on. This step puts the app on the same trees as the lidars and reports, per tool, the mean offset
from the field reference AND the tree-to-tree scatter, separately.

EXPLORATORY, POST HOC: added after the lidar results were seen. Same thresholds as every other tool (height:
relative RMSE 10 / 20 %; trunk diameter: RMSE 2 / 4 cm, as in 06). The app and the field reference were recorded by
the same team at the same visit, so they are not independent observers. Pilot plots are excluded, as everywhere.

INPUTS (Kara Davis's repository on SharePoint; sha256 written to the summary):
  Bartleson  outputs/Bartleson_Height_comparisons.xlsx, sheet gis_selected_trees_in_gedi_foot
             (Tree_Label, APP HEIGHT, APP EQ Dt, GT Dt, RGB Drone MAX HEIGHT)
  Arboretum  data/WorkingTrees_Arboretum_Data.xlsx, sheet Biomass Calcs (WT Height, WT DBH (m))
  ours       <site>/results/2_analysis/own_crown/own_crown_per_tree.csv (field, drone, walked lidar: primary arm),
             footprints/fpNN/dbh_per_tree.csv (tape, walked-lidar diameter)
OUTPUT  00_cross_site/results/cross_site/method_offsets_per_tree.csv, method_offsets.json
USAGE   set SLO_SHAREPOINT, then: py 14_app_vs_field.py
"""
import csv
import json
import os  # noqa: E402
import sys  # noqa: E402

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

OUT = sc.RESULTS / "cross_site"
H_PASS, H_MARG = 10.0, 20.0          # PREREGISTRATION 4.3
D_PASS, D_MARG = 2.0, 4.0            # 06_stem_dbh (RMSE, cm)
BART_XLSX = sc.KARA_REPO / "outputs" / "Bartleson_Height_comparisons.xlsx"


def num(v):
    try:
        x = float(v)
        return x if np.isfinite(x) and x > 0 else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def sheet(path, name):
    rows = sc.read_xlsx_sheet(path, name); hdr = rows[0]
    return [{h: (r[i] if i < len(r) else "") for i, h in enumerate(hdr) if h} for r in rows[1:]]


def app_tables():
    """label -> dict(app_h, app_dbh_cm, rgb_h) per site."""
    b = {}
    for r in sheet(BART_XLSX, "gis_selected_trees_in_gedi_foot"):
        b[r["Tree_Label"].strip()] = dict(app_h=num(r["APP HEIGHT"]), app_dbh_cm=100 * num(r["APP EQ Dt"]),
                                          tape_cm=100 * num(r["GT Dt"]), rgb_h=num(r["RGB Drone MAX HEIGHT"]))
    a = {}
    for r in sheet(sc.ARB_WORKBOOK, "Biomass Calcs"):
        if r.get("Spec.", "").strip().isdigit():
            a[f"{r['Spec.']}.{r['Tree']}"] = dict(app_h=num(r["WT Height"]), app_dbh_cm=100 * num(r["WT DBH (m)"]),
                                                  tape_cm=100 * num(r["GT DBH (m)"]), rgb_h=float("nan"))
    return dict(bartleson=b, arboretum=a)


def stats(ref, est, clusters, lo, hi, key="rel_rmse_pct"):
    ref, est = np.asarray(ref, float), np.asarray(est, float)
    ok = np.isfinite(ref) & np.isfinite(est)
    if ok.sum() < 3:
        return dict(n=int(ok.sum()))
    cl = np.asarray(clusters)[ok]
    s = sc.agreement_stats(ref[ok], est[ok], clusters=cl if len(set(cl)) > 1 else None)
    d = est[ok] - ref[ok]
    return dict(n=int(ok.sum()), bias=s["bias"], sd=float(d.std(ddof=1)), rmse=s["rmse"], rmse_ci=s["rmse_ci"],
                rel_rmse_pct=s["rel_rmse_pct"], rel_rmse_pct_ci=s["rel_rmse_pct_ci"], r=s["r"], ccc=s["ccc"],
                mean_ref=float(ref[ok].mean()), n_clusters=int(len(set(cl))),
                cls=sc.classify(s[key], lo, hi, s[key + "_ci"]))


def main():
    apps = app_tables(); rows = []; summ = dict(
        note="EXPLORATORY, post hoc (s13 2026-11-16). Offsets are tool minus field reference (hypsometer / tape). "
             "App and field reference were recorded at the same visit by the same team. Pilot plots excluded.",
        inputs={str(p.name): sc.sha256_file(p) for p in (BART_XLSX, sc.ARB_WORKBOOK)}, sites={})
    for site in sc.SITE_NAMES:
        D = sc.site_dirs(site); pil = set(sc.SITES[site]["pilot_footprints"]); ex = set(sc.SITES[site].get("excluded_footprints", ()))
        own = list(csv.DictReader(open(D["analysis"] / "own_crown" / "own_crown_per_tree.csv")))
        own = [r for r in own if r["footprint"] not in pil | ex]
        dbh = {}
        for fd in sorted((D["analysis"] / "footprints").glob("fp*")):
            if (fd / "dbh_per_tree.csv").exists():
                for r in csv.DictReader(open(fd / "dbh_per_tree.csv")):
                    dbh[r["label"]] = r
        f = lambda r, k: num(r.get(k)) if r.get(k) not in ("", None) else float("nan")
        site_rows = []
        for r in own:
            a = apps[site].get(r["label"], {}); dr = dbh.get(r["label"], {})
            is_own = r["status"] == "own crown"
            site_rows.append(dict(
                site=site, label=r["label"], footprint=r["footprint"], own_crown=is_own, h_field=f(r, "h_field"),
                h_app=a.get("app_h", float("nan")), h_drone=f(r, "h_drone_own") if is_own else float("nan"),
                h_ouster=f(r, "ou_ivf3_max") if is_own else float("nan"), h_drone_photos=a.get("rgb_h", float("nan")),
                dbh_tape_cm=num(dr.get("dbh_tape_cm")) if dr else a.get("tape_cm", float("nan")),
                dbh_app_cm=a.get("app_dbh_cm", float("nan")),
                dbh_ouster_cm=num(dr.get("dbh_ouster_cm")) if dr and dr.get("detected") == "True" else float("nan")))
        rows += site_rows
        col = lambda k, sel=lambda q: True: np.array([q[k] if sel(q) else float("nan") for q in site_rows], float)
        fp = [q["footprint"] for q in site_rows]; isown = lambda q: q["own_crown"]
        hf = col("h_field")
        S = dict(n_trees=len(site_rows), n_own_crown=int(sum(q["own_crown"] for q in site_rows)), height={}, trunk={})
        # height: all surveyed trees (the app does not need a crown of its own) and the own-crown trees (same trees for every tool)
        S["height"]["app_all_trees"] = stats(hf, col("h_app"), fp, H_PASS, H_MARG)
        for name, k in (("app", "h_app"), ("drone_photos", "h_drone_photos"), ("drone_lidar", "h_drone"), ("walked_lidar", "h_ouster")):
            S["height"][name + "_own_crown_trees"] = stats(col("h_field", isown), col(k, isown), fp, H_PASS, H_MARG)
        S["height"]["app_vs_drone_lidar"] = stats(col("h_drone", isown), col("h_app", isown), fp, H_PASS, H_MARG)
        tape = col("dbh_tape_cm")
        S["trunk"]["app"] = stats(tape, col("dbh_app_cm"), fp, D_PASS, D_MARG, key="rmse")
        S["trunk"]["walked_lidar"] = stats(tape, col("dbh_ouster_cm"), fp, D_PASS, D_MARG, key="rmse")
        summ["sites"][site] = S
        print(f"== {site}: {S['n_trees']} trees, {S['n_own_crown']} with their own crown")
        for grp in ("height", "trunk"):
            for name, s in S[grp].items():
                if s.get("n", 0) >= 3:
                    u = "m" if grp == "height" else "cm"
                    print(f"  {grp:6s} {name:28s} n {s['n']:3d}  offset {s['bias']:+.2f} {u}  SD {s['sd']:.2f}  RMSE {s['rmse']:.2f}"
                          f"  ({s['rel_rmse_pct']:.0f}%)  {s['cls']}")
                else:
                    print(f"  {grp:6s} {name:28s} n {s.get('n', 0)} (too few)")
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "method_offsets_per_tree.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader()
        w.writerows([{k: (round(v, 4) if isinstance(v, float) and np.isfinite(v) else ("" if isinstance(v, float) else v))
                      for k, v in r.items()} for r in rows])
    (OUT / "method_offsets.json").write_text(json.dumps(summ, indent=1))
    print("->", OUT / "method_offsets.json")


if __name__ == "__main__":
    main()
