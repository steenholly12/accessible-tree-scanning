"""A5 - Laptop pack: the small tables behind the poster figures that can only be made on the GSL machine.

WHY: every remaining figure should run on the laptop. Per-tree tables (heights, crowns, DBH, GEDI) are already
committed under each site's results/. What only exists here is anything read from the walk .npz clouds: the step 13
per-cell canopy heights. This writes them (both canopy-top definitions, both sites) plus a manifest of every file the
poster figures use, so the laptop can check it has them all.

OUTPUT: 00_cross_site/results/cross_site/laptop_pack/
  canopy_cells_<site>.csv   plot, pilot, height bin, drone max (m), Ouster highest return (m), Ouster 5th-highest (m)
  MANIFEST.md               every input file the poster figures need, with size and SHA-256
USAGE:  py export_laptop_pack.py
"""
import csv
import importlib.util
import os  # noqa: E402
import sys  # noqa: E402
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

A2 = Path(__file__).resolve().parents[1] / "2_analysis"
spec = importlib.util.spec_from_file_location("s13", A2 / "13_canopy_height_agreement.py")
s13 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s13)
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "00_cross_site" / "results" / "cross_site" / "laptop_pack"

FIGURE_INPUTS = {
    "both": ["results/2_analysis/pooled/pooled_summary.json", "results/2_analysis/pooled/pooled_height_per_tree.csv",
             "results/2_analysis/pooled/pooled_crown_pairs.csv", "results/2_analysis/pooled/canopy_height_agreement.json",
             "results/2_analysis/pooled/canopy_bias_diagnostics.json", "results/2_analysis/pooled/crown_volume_pooled.json",
             "results/2_analysis/pooled/canopy_cover_pooled.json", "results/2_analysis/pooled/detection_pooled.json",
             "results/2_analysis/gedi/gedi_shots.csv", "results/2_analysis/gedi/gedi_summary.json",
             "results/2_analysis/all_trees/diagnostics.json", "results/1_georeferencing/registration_table.csv"],
    "arboretum": ["results/2_analysis/pooled/dbh_cylinder_summary.json", "results/2_analysis/pooled/dbh_slices.png"],
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for site in ("bartleson", "arboretum"):
        D = sc.site_dirs(site); pilot = set(sc.site_value(site, "pilot_footprints"))
        chm = sc.Raster(str(sc.site_value(site, "chm_025"))); rows = []
        for w in sorted(D["walks"].glob("O*_fp*")):
            if not (w / "ouster_normalized.npz").exists():
                continue
            fp = sc.fp_of_dir(w.name.split("_", 1)[1]); cx, cy = sc.gedi_centre(site, fp)
            d, o, o5 = s13.plot_cells(chm, w, cx, cy)
            for i in range(len(d)):
                b = next(name for lo, hi, name in s13.BINS if lo <= d[i] < hi)
                rows.append(dict(plot=fp, walk=w.name, pilot=fp in pilot, height_bin=b, drone_max_m=round(float(d[i]), 3),
                                 ouster_highest_m=round(float(o[i]), 3),
                                 ouster_5th_highest_m=round(float(o5[i]), 3) if np.isfinite(o5[i]) else ""))
        with open(OUT / f"canopy_cells_{site}.csv", "w", newline="") as f:
            w_ = csv.DictWriter(f, fieldnames=list(rows[0])); w_.writeheader(); w_.writerows(rows)
        print(f"{site}: {len(rows)} cells")
    lines = ["# Laptop pack manifest", "", "Files the poster figures read (paths relative to BiosphereProj_Steen/).",
             "Regenerate with `00_cross_site/scripts/4_deliverables/export_laptop_pack.py` on the GSL machine.", "",
             "| File | Size (kB) | SHA-256 (first 16) |", "|---|---|---|"]
    files = [OUT / f"canopy_cells_{s}.csv" for s in ("bartleson", "arboretum")]
    for site, root in (("bartleson", sc.SITE_RESULTS["bartleson"].parent), ("arboretum", sc.SITE_RESULTS["arboretum"].parent)):
        files += [root / p for p in FIGURE_INPUTS["both"] + FIGURE_INPUTS.get(site, [])]
    files += sorted((ROOT / "00_cross_site" / "results" / "cross_site" / "poster_figures").glob("*"))
    files += sorted((ROOT / "00_cross_site" / "results" / "cross_site").glob("class_table.*"))
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        lines.append(f"| `{rel}` | {f.stat().st_size / 1024:.0f} | {sc.sha256_file(f)[:16]} |" if f.exists()
                     else f"| `{rel}` | MISSING | |")
    (OUT / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("missing:", [l for l in lines if "MISSING" in l])
    print("->", OUT)


if __name__ == "__main__":
    main()
