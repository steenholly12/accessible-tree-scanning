"""B2 summary - the Biosphere 2 cells of the capability map, computed from the B2 result tables (PREREGISTRATION 10).

WHY: B2 is the closed-canopy, sensor-limited end of the gradient. Its Matterport results are fixed as published
(no new capture), but the capability map must read every cell from a result file, never from typed-in text. This
script recomputes each B2 number from the small tables in 01_rainforest_B2/3_data/ with the same agreement
statistics the other sites use (slo_common.agreement_stats), and checks each one against the published value.

Cells and the frozen rule for each (ERROR_THRESHOLDS 10, one-page summary):
  Detection    classed (>= 90 / 70-90 / < 70 %)        tree_matches_classified.csv (116 coffee plants)
  Placement    n/a, reported as-is                     tree_matches_classified.csv (residual_m of matched plants)
  Height       classed (rel RMSE <= 10 / 10-20 / > 20) scan_vs_field.csv (n = 12 coffee plants)
  Crown width  not tested (no second sensor); the poster result "not recoverable (~12 m2, flat)" stands
  Crown volume as-is: r with biomass for emergent trees  large_tree_biomass_2026-08-08/results/predictor_comparison.json
  Stem DBH     as-is (FAIL)                            stem_track_results.csv (foliage extent vs field diameter)
Exploratory (post-poster, not pre-registered as a B2 cell): height of the canopy-exposed large trees
(large_tree_biomass.csv), reported with the shared height thresholds for the gradient comparison only.

OUTPUT: 01_rainforest_B2/9_slo_extension/b2_summary.json
USAGE:  py b2_summary.py
"""
import csv
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

SCAN = sc.B2_DATA / "scan_analysis_results"
LARGE = sc.B2_DATA / "large_tree_biomass_2026-08-08" / "results"

# Published values (poster / PREREGISTRATION 10 / ERROR_THRESHOLDS 1, 7). Each recomputed number must match.
PUBLISHED = dict(confident=54, ambiguous=13, not_found=49, placement_mean_m=0.25, placement_max_m=0.36, placement_n=67,
                 height_n=12, height_mae_m=0.885, height_rel_rmse_pct=71, dbh_r=-0.37, dbh_n=8, crown_vol_agb_r=0.52)


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def wilson(k, n, z=1.96):
    """95% Wilson interval for a proportion (detection rate)."""
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def detection_and_placement():
    t = rows(SCAN / "tree_matches_classified.csv")
    n = len(t); k = {c: sum(r["klass"] == c for r in t) for c in sorted({r["klass"] for r in t})}
    conf = k.get("CONFIDENT", 0); amb = k.get("AMBIGUOUS", 0)
    res = [fnum(r["residual_m"]) for r in t if r["matched"] == "True"]
    res = np.array([v for v in res if math.isfinite(v)])
    det = dict(n_plants=n, counts=k, rate_confident=conf / n, rate_confident_ci=wilson(conf, n),
               rate_incl_ambiguous=(conf + amb) / n, rate_incl_ambiguous_ci=wilson(conf + amb, n))
    det["cls"] = "PASS" if det["rate_confident"] >= 0.90 else "MARGINAL" if det["rate_confident"] >= 0.70 else "FAIL"
    plc = dict(n_matched=int(len(res)), mean_offset_m=float(res.mean()), max_offset_m=float(res.max()),
               cls="As-is", rule="ERROR_THRESHOLDS 1: n/a for B2, reported as-is")
    return det, plc


def height_coffee():
    t = rows(SCAN / "scan_vs_field.csv")
    ref = np.array([fnum(r["field_h_cm"]) for r in t]) / 100; est = np.array([fnum(r["scan_h_cm"]) for r in t]) / 100
    a = sc.agreement_stats(ref, est)
    a["cls"] = sc.classify(a["rel_rmse_pct"], 10, 20, a["rel_rmse_pct_ci"])
    a["mean_field_h_m"] = float(np.nanmean(ref))
    return a


def height_large_trees():
    t = [r for r in rows(LARGE / "large_tree_biomass.csv") if r["canopy_exposed"] == "True"]
    ref = np.array([fnum(r["field_h_m"]) for r in t]); est = np.array([fnum(r["scan_H_m"]) for r in t])
    a = sc.agreement_stats(ref, est)
    a["cls"] = sc.classify(a["rel_rmse_pct"], 10, 20, a["rel_rmse_pct_ci"])
    a["mean_field_h_m"] = float(np.nanmean(ref[np.isfinite(est)]))
    a["status"] = "exploratory (post-poster large-tree analysis, 2026-08-08); not a pre-registered B2 cell"
    return a


def stem_dbh():
    t = rows(SCAN / "stem_track_results.csv")
    x = np.array([fnum(r["field_d15"]) for r in t]); y = np.array([fnum(r["ext_cm"]) for r in t])
    ok = np.isfinite(x) & np.isfinite(y)
    return dict(n=int(ok.sum()), r=float(np.corrcoef(x[ok], y[ok])[0, 1]), compared="scan foliage extent (cm) vs field diameter at 15 cm",
                cls="FAIL", rule="ERROR_THRESHOLDS 7: as-is (FAIL), stem not recoverable")


def crown():
    pc = json.loads((LARGE / "predictor_comparison.json").read_text(encoding="utf-8"))
    r, n = pc["emergent_only(n=16)"]["crown_volume_vs_AGB"]
    return dict(width=dict(cls="Not recoverable", rule="ERROR_THRESHOLDS 4: not tested (no second sensor); poster result stands",
                           result="crown area near-constant (~12 m2) across coffee plants: no per-plant signal",
                           source="4_documentation/methods_and_provenance/METHODS_DATA_PROVENANCE.md (no per-plant table in repo)"),
                volume=dict(cls="Described", r_vs_agb=r, n=n, group="emergent trees",
                            rule="ERROR_THRESHOLDS 5: reported as-is", source="large_tree_biomass_2026-08-08/results/predictor_comparison.json"))


def check(out):
    """Every recomputed number against its published value; a mismatch is reported, never silently replaced."""
    d, p, h, s, c = out["detection"], out["placement"], out["height_coffee"], out["stem_dbh"], out["crown"]
    pairs = [("confident", d["counts"].get("CONFIDENT"), PUBLISHED["confident"], 0),
             ("ambiguous", d["counts"].get("AMBIGUOUS"), PUBLISHED["ambiguous"], 0),
             ("not_found", d["counts"].get("NOT_FOUND"), PUBLISHED["not_found"], 0),
             ("placement_n", p["n_matched"], PUBLISHED["placement_n"], 0),
             ("placement_mean_m", p["mean_offset_m"], PUBLISHED["placement_mean_m"], 0.005),
             ("placement_max_m", p["max_offset_m"], PUBLISHED["placement_max_m"], 0.005),
             ("height_n", h["n"], PUBLISHED["height_n"], 0),
             ("height_mae_m", h["mae"], PUBLISHED["height_mae_m"], 0.0005),
             ("height_rel_rmse_pct", h["rel_rmse_pct"], PUBLISHED["height_rel_rmse_pct"], 0.5),
             ("dbh_n", s["n"], PUBLISHED["dbh_n"], 0), ("dbh_r", s["r"], PUBLISHED["dbh_r"], 0.005),
             ("crown_vol_agb_r", c["volume"]["r_vs_agb"], PUBLISHED["crown_vol_agb_r"], 0.005)]
    return [dict(item=k, recomputed=v, published=pv, match=v is not None and abs(v - pv) <= tol) for k, v, pv, tol in pairs]


def main():
    det, plc = detection_and_placement()
    out = dict(site="Biosphere 2 rainforest (Matterport, single whole-biome scan)", detection=det, placement=plc,
               height_coffee=height_coffee(), height_large_trees=height_large_trees(), stem_dbh=stem_dbh(), crown=crown(),
               plot_structure=json.loads((SCAN / "structural_complexity.json").read_text(encoding="utf-8")))
    out["plot_structure"].pop("per_tree_local_FHD", None)
    out["checks"] = check(out)
    sc.B2_RESULTS.mkdir(parents=True, exist_ok=True)
    (sc.B2_RESULTS / "b2_summary.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    for c in out["checks"]:
        print(f"{'OK  ' if c['match'] else 'MISMATCH'} {c['item']:22s} recomputed {c['recomputed']!s:>22.22s}  published {c['published']}")
    h, L = out["height_coffee"], out["height_large_trees"]
    print(f"detection {det['rate_confident']:.0%} ({det['cls']}); coffee height rel RMSE {h['rel_rmse_pct']:.0f}% ({h['cls']}); "
          f"large-tree height rel RMSE {L['rel_rmse_pct']:.0f}% n={L['n']} ({L['cls']}, exploratory)")
    print("wrote", sc.B2_RESULTS / "b2_summary.json")


if __name__ == "__main__":
    main()
