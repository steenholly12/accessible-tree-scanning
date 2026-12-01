"""Step 3 - Why does a height comparison pass or fail? Error diagnostics.

WHY (PREREGISTRATION.md 4.7): a PASS/MARGINAL/FAIL class alone doesn't say
whether the sensor, the field position, or the field reference is responsible.
This script decomposes the error without changing the frozen primary result.
Every number it prints is labelled DIAGNOSTIC.

WHAT IT REPORTS (Bartleson, drone max-CHM vs hypsometer; step-2 outputs required)
 1. Error distribution: bias, SD (precision), RMSE, median, NMAD
    (1.4826 x median absolute deviation, robust to outliers - Hoehle & Hoehle 2009),
    and the share of squared error contributed by the 5 worst trees.
 2. Largest errors, with a "tall neighbour" flag: CHM inside the search circle
    exceeds 2x the tree's field height (no lemon tree here exceeds 4 m, so a
    > 2x cell is a non-orchard object such as a windbreak tree).
 3. Per-footprint statistics.
 4. Search-radius sensitivity (0.5-2.5 m): separates position error (small
    radii miss the apex when positions are off) from neighbour capture
    (large radii pick up adjacent crowns).
 5. If footprint-level Ouster results exist: paired bootstrap of
    RMSE(drone) - RMSE(Ouster) on the same trees.

USAGE
  py 03_height_error_diagnostics.py --chm "<...>/bart_chm_0.25m_clipped.tif" \
     --all ../../results/bartleson/2_analysis/all_trees --fp-dirs ../../results/bartleson/2_analysis/footprints/fp10
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

RADII = (0.5, 0.75, 1.0, 1.5, 2.0, 2.5)
TALL_NEIGHBOUR_FACTOR = 2.0


def rmse(e):
    return float(np.sqrt(np.mean(np.square(e))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chm", help="drone CHM, 0.25 m (default: the site's chm_025)"); ap.add_argument("--all", required=True)
    ap.add_argument("--fp-dirs", nargs="*", default=[])
    sc.add_site_arg(ap); sc.add_field_frame_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); structures = sc.non_tree_structures(not a.keep_structures, a.site)
    out = dict(field_frame=a.field_frame, structures_removed=[s["id"] for s in structures])
    radius = sc.site_value(a.site, "height_radius_m")

    chm = sc.mask_raster_structures(sc.Raster(a.chm or sc.site_value(a.site, "chm_025")), structures)
    T = {t["label"]: t for t in sc.field_trees(a.site, a.field_frame) if np.isfinite(t["h_field"])}
    R = list(csv.DictReader(open(Path(a.all) / "height_per_tree.csv")))
    lab = [r["label"] for r in R]; f = np.array([float(r["h_field"]) for r in R])
    d = np.array([float(r["h_drone"]) for r in R]); e = d - f

    out["distribution"] = dict(n=len(e), bias=float(e.mean()), sd=float(e.std(ddof=1)), rmse=rmse(e),
                               median=float(np.median(e)),
                               nmad=float(1.4826 * np.median(np.abs(e - np.median(e)))),
                               share_sq_error_top5_pct=float(100 * np.sort(e ** 2)[-5:].sum() / (e ** 2).sum()))
    worst = []
    for i in np.argsort(-np.abs(e))[:10]:
        t = T[lab[i]]
        tall = chm.max_within(t["x"], t["y"], radius) > TALL_NEIGHBOUR_FACTOR * f[i]
        worst.append(dict(label=lab[i], h_field=f[i], h_drone=float(d[i]), error=float(e[i]), tall_neighbour=bool(tall)))
    out["largest_errors"] = worst
    flagged = {w["label"] for w in worst if w["tall_neighbour"]}
    keep = np.array([l not in flagged for l in lab])
    out["without_tall_neighbour_trees"] = dict(excluded=sorted(flagged), n=int(keep.sum()), bias=float(e[keep].mean()),
                                               sd=float(e[keep].std(ddof=1)), rmse=rmse(e[keep]),
                                               rel_rmse_pct=100 * rmse(e[keep]) / float(f[keep].mean()))
    fps = sorted(set(r["footprint"] for r in R), key=sc.fp_key)
    out["per_footprint"] = {k: dict(n=int(m.sum()), bias=float(e[m].mean()), rmse=rmse(e[m]),
                                    rel_rmse_pct=100 * rmse(e[m]) / float(f[m].mean()))
                            for k in fps for m in [np.array([r["footprint"] == k for r in R])]}
    sens = {}
    for rad in RADII:
        dd = np.array([chm.max_within(T[l]["x"], T[l]["y"], rad) for l in lab]); ee = (dd - f)[keep]
        ok = np.isfinite(ee)
        sens[str(rad)] = dict(bias=float(ee[ok].mean()), rmse=rmse(ee[ok]), rel_rmse_pct=100 * rmse(ee[ok]) / float(f[keep][ok].mean()))
    out["radius_sensitivity_excl_tall_neighbours"] = sens

    for fd in a.fp_dirs:
        Rf = [r for r in csv.DictReader(open(Path(fd) / "height_per_tree.csv")) if r.get("h_ouster") not in (None, "", "nan")]
        if not Rf:
            continue
        ff = np.array([float(r["h_field"]) for r in Rf]); dr = np.array([float(r["h_drone"]) for r in Rf])
        ou = np.array([float(r["h_ouster"]) for r in Rf]); rng = np.random.default_rng(20261019); diffs = []
        for _ in range(5000):
            i = rng.integers(0, len(ff), len(ff)); diffs.append(rmse(dr[i] - ff[i]) - rmse(ou[i] - ff[i]))
        out[f"paired_drone_minus_ouster_rmse::{Path(fd).name}"] = dict(
            n=len(ff), diff=rmse(dr - ff) - rmse(ou - ff), ci95=[float(v) for v in np.percentile(diffs, [2.5, 97.5])])

    Path(a.all, "diagnostics.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
