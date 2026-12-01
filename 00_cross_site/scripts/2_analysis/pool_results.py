"""Pool per-footprint results (02, 04, 05) into the confirmatory Bartleson result.

WHY: one footprint holds 15-20 trees and 5-20 crown pairs - too few for a class (n = 5 crown pairs
on footprint 9 spanned every class). Trees in one footprint are not independent, so every CI is a
cluster bootstrap that resamples footprints (agreement_stats(clusters=...), PREREGISTRATION 4).
Footprint 9 is the disclosed pilot (PREREGISTRATION 14) and is excluded from the confirmatory pool by
default; the pool including it is reported as a sensitivity.

OUTPUT: <out>/pooled_summary.json, pooled_height_per_tree.csv, pooled_crown_pairs.csv
USAGE
  py pool_results.py --fp-dirs ../../results/bartleson/2_analysis/footprints/fp03 ... \
     --out ../../results/bartleson/2_analysis/pooled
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

step2 = importlib.import_module("02_height_vs_field")
step4 = importlib.import_module("04_crown_agreement")
step8 = importlib.import_module("08_sensor_overlap")
step6 = importlib.import_module("06_stem_dbh")
SEED = 20261019
fp_of = sc.fp_of_dir      # fp03 -> "3"


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def read(path):
    return list(csv.DictReader(open(path))) if Path(path).exists() else []


def three_cornered_hat(a, b, c):
    """Random-error SD of each of three methods measuring the same trees (Grubbs 1948; Gray & Allan 1974).
    Assumes independent errors; correlated errors between two methods make the third look worse."""
    v = lambda x, y: float(np.var(x - y, ddof=1))
    s2 = (0.5 * (v(a, b) + v(a, c) - v(b, c)), 0.5 * (v(b, a) + v(b, c) - v(a, c)), 0.5 * (v(c, a) + v(c, b) - v(a, b)))
    return [float(np.sqrt(max(x, 0.0))) for x in s2]


def reference_uncertainty(rows, fp, ref):
    """PREREGISTRATION s13 (2026-10-20, 4.5 addition): hypsometer random error and the error bracket of each lidar.

    The bias against the hypsometer can't yet be attributed, so each lidar's error vs truth lies between
    sigma_lidar (all bias is the hypsometer's) and sqrt(bias^2 + sigma_lidar^2) (all bias is the lidar's)."""
    fp = np.array(fp); rng = np.random.default_rng(SEED); ids = np.unique(fp)
    out = {}
    for name, arm in (("drone max-CHM (primary)", "h_drone"), ("drone segmented (sensitivity)", "h_drone_seg")):
        D = np.array([num(r.get(arm)) for r in rows]); O = np.array([num(r.get("h_ouster")) for r in rows])
        ok = np.isfinite(ref) & np.isfinite(D) & np.isfinite(O)
        F, D, O, f = ref[ok], D[ok], O[ok], fp[ok]
        s = three_cornered_hat(F, D, O)
        boots = []
        for _ in range(2000):
            pick = np.concatenate([np.flatnonzero(f == c) for c in rng.choice(ids, len(ids))])
            boots.append(three_cornered_hat(F[pick], D[pick], O[pick]))
        ci = np.percentile(np.array(boots), [2.5, 97.5], axis=0)
        res = dict(n=int(ok.sum()), method="three-cornered hat; footprint-bootstrap 95% CI",
                   caveat="the lidars share field position and extraction circle: sigma_field is an upper bound, lidar sigmas lower bounds")
        for k, (lab, est) in enumerate((("hypsometer", F), ("drone", D), ("ouster", O))):
            res[f"sigma_{lab}_m"] = s[k]; res[f"sigma_{lab}_ci"] = [float(ci[0, k]), float(ci[1, k])]
            res[f"sigma_{lab}_pct_of_mean_height"] = 100 * s[k] / float(F.mean())
        for lab, est, k in (("drone", D, 1), ("ouster", O, 2)):
            bias = float(np.mean(est - F)); lo, hi = s[k], float(np.sqrt(bias ** 2 + s[k] ** 2))
            res[f"bracket_{lab}"] = dict(
                bias_vs_hypsometer_m=bias, error_if_bias_is_hypsometer_m=lo, error_if_bias_is_lidar_m=hi,
                rel_pct=[100 * lo / float(F.mean()), 100 * hi / float(F.mean())],
                classes=[sc.classify(100 * lo / float(F.mean()), step2.REL_RMSE_PASS, step2.REL_RMSE_MARGINAL),
                         sc.classify(100 * hi / float(F.mean()), step2.REL_RMSE_PASS, step2.REL_RMSE_MARGINAL)])
        out[name] = res
    return out


def height(dirs):
    rows = []
    for d in dirs:
        ot = Path(d) / "overtopped.csv"                         # 02c (s13 2026-11-10)
        flags = {r["label"]: r["overtopped"] == "True" for r in read(ot)} if ot.exists() else {}
        for r in read(Path(d) / "height_per_tree.csv"):
            if np.isfinite(num(r.get("h_ouster"))) or num(r.get("ouster_pts")) > 0:   # inside the Ouster clip (as in 02)
                r["overtopped"] = flags.get(r["label"], "")
                rows.append(r)
    out, rows = height_stats(rows)
    keep = [r for r in rows if r.get("overtopped") is not True]
    if out and len(keep) < len(rows):                            # post hoc: reported beside the registered result
        sub, _ = height_stats(keep)
        sub["excluded"] = sorted(r["label"] for r in rows if r.get("overtopped") is True)
        out["excluding_overtopped"] = sub
    own = own_crown_block(dirs, rows)
    if out and own:
        out["own_crown"] = own
    return out, rows


def own_crown_block(dirs, rows):
    """PRIMARY height arm since s13 2026-11-16 (author): own-crown heights from 02d. Only trees that own a drone crown
    are compared; completeness = owned / all trees in the Ouster clips. Same agreement statistics as the registered arm."""
    oc = {}
    for d in dirs:
        f = Path(d) / "own_crown.csv"
        if f.exists():
            oc.update({(Path(d).name, r["label"]): r for r in read(f)})
    if not oc:
        return {}
    sub, status = [], {}
    for r in rows:
        o = oc.get((sc.fp_dir_name(r["footprint"]), r["label"]))
        st_ = o["own_status"] if o else "not run"
        status[st_] = status.get(st_, 0) + 1
        r["own_status"] = st_
        if o and st_ == "own crown":
            q = dict(r); q["h_drone"], q["h_ouster"] = o["h_drone_own"], o["h_ouster_own"]
            dn, on = num(q["h_drone"]), num(q["h_ouster"])
            q["h_fused"] = max(dn, on) if np.isfinite(dn) and np.isfinite(on) else float("nan")
            q["h_drone_seg"] = float("nan")
            sub.append(q)
    res, _ = height_stats(sub)
    if res:
        res["n_trees_all"] = len(rows); res["status_counts"] = status
        res["own_crown_completeness_pct"] = round(100 * len(sub) / len(rows), 1)
        res["rule"] = "02d: own drone crown (one-to-one, 1.0 m ambiguity, lean tolerance) AND site radius; Ouster = ivf3 max in crown shrunk 0.5 m"
    return res


def height_stats(rows):
    if not rows:
        return {}, rows
    fp = [r["footprint"] for r in rows]; ref = np.array([num(r["h_field"]) for r in rows])
    out = dict(n_trees=len(rows), footprints=sorted(set(fp), key=sc.fp_key), methods={})
    # h_ouster_as_georef is omitted: for 01b-placed walks it equals h_ouster (01b applies no extra shift)
    for m in ("h_drone", "h_drone_seg", "h_ouster", "h_fused"):
        est = np.array([num(r.get(m)) for r in rows])
        if not np.isfinite(est).any():
            continue
        s = sc.agreement_stats(ref, est, clusters=fp)
        s["accuracy_class"] = sc.classify(s["rel_rmse_pct"], step2.REL_RMSE_PASS, step2.REL_RMSE_MARGINAL, s["rel_rmse_pct_ci"])
        s["completeness_class"] = ("PASS" if s["completeness_pct"] >= step2.COMPLETE_PASS else
                                   "MARGINAL" if s["completeness_pct"] >= step2.COMPLETE_MARGINAL else "FAIL")
        out["methods"][m] = s
    d = np.array([num(r["h_drone"]) for r in rows]); o = np.array([num(r["h_ouster"]) for r in rows])
    so = sc.agreement_stats(d, o, clusters=fp); out["ouster_vs_drone"] = so
    M = out["methods"]
    out["reference_check"] = dict(ccc_lidar_vs_lidar=so["ccc"], best_ccc_lidar_vs_field=max(M["h_drone"]["ccc"], M["h_ouster"]["ccc"]),
                                  field_reference_flagged=bool(so["ccc"] > max(M["h_drone"]["ccc"], M["h_ouster"]["ccc"])))
    out["reference_uncertainty"] = reference_uncertainty(rows, fp, ref)
    best = min(("h_drone", "h_ouster"), key=lambda k: M[k]["rmse"])
    out["fusion_decision"] = dict(best_single=best, best_single_rmse=M[best]["rmse"], fused_rmse=M["h_fused"]["rmse"],
                                  fused_rmse_ci=M["h_fused"]["rmse_ci"], worthwhile=bool(M["h_fused"]["rmse_ci"][1] < M[best]["rmse"]))
    return out, rows


def crowns(dirs, primary="across_row_width"):
    rows = []
    for d in dirs:
        fp = fp_of(d)
        for r in read(Path(d) / "crown_pairs.csv"):
            r["footprint"] = fp; rows.append(r)
    if len(rows) < 3:
        return {}, rows
    fp = [r["footprint"] for r in rows]; out = dict(n_pairs=len(rows), footprints=sorted(set(fp), key=sc.fp_key), metrics={})
    tag = lambda m: m + " (PRIMARY)" if m == primary else m
    for name, kd, ko in ((tag("across_row_width"), "across_drone", "across_ouster"),
                         ("along_row_width", "along_drone", "along_ouster"),
                         (tag("equivalent_area_diameter"), "eqd_drone", "eqd_ouster"),
                         ("crown_height (context)", "h_drone", "h_ouster")):
        s = sc.agreement_stats(np.array([num(r[kd]) for r in rows]), np.array([num(r[ko]) for r in rows]), clusters=fp)
        s["agreement_class"], s["class_rel_rmse"], s["class_ccc"] = step4.crown_class(s)
        s["sd_drone_m"] = float(np.nanstd([num(r[kd]) for r in rows], ddof=1))   # context for CCC: true between-crown spread
        out["metrics"][name] = s
    return out, rows


def near_ground(dirs):
    per = {}
    for d in dirs:
        fp = fp_of(d)
        rows = read(Path(d) / "near_ground_occupancy.csv")
        if rows:
            per[fp] = {r["band"]: r for r in rows}
    if not per:
        return {}
    fps = sorted(per, key=sc.fp_key); bands = list(per[fps[0]]); rng = np.random.default_rng(SEED)
    picks = rng.integers(0, len(fps), (2000, len(fps))); out = dict(footprints=fps, bands={})
    for b in bands:
        v = {s: np.array([num(per[f][b][f"occ_{s}"]) for f in fps]) for s in ("drone", "ouster", "union")}
        mean = {s: float(v[s].mean()) for s in v}; best = max(("drone", "ouster"), key=lambda s: mean[s])
        boot = v[best][picks].mean(1); lo, hi = np.percentile(boot, [2.5, 97.5])
        gain_b = (v["union"][picks] - np.maximum(v["drone"][picks], v["ouster"][picks])).mean(1)
        gain = mean["union"] - mean[best]
        out["bands"][b] = dict(preregistered=per[fps[0]][b]["preregistered"] == "True", **{f"occ_{s}": mean[s] for s in mean},
                               best_single=best, best_ci=[float(lo), float(hi)], best_ci_halfwidth=float((hi - lo) / 2),
                               fusion_gain=gain, gain_ci=[float(x) for x in np.percentile(gain_b, [2.5, 97.5])],
                               fusion_worthwhile=bool(gain > (hi - lo) / 2),
                               footprints_worthwhile=int(sum(per[f][b]["fusion_worthwhile"] == "True" for f in fps)))
    nc = {}
    for d in dirs:
        fp = fp_of(d)
        for r in read(Path(d) / "negative_control.csv"):
            k = f"{r['sensor']} {r['band']}"; nc.setdefault(k, dict(pass_=0, n=0, trees=[], random=[]))
            nc[k]["n"] += 1; nc[k]["pass_"] += r["result"] == "PASS"
            nc[k]["trees"].append(num(r["occ_trees"])); nc[k]["random"].append(num(r["occ_random"]))
    out["negative_control"] = {k: dict(footprints_pass=f"{v['pass_']}/{v['n']}", mean_trees=float(np.mean(v["trees"])),
                                       mean_random=float(np.mean(v["random"]))) for k, v in nc.items()}
    return out


def overlap(dirs):
    """08 sensor overlap (exploratory, s13): footprint means with footprint-bootstrap CIs, read against the noise floor."""
    per, noise = {}, {}
    for d in dirs:
        rows = read(Path(d) / "overlap_bands.csv"); sj = Path(d) / "overlap_summary.json"
        if rows and sj.exists():
            fp = fp_of(d); per[fp] = {(r["variant"], r["column_class"], r["band"]): r for r in rows}
            noise[fp] = json.loads(sj.read_text())["noise_floor_ouster_above_canopy"]
    if not per:
        return {}
    fps = sorted(per, key=sc.fp_key); picks = np.random.default_rng(SEED).integers(0, len(fps), (2000, len(fps)))
    nf = np.array([noise[f] for f in fps]); nf_ci = [float(x) for x in np.percentile(nf[picks].mean(1), [2.5, 97.5])]
    out = dict(footprints=fps, noise_floor=dict(mean=float(nf.mean()), ci=nf_ci), cells={})
    for key in per[fps[0]]:
        cell = {}
        for m in ("missed_if_drone_only", "missed_if_ouster_only", "jaccard_strict"):
            v = np.array([num(per[f][key][m]) for f in fps])
            with np.errstate(all="ignore"):
                boot = np.nanmean(v[picks], axis=1)
            cell[m] = dict(mean=float(np.nanmean(v)), ci=[float(x) for x in np.nanpercentile(boot, [2.5, 97.5])])
        for m, who in (("missed_if_drone_only", "ouster"), ("missed_if_ouster_only", "drone")):
            cell[f"{who}_unique_beyond_noise"] = bool(cell[m]["ci"][0] > nf_ci[1])
            cell[f"{who}_unique_material"] = bool(cell[m]["mean"] >= step8.MATERIAL)
        cell["n_voxels_union_mean"] = float(np.mean([num(per[f][key]["n_drone"]) + num(per[f][key]["n_ouster_unmatched"]) for f in fps]))
        out["cells"][" | ".join(key)] = cell
    return out


def crown_base(dirs):
    """09 crown base height (exploratory, s13): Ouster vs drone per threshold, footprint-bootstrap CIs."""
    rows = []
    for d in dirs:
        for r in read(Path(d) / "cbh_pairs.csv"):
            r["footprint"] = fp_of(d); rows.append(r)
    if len(rows) < 3:
        return {}
    out = dict(n_pairs=len(rows), footprints=sorted({r["footprint"] for r in rows}, key=sc.fp_key), by_threshold={})
    for t in (5, 10, 20):
        d = np.array([num(r[f"cbh_drone_{t}"]) for r in rows]); o = np.array([num(r[f"cbh_ouster_{t}"]) for r in rows])
        s = sc.agreement_stats(d, o, clusters=[r["footprint"] for r in rows])
        out["by_threshold"][f"{t}%"] = dict(agreement=s, mean_drone=float(np.nanmean(d)), mean_ouster=float(np.nanmean(o)),
                                           share_at_floor_drone=float(np.mean(d[np.isfinite(d)] <= 0.5)),
                                           share_at_floor_ouster=float(np.mean(o[np.isfinite(o)] <= 0.5)))
    return out


def stem_dbh(dirs):
    """06 stem DBH (exploratory, s8): pooled tape vs Ouster, footprint-bootstrap CIs; undetected stems count against completeness."""
    rows = []
    for d in dirs:
        rows += [r for r in read(Path(d) / "dbh_per_tree.csv") if r["reason"] != "outside walk"]
    if len(rows) < 3:
        return {}
    ref = np.array([num(r["dbh_tape_cm"]) for r in rows])
    est = np.array([num(r["dbh_ouster_cm"]) if r["detected"] == "True" else np.nan for r in rows])
    out = dict(n_trees_in_walks=len(rows), n_detected=int(np.isfinite(est).sum()),
               reasons={k: sum(r["reason"] == k for r in rows) for k in sorted({r["reason"] for r in rows})})
    if np.isfinite(est).sum() >= 3:
        s = sc.agreement_stats(ref, est, clusters=[r["footprint"] for r in rows])
        s["accuracy_class"] = sc.classify(s["rmse"], step6.RMSE_PASS_CM, step6.RMSE_MARGINAL_CM, s["rmse_ci"])
        s["completeness_class"] = ("PASS" if s["completeness_pct"] >= step6.COMPLETE_PASS else
                                   "MARGINAL" if s["completeness_pct"] >= step6.COMPLETE_MARGINAL else "FAIL")
        out["agreement_cm"] = s
    return out


def pool(dirs, primary="across_row_width"):
    h, hr = height(dirs); c, cr = crowns(dirs, primary)
    return dict(height=h, crown=c, near_ground=near_ground(dirs), overlap=overlap(dirs), crown_base=crown_base(dirs),
                stem_dbh=stem_dbh(dirs)), hr, cr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fp-dirs", nargs="+", required=True); ap.add_argument("--out", required=True)
    sc.add_site_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    pilot = set(sc.site_value(a.site, "pilot_footprints"))
    conf = [d for d in a.fp_dirs if fp_of(d) not in pilot]
    primary = sc.site_value(a.site, "crown_primary")
    res, hr, cr = pool(conf, primary)
    res["with_pilot_fp9"] = pool(a.fp_dirs, primary)[0]   # key name kept from Bartleson: the pool including the pilot
    res["confirmatory_footprints_dirs"] = [Path(d).name for d in conf]
    (out / "pooled_summary.json").write_text(json.dumps(res, indent=2))
    for name, rows in (("pooled_height_per_tree.csv", hr), ("pooled_crown_pairs.csv", cr)):
        if rows:
            keys = list(dict.fromkeys(k for r in rows for k in r))
            with open(out / name, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

    H = res["height"]
    print(f"HEIGHT (n = {H.get('n_trees')} trees, footprints {H.get('footprints')})")
    for m, s in H.get("methods", {}).items():
        print(f"  {m:20s} n {s['n']:3d} bias {s['bias']:+.2f} RMSE {s['rmse']:.2f} rel {s['rel_rmse_pct']:5.1f}% CCC {s['ccc']:.2f}  {s['accuracy_class']}")
    if H:
        print("  fusion:", H["fusion_decision"], "| reference flagged:", H["reference_check"]["field_reference_flagged"])
    X = H.get("excluding_overtopped")
    if X:
        print(f"  EXCLUDING OVERTOPPED (post hoc, s13 2026-11-10; {len(X['excluded'])} trees out: {X['excluded']})")
        for m, s in X.get("methods", {}).items():
            print(f"    {m:18s} n {s['n']:3d} bias {s['bias']:+.2f} RMSE {s['rmse']:.2f} rel {s['rel_rmse_pct']:5.1f}% CCC {s['ccc']:.2f}  {s['accuracy_class']}")
        for k, u in X.get("reference_uncertainty", {}).items():
            print(f"    reference ({k}): sigma hypsometer {u['sigma_hypsometer_m']:.2f}, drone {u['sigma_drone_m']:.2f}, Ouster {u['sigma_ouster_m']:.2f}")
    O = H.get("own_crown")
    if O:
        print(f"  OWN CROWN (PRIMARY since s13 2026-11-16): {O['n_trees']}/{O['n_trees_all']} trees own a crown "
              f"({O['own_crown_completeness_pct']}%), {O['status_counts']}")
        for m, s in O.get("methods", {}).items():
            print(f"    {m:18s} n {s['n']:3d} bias {s['bias']:+.2f} RMSE {s['rmse']:.2f} rel {s['rel_rmse_pct']:5.1f}% CCC {s['ccc']:.2f}  {s['accuracy_class']}")
        ov = O["ouster_vs_drone"]
        print(f"    Ouster vs drone   bias {ov['bias']:+.2f} RMSE {ov['rmse']:.2f} CCC {ov['ccc']:.2f}")
    C = res["crown"]
    print(f"CROWN (n = {C.get('n_pairs')} pairs)")
    for m, s in C.get("metrics", {}).items():
        print(f"  {m:30s} bias {s['bias']:+.2f} RMSE {s['rmse']:.2f} rel {s['rel_rmse_pct']:5.1f}% CCC {s['ccc']:.2f} (drone SD {s['sd_drone_m']:.2f})  {s['agreement_class']}")
    N = res["near_ground"]
    print("NEAR-GROUND (mean occupancy across footprints)")
    for b, s in N.get("bands", {}).items():
        print(f"  {b:10s} drone {s['occ_drone']:.3f} ouster {s['occ_ouster']:.3f} union {s['occ_union']:.3f} gain {s['fusion_gain']:.3f} "
              f"(CI hw {s['best_ci_halfwidth']:.3f}) worthwhile {s['fusion_worthwhile']} [{s['footprints_worthwhile']}/{len(N['footprints'])} fp]"
              + ("" if s["preregistered"] else "  (sensitivity)"))
    for k, v in N.get("negative_control", {}).items():
        print(f"  NC {k:18s} {v['footprints_pass']} footprints pass  trees {v['mean_trees']:.2f} vs random {v['mean_random']:.2f}")
    U = H.get("reference_uncertainty", {})
    for k, u in U.items():
        print(f"  REFERENCE ({k}, n {u['n']}): sigma hypsometer {u['sigma_hypsometer_m']:.2f} m "
              f"[{u['sigma_hypsometer_ci'][0]:.2f}, {u['sigma_hypsometer_ci'][1]:.2f}], drone {u['sigma_drone_m']:.2f}, "
              f"Ouster {u['sigma_ouster_m']:.2f}")
        for lab in ("drone", "ouster"):
            b = u[f"bracket_{lab}"]
            print(f"    {lab:6s} error bracket {b['error_if_bias_is_hypsometer_m']:.2f}-{b['error_if_bias_is_lidar_m']:.2f} m "
                  f"({b['rel_pct'][0]:.1f}-{b['rel_pct'][1]:.1f}%)  {b['classes'][0]} .. {b['classes'][1]}")
    S6 = res["stem_dbh"]
    if S6:
        g = S6.get("agreement_cm")
        print(f"STEM DBH (exploratory): {S6['n_detected']}/{S6['n_trees_in_walks']} detected"
              + (f"; bias {g['bias']:+.1f} cm RMSE {g['rmse']:.1f} cm  {g['accuracy_class']}, completeness {g['completeness_class']}" if g else "")
              + f"  {S6['reasons']}")
    B = res["crown_base"]
    if B:
        print(f"CROWN BASE HEIGHT (exploratory, n = {B['n_pairs']} pairs)")
        for t, v in B["by_threshold"].items():
            s = v["agreement"]
            print(f"  {t:4s} drone {v['mean_drone']:.2f} Ouster {v['mean_ouster']:.2f} bias {s['bias']:+.2f} RMSE {s['rmse']:.2f} "
                  f"CCC {s['ccc']:.2f}  at 0.5 m floor: drone {v['share_at_floor_drone']:.0%} Ouster {v['share_at_floor_ouster']:.0%}")
    V = res["overlap"]
    if V:
        nf = V["noise_floor"]
        print(f"OVERLAP (exploratory; noise floor {nf['mean']:.3f} [{nf['ci'][0]:.3f}, {nf['ci'][1]:.3f}]; * = beyond noise, ! = >= 10%)")
        for k, c in V["cells"].items():
            if not k.startswith("primary"):
                continue
            fl = lambda who: ("*" if c[f"{who}_unique_beyond_noise"] else " ") + ("!" if c[f"{who}_unique_material"] else " ")
            md, mo = c["missed_if_drone_only"], c["missed_if_ouster_only"]
            print(f"  {k[10:]:26s} missed if drone only {md['mean']:.3f} [{md['ci'][0]:.3f}, {md['ci'][1]:.3f}]{fl('ouster')}"
                  f"  if Ouster only {mo['mean']:.3f} [{mo['ci'][0]:.3f}, {mo['ci'][1]:.3f}]{fl('drone')}"
                  f"  Jaccard {c['jaccard_strict']['mean']:.2f}")


if __name__ == "__main__":
    main()
