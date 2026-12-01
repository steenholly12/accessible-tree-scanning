"""Run the whole pipeline for one site, in order (GSL machine: needs <OUSTER_DATA> and the E: drone clips).

Every path and site rule comes from slo_common.SITES[--site]. A setting that is still TBD for a site stops the
run with a message naming it: decide it, log it in PREREGISTRATION s13, set it in SITES (METHODS 7.1).

ORDER (docs/2_methods/METHODS_WORKFLOW.md section 7 explains each step and why):
  1_georeferencing/  get every dataset into the drone frame, NAD83(2011) / CA zone 5
     G1 clip_drone_footprints.py        drone cloud -> 25 m clips per field footprint        (--clip, once)
     G4 00b_detect_non_tree_structures  wind machines etc. -> results/<site>/1_georeferencing/non_tree_structures.csv
     G3 01b_register_slam_to_drone.py   each Ouster walk in ouster_inventory.csv -> 1_georeferencing/walks/Onn_fpNN
     G5 01c_registration_table.py       placement quality per walk + bucket-GCP comparison -> registration_table.csv
     G6 01d_bucket_gcp_check.py         independent bucket check of every placed walk -> bucket_check/
     (G2, the Arrow datum shift, is applied inside slo_common.field_trees)
  2_analysis/        -> results/<site>/2_analysis/
     02_height_vs_field.py           all_trees/, then footprints/fpNN (+ Ouster, fused)
     03_height_error_diagnostics.py  all_trees/diagnostics.json
     04_crown_agreement.py           footprints/fpNN
     05_near_ground_structure.py     footprints/fpNN
     06_stem_dbh.py                  footprints/fpNN (exploratory DBH, PREREGISTRATION s8)
     08_sensor_overlap.py            footprints/fpNN (exploratory, PREREGISTRATION s13)
     09_crown_base_height.py         footprints/fpNN (exploratory; needs 04's crown_labels.npz)
     02c_overtopped_flag.py          footprints/fpNN/overtopped.csv (post hoc flag, s13 2026-11-10)
     02d_own_crown_height.py         own_crown/ + footprints/fpNN/own_crown.csv (PRIMARY height arm, s13 2026-11-16)
     pool_results.py                 pooled/ (cluster bootstrap by footprint; the site's pilot footprint excluded)
     08b_overlap_distance_diagnostic pooled/overlap_distance_diagnostic.csv (post hoc)
     07_gedi_footprints.py           gedi/ (GEDI vs drone/Ouster per shot; geolocation Monte Carlo)
     04b_crown_edge_sensitivity.py   pooled/crown_edge_sensitivity.json (s13 sensitivity; reruns 04 per k)
     05b_understory_density.py       pooled/understory_density_pooled.* (0.3 m floor; s13 2026-10-21)
     10_canopy_cover.py              pooled/canopy_cover_pooled.*
     11_detection_rate.py            pooled/detection_pooled.json
     12_crown_volume.py              pooled/crown_volume_pooled.json

A walk is only re-registered when it has no registration.json, unless --redo.

USAGE
  py run_site.py --site bartleson                 # analysis only, reuse existing walk placements
  py run_site.py --site bartleson --register      # also place any walk that is not placed yet
  py run_site.py --site bartleson --clip --register --redo   # everything from scratch
"""
import argparse
import csv
import datetime
import platform
import subprocess
import sys
import time
from pathlib import Path

import slo_common as sc

HERE = Path(__file__).resolve().parent
GEO, ANA = HERE / "1_georeferencing", HERE / "2_analysis"


TIMINGS = []   # (step, target, seconds): processing hours for the cost table (PREREGISTRATION 11; s13 2026-10-22)


def run(script, *args):
    print(f"\n>>> {script.parent.name}/{script.name}", *args, flush=True)
    t0 = time.perf_counter()
    try:
        subprocess.run([sys.executable, str(script), *map(str, args)], cwd=script.parent, check=True)
    finally:
        target = next((Path(str(x)).name for x in args if "walks" in str(x) or "footprints" in str(x)), "")
        TIMINGS.append((f"{script.parent.name}/{script.name}", target, round(time.perf_counter() - t0, 1)))


def write_timings(site):
    """Wall-clock per step -> results/<site>/logs/timings_<date>.csv (written even if a step fails)."""
    if not TIMINGS:
        return
    out = sc.site_dirs(site)["logs"] / f"timings_{datetime.date.today().isoformat()}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "a", newline="") as f:
        w = csv.writer(f)
        if f.tell() == 0:
            w.writerow(["site", "step", "target", "seconds", "machine"])
        w.writerows([(site, s, tg, sec, platform.node()) for s, tg, sec in TIMINGS])
    print(f"timings: {sum(x[2] for x in TIMINGS) / 60:.1f} min over {len(TIMINGS)} steps -> {out}")


def walks(site):
    """(walk folder name, field footprint or 'gedi<label>', GEDI label, raw SLAM las, has field footprint, extra 01b
    arguments) from the inventory. The optional `register_args` column holds per-walk 01b flags (Arboretum: drone-ground
    levelling, s13 2026-11-09); one walk may have one row per plot it covers."""
    raw = sc.site_value(site, "ouster_raw")
    with open(sc.site_dirs(site)["inventory"]) as f:
        ex = set(sc.SITES[site].get("excluded_footprints", ()))     # s13 2026-11-10
        for r in csv.DictReader(f):
            if r["field_footprint"] and r["field_footprint"] in ex:
                continue
            fp = r["field_footprint"] or f"gedi{r['gedi_label']}"
            name = f"O{int(r['walk'][1:]):02d}_" + (sc.fp_dir_name(fp) if r["field_footprint"] else fp)
            yield name, fp, int(r["gedi_label"]), raw / r["slam_las"], bool(r["field_footprint"]), (r.get("register_args") or "").split()


def main():
    site = next((sys.argv[i + 1] for i, x in enumerate(sys.argv[:-1]) if x == "--site"), "bartleson")
    try:
        _main()
    finally:
        write_timings(site)


def _main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap)
    ap.add_argument("--clip", action="store_true"); ap.add_argument("--register", action="store_true")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--detect-structures", action="store_true", help="re-run 00b (default: keep the committed list)")
    a = ap.parse_args(); S = ["--site", a.site]; D = sc.site_dirs(a.site)

    # 1. georeferencing
    if a.clip:
        run(GEO / "clip_drone_footprints.py", *S)
    if a.detect_structures or not D["structures"].exists():   # the structure list is a logged decision (s13): frozen
        run(GEO / "00b_detect_non_tree_structures.py", *S)
    W = list(walks(a.site))
    if a.register:
        for name, fp, label, las, has_field, reg_args in W:
            out = D["walks"] / name
            if (out / "registration.json").exists() and not a.redo:
                continue
            extra = ["--footprint", fp] if has_field else ["--footprint", fp, "--centre", *map(str, sc.gedi_centre(a.site, label=label))]
            run(GEO / "01b_register_slam_to_drone.py", "--las", las, "--level", "--out", out, *S, *extra, *reg_args)

    run(GEO / "01c_registration_table.py", *S)
    run(GEO / "01d_bucket_gcp_check.py", *S)

    # 2. analysis
    run(ANA / "02_height_vs_field.py", "--out", D["analysis"] / "all_trees", *S)
    fp_dirs = []
    for name, fp, label, las, has_field, _ in W:
        if not has_field:
            continue                      # walk without a field footprint (Bartleson O8): no field data, no drone clip
        walk, out = D["walks"] / name, D["analysis"] / "footprints" / sc.fp_dir_name(fp)
        run(ANA / "02_height_vs_field.py", "--footprints", fp, "--ouster-dir", walk, "--out", out, *S)
        run(ANA / "04_crown_agreement.py", "--ouster-dir", walk, "--footprint", fp, "--out", out, *S)
        run(ANA / "05_near_ground_structure.py", "--drone", sc.drone_clip(a.site, fp), "--ouster-dir", walk,
            "--footprint", fp, "--out", out, *S)
        run(ANA / "06_stem_dbh.py", "--ouster-dir", walk, "--footprint", fp, "--out", out, *S)
        run(ANA / "08_sensor_overlap.py", "--drone", sc.drone_clip(a.site, fp), "--ouster-dir", walk,
            "--footprint", fp, "--out", out, *S)
        run(ANA / "09_crown_base_height.py", "--drone", sc.drone_clip(a.site, fp), "--ouster-dir", walk,
            "--footprint", fp, "--fp-dir", out, *S)
        fp_dirs.append(out)
    run(ANA / "02c_overtopped_flag.py", *S)                       # s13 2026-11-10: needs 04's crown labels
    run(ANA / "02d_own_crown_height.py", *S)                      # s13 2026-11-16: PRIMARY height arm (needs 04's crowns)
    run(ANA / "03_height_error_diagnostics.py", "--all", D["analysis"] / "all_trees", "--fp-dirs", *fp_dirs, *S)
    run(ANA / "pool_results.py", "--fp-dirs", *fp_dirs, "--out", D["pooled"], *S)
    run(ANA / "08b_overlap_distance_diagnostic.py", *S)
    run(ANA / "07_gedi_footprints.py", "--out", D["analysis"] / "gedi", *S)
    run(ANA / "04b_crown_edge_sensitivity.py", *S)
    run(ANA / "05b_understory_density.py", *S)
    run(ANA / "10_canopy_cover.py", *S)
    run(ANA / "11_detection_rate.py", *S)
    run(ANA / "12_crown_volume.py", *S)


if __name__ == "__main__":
    main()
