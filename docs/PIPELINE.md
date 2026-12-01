# How the data were processed, step by step

[← back to the main page](../README.md)

<img src="../graphics/pipeline.png" alt="Pipeline in seven steps" width="90%">

Every analysis script lives in [`00_cross_site/scripts/`](../00_cross_site/scripts/) and is written in **Python**
unless marked **R**. Each script starts with a plain-language note: *what it does, why, inputs, outputs, how to run
it*. One shared file, [`slo_common.py`](../00_cross_site/scripts/slo_common.py), holds every file path and every
site rule (match distances, thresholds), so the same scripts run on every site with `--site bartleson` or
`--site arboretum`.

---

## Step 1: Collect (in the field)

| What | Tool / software | Where it ends up |
|---|---|---|
| Tree height | laser hypsometer | field tables |
| Trunk diameter (DBH) | DBH tape | field tables |
| Phone height + diameter | Working Trees app (iPhone lidar) | `00_cross_site/results/cross_site/method_offsets_per_tree.csv` |
| Tree positions | ArcGIS Field Maps on iPhone | field tables |
| Ground checkpoints ("buckets") | Eos Arrow 100 GNSS receiver | used in step 4 |

The field tables are **frozen** (copied once, with a checksum) so later edits to the shared spreadsheets cannot
silently change a result:

| Script | Plain words |
|---|---|
| `0_setup/freeze_field_trees.py`, `freeze_field_trees_arboretum.py` | copy the field spreadsheets into fixed CSV files → `results/0_setup/field_trees_*_frozen.csv` |
| `0_setup/freeze_input_manifest.py` | record a fingerprint (SHA-256) of every input file |
| `0_setup/00_footprint_crosswalk.py` | match each field plot to its GEDI satellite shot |
| `0_setup/add_fp11_records.py`, `add_plot12_records.py` | add the late field records for orchard plots 11 and 12 |

## Step 2: Scan

| Scan | Instrument | Notes |
|---|---|---|
| Drone lidar | YellowScan Explorer on an Inspired Flight IF1200 | orchard flown Aug–Oct 2026; Arboretum flown 23 Apr 2025 |
| Walked backpack lidar | Ouster OS0-128 | orchard walks 13 Oct 2026; Arboretum walks 27 Oct 2026 |
| Satellite lidar | NASA GEDI (Level 2A, version 3) | public data, 25 m footprints |
| 3-D camera (Biosphere 2) | Matterport | whole-biome scan |

## Step 3: Make point clouds and rasters

| What | Software |
|---|---|
| Backpack walk → 3-D point cloud | **ouster-cli** SLAM (it rebuilds the walk path from the scanner's own motion) |
| Drone cloud → ground surface and canopy-height raster | **R: lidR** (cloth-simulation ground filter + triangulated surface), Kara Davis's workflow |
| Drone cloud → one 25 m circle per plot | `1_georeferencing/clip_drone_footprints.py` |

## Step 4: Line everything up

The backpack has no GPS, so its point cloud floats in its own coordinate system.

| Script | Plain words |
|---|---|
| `1_georeferencing/01b_register_slam_to_drone.py` | level the walk, then turn and slide it over the drone canopy until the shapes match best |
| `1_georeferencing/01c_registration_table.py` | how well each walk was placed (uncertainty in metres) |
| `1_georeferencing/01d_bucket_gcp_check.py` | independent check: do the GNSS-surveyed buckets land where the walk says? |
| `1_georeferencing/00b_detect_non_tree_structures.py` | find and remove things that are not trees (e.g. the orchard wind machine) |
| `1_georeferencing/lidr_crosscheck/` (**R** + Python) | cross-check our ground surface against lidR's |

## Step 5: Measure trees

| Script | Measures |
|---|---|
| `2_analysis/02_height_vs_field.py` | tree height from drone and backpack, vs the hypsometer |
| `2_analysis/02c_overtopped_flag.py`, `02d_own_crown_height.py` | the "own crown" rule: only give a tree a lidar height if it owns its crown |
| `2_analysis/04_crown_agreement.py`, `04b_crown_edge_sensitivity.py` | crown width, backpack vs drone |
| `2_analysis/12_crown_volume.py` | crown volume (alpha-shape wrap around the crown points) |
| `2_analysis/10_canopy_cover.py` | share of ground covered by canopy above 1.3 m |
| `2_analysis/05_near_ground_structure.py`, `05b_understory_density.py` | how full the space near the ground is |
| `2_analysis/06_stem_dbh.py`, `06c_stem_dbh_cylinder.py` | trunk diameter from the backpack cloud |
| `2_analysis/07_gedi_footprints.py` | GEDI satellite height vs drone height, shot by shot |
| `2_analysis/11_detection_rate.py` | share of surveyed trees each lidar finds |
| `2_analysis/14_app_vs_field.py` | phone-app height and diameter vs the field reference |
| `2_analysis/b2_summary.py` | Biosphere 2 results for the capability map |

## Step 6: Compare and grade

| Script | Plain words |
|---|---|
| `2_analysis/pool_results.py` | combine plots into one site number, with a bootstrap that resamples whole plots |
| `2_analysis/13_canopy_height_agreement.py`, `13b_canopy_bias_diagnostics.py` | where the two lidars disagree, and why |
| `4_deliverables/class_table.py` | grade every result ✓ / ~ / ✗ against the [standards](STANDARDS.md) → `class_table.csv` |
| `4_deliverables/margin_calculator.py`, `cost_table.py` | margin of error and cost per tool |
| `6_crosschecks/kara_crosscheck.py` | reproduce Kara Davis's own numbers from her outputs (agreement check) |

The grading rules were written down **before** any result was seen:
[`PREREGISTRATION.md`](../00_cross_site/docs/1_plan/PREREGISTRATION.md) (section 13 logs every later change and why).

## Step 7: Share

| Script | Makes |
|---|---|
| `4_deliverables/poster_figures_print.py`, `poster_offset_chart.py` | the poster's point-cloud pictures and height chart |
| `4_deliverables/build_poster_pptx.py`, `poster_add_standards.py`, `poster_v15_capability_qr.py` | the poster file (python-pptx; final edits by hand in PowerPoint) |
| `5_public_repo/make_repo_graphics.py` | the graphics on this site |

---

## Re-running the analysis

```bash
python -m pip install -r 00_cross_site/requirements.txt
cd 00_cross_site/scripts
python run_site.py --site bartleson      # every analysis step, in order, for one site
```

The point clouds are not in this repository yet (tens of GB). Scripts look for them in `external_data/` at the
repository root, or wherever these environment variables point:

| Variable | Holds |
|---|---|
| `SLO_SHAREPOINT` | the shared lab library: drone rasters, GEDI shots, field spreadsheets |
| `SLO_DRONE_DATA` | drone `.las` point clouds and per-plot clips |
| `SLO_OUSTER_DATA` | backpack walk point clouds |

`<SHARED_DATA>`, `<DRONE_DATA>`, `<OUSTER_DATA>` and `<REPO>` in logs and result files stand for those folders on
the machine where the analysis ran. The quick cross-check scripts in `6_crosschecks/2026-11-16_kara_reconcile/`
were one-off checks and keep those placeholders in place of local paths.
