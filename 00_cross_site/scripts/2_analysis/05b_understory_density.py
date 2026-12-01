"""Step 5b - Near-ground (understory) structure with a noise floor and a density-fair measure (PREREGISTRATION 13, 2026-10-21).

WHY: 05 counts a 0.25 m column as occupied with >= 1 return in a band. On bare open ground the Ouster then
"occupies" 88-94% of columns in 0.1-0.5 m and the drone 33-52%: ground-surface noise (a 0.10-0.12 m thick ground
layer) reaches above 0.1 m, and the Ouster's far higher density turns noise into occupancy. So the 05 sensitivity
result (Ouster 0.91 vs drone 0.56 in 0.1-0.5 m) measured noise more than vegetation. This rerun asks the same
question (does each sensor see the understory, and does combining them add anything?) on terms that are fair.

WHAT IT DOES (per confirmatory footprint, then pooled; 05 stays unchanged)
 1. Heights as 05 (slo_common.footprint_heights). Bands: 0.3-0.5 m (understory, floor above both sensors' measured
    ground noise), 0.5-1 m, 1-2 m.
 2. Noise check: share of OPEN columns (nothing above 0.6 m) occupied in each band below 0.6 m. A band counts for a
    sensor only if <= NOISE_MAX (10%).
 3. Occupancy (>= 1 return per column, as 05) + fusion gain with the 05 rule (gain > 95% CI half-width of the best
    single sensor, 5 m block bootstrap).
 4. Normalized relative density NRD = returns in [lo, hi) / returns in [0, hi) (Campbell et al. 2018, RSE 215:
    330-342): a share of returns, so point density cancels. Block-bootstrap 95% CI. NRD from above (drone) and from
    below (Ouster) are not expected to be equal - occlusion runs opposite ways - so the pooled output reports
    their ranking agreement across footprints (Spearman) and the difference, not a PASS/FAIL.
 5. Negative control (as 05): 1.5 m circles at field trees vs 30 random points >= 2.5 m from any tree, on occupancy
    and NRD. A band "measures vegetation" for a sensor only if trees > random.

OUTPUT: footprints/fpNN/understory_density.json; pooled/understory_density_pooled.{json,csv}
USAGE:  py 05b_understory_density.py --site bartleson
"""
import argparse
import csv
import json
import math

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402
import run_site  # noqa: E402

RES, FOOTPRINT_R, BLOCK_M = 0.25, 12.5, 5.0
BANDS = [(0.3, 0.5), (0.5, 1.0), (1.0, 2.0)]
OPEN_MAX_H, NOISE_MAX = 0.6, 0.10
N_BOOT, SEED = 2000, 20261019
NC_POINTS, NC_MIN_DIST, NC_RADIUS = 30, 2.5, 1.5
SENSORS = ("drone", "ouster")


def grids(X, Y, H, cx, cy, half):
    """Per column: band counts [band, r, c], count in [0, hi) per band, max height."""
    r, c, ok, n = sc.column_index(X, Y, cx, cy, half, RES)
    r, c, H = r[ok], c[ok], H[ok]
    cnt = np.zeros((len(BANDS), n, n)); below = np.zeros((len(BANDS), n, n)); hmax = np.full((n, n), -np.inf)
    for k, (lo, hi) in enumerate(BANDS):
        m = (H >= lo) & (H < hi); np.add.at(cnt[k], (r[m], c[m]), 1)
        m = (H >= 0) & (H < hi); np.add.at(below[k], (r[m], c[m]), 1)
    np.maximum.at(hmax, (r, c), H)
    return cnt, below, hmax, n


def one_footprint(site, fp, walk, structures, field):
    half = FOOTPRINT_R + NC_RADIUS + 1.0
    (cx, cy), D, O = sc.footprint_heights(site, fp, walk, structures, radius=half * 1.5)
    G = {s: grids(*P, cx, cy, half) for s, P in zip(SENSORS, (D, O))}
    n = G["drone"][3]
    yc = cy + half - (np.arange(n) + 0.5) * RES; xc = cx - half + (np.arange(n) + 0.5) * RES
    XX, YY = np.meshgrid(xc, yc); inside = np.hypot(XX - cx, YY - cy) <= FOOTPRINT_R
    block = (((XX - cx + FOOTPRINT_R) // BLOCK_M) * 100 + ((YY - cy + FOOTPRINT_R) // BLOCK_M)).astype(int)[inside]
    ub, idx = np.unique(block, return_inverse=True)
    rng = np.random.default_rng(SEED); picks = rng.integers(0, len(ub), (N_BOOT, len(ub)))
    W = np.stack([np.bincount(p, minlength=len(ub)) for p in picks]).astype(float)
    ncol = np.bincount(idx, minlength=len(ub)).astype(float)

    out = dict(footprint=fp, walk=walk.name, bands={})
    for k, (lo, hi) in enumerate(BANDS):
        name = f"{lo:g}-{hi:g} m"; b = {}
        occ = {s: (G[s][0][k] >= 1) for s in SENSORS}; occ["union"] = occ["drone"] | occ["ouster"]
        bc = {s: np.bincount(idx, weights=occ[s][inside], minlength=len(ub)) for s in occ}
        boot_occ = {s: (W @ bc[s]) / (W @ ncol) for s in occ}
        for s in SENSORS:
            cnt, below, hmax, _ = G[s]
            open_cols = inside & np.isfinite(hmax) & (hmax < OPEN_MAX_H) & (hmax > -np.inf)
            noise = float((cnt[k][open_cols] >= 1).mean()) if lo < OPEN_MAX_H and open_cols.any() else None
            num = np.bincount(idx, weights=cnt[k][inside], minlength=len(ub)); den = np.bincount(idx, weights=below[k][inside], minlength=len(ub))
            bn = (W @ num) / np.maximum(W @ den, 1)
            b[s] = dict(occupancy=float(occ[s][inside].mean()), occ_ci=[float(v) for v in np.percentile(boot_occ[s], [2.5, 97.5])],
                        nrd=float(num.sum() / max(den.sum(), 1)), nrd_ci=[float(v) for v in np.percentile(bn, [2.5, 97.5])],
                        open_columns=int(open_cols.sum()), open_ground_occupancy=noise,
                        noise_ok=noise is None or noise <= NOISE_MAX)
        best = max(SENSORS, key=lambda s: b[s]["occupancy"]); hw = (b[best]["occ_ci"][1] - b[best]["occ_ci"][0]) / 2
        gain = float(occ["union"][inside].mean() - b[best]["occupancy"])
        b["fusion"] = dict(union=float(occ["union"][inside].mean()), best_single=best, gain=gain, ci_halfwidth=hw,
                           worthwhile=bool(gain > hw))

        trees = [t for t in field if t["footprint"] == str(fp) and np.isfinite(t["x"])
                 and math.hypot(t["x"] - cx, t["y"] - cy) <= FOOTPRINT_R - NC_RADIUS]
        if trees:
            allt = np.array([[t["x"], t["y"]] for t in field if np.isfinite(t["x"])]); rg = np.random.default_rng(SEED); rnd = []
            while len(rnd) < NC_POINTS:
                q = np.array([cx, cy]) + rg.uniform(-1, 1, 2) * (FOOTPRINT_R - NC_RADIUS)
                if np.hypot(*(q - [cx, cy])) <= FOOTPRINT_R - NC_RADIUS and np.hypot(*(allt - q).T).min() >= NC_MIN_DIST:
                    rnd.append(q)
            pts = {"trees": [(t["x"], t["y"]) for t in trees], "random": rnd}
            for s in SENSORS:
                cnt, below = G[s][0][k], G[s][1][k]; res = {}
                for grp, P in pts.items():
                    o, nr = [], []
                    for px, py in P:
                        m = np.hypot(XX - px, YY - py) <= NC_RADIUS
                        o.append((cnt[m] >= 1).mean()); nr.append(cnt[m].sum() / max(below[m].sum(), 1))
                    res[grp] = (np.array(o), np.array(nr))
                nc = {}
                for j, metric in enumerate(("occupancy", "nrd")):
                    bt = [res["trees"][j][rg.integers(0, len(res["trees"][j]), len(res["trees"][j]))].mean() for _ in range(N_BOOT)]
                    br = [res["random"][j][rg.integers(0, NC_POINTS, NC_POINTS)].mean() for _ in range(N_BOOT)]
                    tci, rci = np.percentile(bt, [2.5, 97.5]), np.percentile(br, [2.5, 97.5])
                    nc[metric] = dict(trees=float(res["trees"][j].mean()), random=float(res["random"][j].mean()),
                                      result="PASS" if tci[0] > rci[1] else "FAIL")
                b[s]["negative_control"] = nc
        out["bands"][name] = b
    return out


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1]) if len(a) > 2 else float("nan")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); sc.add_structure_arg(ap); a = ap.parse_args()
    D = sc.site_dirs(a.site); structures = sc.non_tree_structures(not a.keep_structures, a.site)
    field = sc.field_trees(a.site, a.field_frame); pilot = set(sc.site_value(a.site, "pilot_footprints"))
    res = []
    for name, fp, label, las, has_field, _ in run_site.walks(a.site):
        if not has_field:
            continue
        r = one_footprint(a.site, fp, D["walks"] / name, structures, field); r["pilot"] = fp in pilot; res.append(r)
        od = D["analysis"] / "footprints" / sc.fp_dir_name(fp); od.mkdir(parents=True, exist_ok=True)
        (od / "understory_density.json").write_text(json.dumps(r, indent=2))
        u = r["bands"]["0.3-0.5 m"]
        print(f"fp{fp:>3s} 0.3-0.5 m  occ D {u['drone']['occupancy']:.2f} O {u['ouster']['occupancy']:.2f}  "
              f"NRD D {u['drone']['nrd']:.3f} O {u['ouster']['nrd']:.3f}  noise D {u['drone']['open_ground_occupancy']:.2f} "
              f"O {u['ouster']['open_ground_occupancy']:.2f}  gain {u['fusion']['gain']:.3f}/{u['fusion']['ci_halfwidth']:.3f}")

    conf = [r for r in res if not r["pilot"]]; rows, pooled = [], dict(site=a.site, n_footprints=len(conf), bands={})
    for lo, hi in BANDS:
        name = f"{lo:g}-{hi:g} m"; P = {}
        for s in SENSORS:
            v = [r["bands"][name][s] for r in conf]
            nc = [x.get("negative_control") for x in v if x.get("negative_control")]
            P[s] = dict(mean_occupancy=float(np.mean([x["occupancy"] for x in v])), mean_nrd=float(np.mean([x["nrd"] for x in v])),
                        noise_ok=f"{sum(x['noise_ok'] for x in v)}/{len(v)}",
                        max_open_ground_occupancy=max((x["open_ground_occupancy"] or 0) for x in v),
                        neg_control_occupancy_pass=f"{sum(q['occupancy']['result'] == 'PASS' for q in nc)}/{len(nc)}",
                        neg_control_nrd_pass=f"{sum(q['nrd']['result'] == 'PASS' for q in nc)}/{len(nc)}")
        dn = np.array([r["bands"][name]["drone"]["nrd"] for r in conf]); on = np.array([r["bands"][name]["ouster"]["nrd"] for r in conf])
        P["ouster_minus_drone_nrd_mean"] = float((on - dn).mean()); P["nrd_rank_agreement_spearman"] = spearman(dn, on)
        P["fusion_worthwhile"] = f"{sum(r['bands'][name]['fusion']['worthwhile'] for r in conf)}/{len(conf)}"
        P["mean_fusion_gain"] = float(np.mean([r["bands"][name]["fusion"]["gain"] for r in conf]))
        pooled["bands"][name] = P
        for r in conf:
            b = r["bands"][name]
            rows.append(dict(footprint=r["footprint"], band=name, **{f"{s}_{k}": b[s][k] for s in SENSORS
                        for k in ("occupancy", "nrd", "open_ground_occupancy", "noise_ok")},
                        fusion_gain=b["fusion"]["gain"], fusion_worthwhile=b["fusion"]["worthwhile"]))
    out = D["pooled"]; out.mkdir(parents=True, exist_ok=True)
    (out / "understory_density_pooled.json").write_text(json.dumps(pooled, indent=2))
    with open(out / "understory_density_pooled.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps(pooled, indent=1))


if __name__ == "__main__":
    main()
