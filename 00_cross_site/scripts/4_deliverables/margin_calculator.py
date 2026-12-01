"""Deliverable 2 - margin-of-error calculator (PREREGISTRATION 11), scaffold with the Bartleson bins filled.

WHY: the capability map says PASS / MARGINAL / FAIL; a user planning a survey needs the number behind it: "for a tree
like mine, measured with this sensor, how wrong should I expect to be?". The calculator answers that per descriptor
bin, from the per-tree errors of the study, so it grows as each site is added (Arboretum after 10/28).

DESCRIPTORS (fixed in PREREGISTRATION 11, not tuned):
  site; field height bin < 5 / 5-15 / > 15 m; stem count 1 / > 1;
  local canopy closure = share of drone CHM cells > 1.5 m within 5 m of the tree, < 0.5 / >= 0.5.
A bin with < 10 trees is reported as "insufficient data", not estimated.

METRICS (per tree):
  height  - drone, Ouster: lidar - hypsometer (m). The hypsometer is the flagged reference, so each height bin also
            carries the error BRACKET from the three-cornered hat (pooled_summary reference_uncertainty): low end = the
            lidar's own random error if the +0.4 m offset is the hypsometer's, high end = the full offset if it is the lidar's.
  crown   - Ouster - drone across-row crown width (m), both segmented with the same code (04).
For each bin: n, bias, MAE, RMSE (footprint-cluster bootstrap 95% CI) and the expected error range = 2.5th-97.5th
percentile of the per-tree errors (what a single new tree should fall within).

OUTPUT: results/cross_site/margin_calculator.{csv,md}
USAGE:  py margin_calculator.py                               build the table
        py margin_calculator.py --query bartleson ouster height 3.2 1 0.6    look up one tree
"""
import argparse
import csv
import json

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

OUT = sc.RESULTS / "cross_site"
MIN_N, CLOSURE_R, CLOSURE_H = 10, 5.0, 1.5
SEED, N_BOOT = 20261019, 2000


def height_bin(h):
    return "< 5 m" if h < 5 else ("5-15 m" if h <= 15 else "> 15 m")


def closure_bin(c):
    return "< 0.5" if c < 0.5 else ">= 0.5"


def stem_bin(n):
    return "1" if n <= 1 else "> 1"


def closure(chm, x, y):
    """Share of CHM cells > 1.5 m whose centre lies within 5 m of (x, y)."""
    r, c = chm.rowcol(x, y); R = int(np.ceil(CLOSURE_R / chm.dx))
    rr, cc = np.mgrid[int(r) - R:int(r) + R + 1, int(c) - R:int(c) + R + 1]
    ok = ((rr + 0.5 - r) ** 2 + (cc + 0.5 - c) ** 2) * chm.dx ** 2 <= CLOSURE_R ** 2
    ok &= (rr >= 0) & (cc >= 0) & (rr < chm.a.shape[0]) & (cc < chm.a.shape[1])
    v = chm.a[rr[ok], cc[ok]]; v = v[np.isfinite(v)]
    return float((v > CLOSURE_H).mean()) if v.size else float("nan")


def bartleson_trees():
    """Per-tree records: site, footprint, label, descriptors, errors."""
    site = "bartleson"; pilot = set(sc.site_value(site, "pilot_footprints"))
    chm = sc.Raster(str(sc.site_value(site, "chm_025")))
    pos = {t["label"]: t for t in sc.field_trees(site)}
    stems = {}
    for r in csv.DictReader(open(sc.KARA_REPO / "data" / "clipped_ground_trees_br.csv", encoding="utf-8-sig")):
        stems[r["Tree_Label"].strip()] = int(r["number_of_stems"]) if r["number_of_stems"].strip() else 1
    recs = []
    for r in csv.DictReader(open(sc.BART_ANALYSIS / "pooled" / "pooled_height_per_tree.csv")):
        if r["footprint"] in pilot or r["label"] not in pos:
            continue
        t = pos[r["label"]]; hf = float(r["h_field"])
        base = dict(site=site, footprint=r["footprint"], label=r["label"], h_field=hf, stems=stems.get(r["label"], 1),
                    closure=closure(chm, t["x"], t["y"]))
        for s, k in (("drone", "h_drone"), ("ouster", "h_ouster")):
            if r[k] not in ("", "nan"):
                recs.append(dict(base, metric="height", sensor=s, error=float(r[k]) - hf))
    # crown: Ouster - drone across-row width, closure at the drone treetop
    tops = {}
    for fd in (sc.BART_ANALYSIS / "footprints").glob("fp*"):
        f = fd / "crowns_drone.csv"
        if f.exists():
            for q in csv.DictReader(open(f)):
                tops[(sc.fp_of_dir(fd.name), q["crown_id"])] = (float(q["top_x"]), float(q["top_y"]), float(q["height_m"]))
    for r in csv.DictReader(open(sc.BART_ANALYSIS / "pooled" / "pooled_crown_pairs.csv")):
        if r["footprint"] in pilot or (r["footprint"], r["drone_crown"]) not in tops:
            continue
        x, y, h = tops[(r["footprint"], r["drone_crown"])]
        lab = r["field_label"]; hf = pos[lab]["h_field"] if lab in pos else h
        recs.append(dict(site=site, footprint=r["footprint"], label=lab or f"crown{r['drone_crown']}", h_field=hf,
                         stems=stems.get(lab, 1), closure=closure(chm, x, y), metric="crown width (across-row)",
                         sensor="ouster vs drone", error=float(r["across_ouster"]) - float(r["across_drone"])))
    return recs


def brackets():
    ru = json.loads((sc.BART_ANALYSIS / "pooled" / "pooled_summary.json").read_text())["height"]["reference_uncertainty"]["drone max-CHM (primary)"]
    return {("bartleson", s): (ru[f"bracket_{s}"]["error_if_bias_is_hypsometer_m"], ru[f"bracket_{s}"]["error_if_bias_is_lidar_m"])
            for s in ("drone", "ouster")}


def summarize(recs):
    rng = np.random.default_rng(SEED); out = []
    br = brackets()
    keys = sorted({(r["site"], r["metric"], r["sensor"]) for r in recs})
    for site, metric, sensor in keys:
        R = [r for r in recs if (r["site"], r["metric"], r["sensor"]) == (site, metric, sensor)]
        groups = {"all trees": R}
        for name, fn, field in (("height", height_bin, "h_field"), ("stems", stem_bin, "stems"), ("closure", closure_bin, "closure")):
            for r in R:
                groups.setdefault(f"{name} {fn(r[field])}", []).append(r)
        for g, G in groups.items():
            row = dict(site=site, metric=metric, sensor=sensor, bin=g, n=len(G))
            if len(G) < MIN_N:
                row["status"] = "insufficient data (< 10 trees)"; out.append(row); continue
            e = np.array([r["error"] for r in G]); cl = np.array([r["footprint"] for r in G]); uc = np.unique(cl)
            boot = []
            for _ in range(N_BOOT):
                pick = rng.choice(uc, len(uc)); ee = np.concatenate([e[cl == c] for c in pick])
                boot.append((ee.mean(), np.sqrt((ee ** 2).mean())))
            boot = np.array(boot)
            row.update(status="estimated", bias=e.mean(), bias_ci=list(np.percentile(boot[:, 0], [2.5, 97.5])),
                       mae=np.abs(e).mean(), rmse=np.sqrt((e ** 2).mean()), rmse_ci=list(np.percentile(boot[:, 1], [2.5, 97.5])),
                       range_lo=np.percentile(e, 2.5), range_hi=np.percentile(e, 97.5))
            if metric == "height" and (site, sensor) in br:
                row["bracket_m"] = [round(v, 3) for v in br[(site, sensor)]]
            out.append(row)
    return out


def write(rows):
    OUT.mkdir(parents=True, exist_ok=True)
    f3 = lambda v: round(float(v), 3) if isinstance(v, (float, np.floating)) else v
    hdr = ["site", "metric", "sensor", "bin", "n", "status", "bias", "bias_ci", "mae", "rmse", "rmse_ci", "range_lo", "range_hi", "bracket_m"]
    with open(OUT / "margin_calculator.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=hdr); w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps([f3(x) for x in r[k]]) if isinstance(r.get(k), list) else f3(r.get(k, ""))) for k in hdr})
    md = ["# Margin-of-error calculator, scaffold (generated by scripts/4_deliverables/margin_calculator.py)", "",
          "Error = sensor - reference per tree (height: vs hypsometer; crown: Ouster - drone). Expected range = 95% of trees.",
          "Height bracket = [lidar's own error if the +0.4 m offset is the hypsometer's, full offset if it is the lidar's].", "",
          "| site | metric | sensor | bin | n | bias (95% CI) | RMSE (95% CI) | expected range | height bracket |", "|" + "---|" * 9]
    for r in rows:
        if r["status"] != "estimated":
            md.append(f"| {r['site']} | {r['metric']} | {r['sensor']} | {r['bin']} | {r['n']} | {r['status']} | | | |"); continue
        md.append(f"| {r['site']} | {r['metric']} | {r['sensor']} | {r['bin']} | {r['n']} | {r['bias']:+.2f} ({r['bias_ci'][0]:+.2f}, {r['bias_ci'][1]:+.2f}) | "
                  f"{r['rmse']:.2f} ({r['rmse_ci'][0]:.2f}, {r['rmse_ci'][1]:.2f}) | {r['range_lo']:+.2f} to {r['range_hi']:+.2f} m | "
                  + (f"{r['bracket_m'][0]:.2f}-{r['bracket_m'][1]:.2f} m" if r.get("bracket_m") else "") + " |")
    md += ["", "Arboretum and B2 bins are added when their per-tree errors exist. Bins are fixed in PREREGISTRATION 11."]
    (OUT / "margin_calculator.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def query(rows, site, sensor, metric, h, stems, clos):
    """The most specific estimated bin for one tree: closure, then height, then stems, then all trees."""
    want = [f"closure {closure_bin(clos)}", f"height {height_bin(h)}", f"stems {stem_bin(stems)}", "all trees"]
    cand = [r for r in rows if r["site"] == site and r["sensor"] == sensor and r["metric"].startswith(metric)]
    for b in want:
        hit = [r for r in cand if r["bin"] == b]
        if hit and hit[0]["status"] == "estimated":
            r = hit[0]
            print(f"{site} / {sensor} / {r['metric']}  [bin: {b}, n = {r['n']}]")
            print(f"  expected error for one tree: {r['range_lo']:+.2f} to {r['range_hi']:+.2f} m (95% of trees); "
                  f"bias {r['bias']:+.2f} m, RMSE {r['rmse']:.2f} m (CI {r['rmse_ci'][0]:.2f}-{r['rmse_ci'][1]:.2f})")
            if r.get("bracket_m"):
                print(f"  reference caveat: true lidar error lies between {r['bracket_m'][0]:.2f} and {r['bracket_m'][1]:.2f} m")
            return
        if hit:
            print(f"  bin '{b}': {hit[0]['status']} (n = {hit[0]['n']}), falling back")
    print("no estimate for this combination yet")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", nargs=6, metavar=("SITE", "SENSOR", "METRIC", "HEIGHT_M", "STEMS", "CLOSURE"))
    a = ap.parse_args()
    rows = summarize(bartleson_trees()); write(rows)
    if a.query:
        s, sen, m, h, st, c = a.query; query(rows, s, sen, m, float(h), int(st), float(c))
    else:
        for r in rows:
            print(f"{r['site']:9s} {r['metric']:24s} {r['sensor']:16s} {r['bin']:14s} n={r['n']:3d} "
                  + (f"bias {r['bias']:+.2f} RMSE {r['rmse']:.2f} range {r['range_lo']:+.2f}..{r['range_hi']:+.2f}" if r["status"] == "estimated" else r["status"]))


if __name__ == "__main__":
    main()
