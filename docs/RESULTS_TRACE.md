# Where every poster number comes from

[← back to the main page](../README.md)

Every result on the poster follows the same three steps: **raw data → processing script → result file**. This page
lists those three steps for each part of the poster, so any number can be followed back to the measurements behind
it.

**Check it yourself.** [`check_poster_numbers.py`](../00_cross_site/scripts/5_public_repo/check_poster_numbers.py)
reads each poster number from its result file and compares the two. It needs only the files in this repository:

```bash
cd 00_cross_site/scripts/5_public_repo
python check_poster_numbers.py     # writes 00_cross_site/results/cross_site/poster_number_check.csv
```

Last run (6 December 2026, printed poster v1.24): **47 numbers checked. 39 match exactly, 7 match with a
qualification, and 1 differs.** All eight are listed under [Notes on the printed poster](#notes-on-the-printed-poster).
Every chart and point-cloud picture on the poster also regenerates **pixel for pixel** from the files here (see
[Figures](#figures)).

**Contents:** [Raw data](#the-raw-data) · [Capability map](#capability-map-results) · [Biosphere 2](#biosphere-2-box) ·
[Charts](#difference-from-ground-measurements-charts) · [Figures](#figures) · [Tool guide](#tool-selection-guide-discussion) ·
[Notes on the printed poster](#notes-on-the-printed-poster)

---

## The raw data

| Raw data | Collected with | In this repository as |
|---|---|---|
| Tree height, trunk diameter (DBH), tree position | laser hypsometer, DBH tape, ArcGIS Field Maps | frozen copies: [`field_trees_bartleson_frozen.csv`](../00_cross_site/results/0_setup/field_trees_bartleson_frozen.csv), [`field_trees_arboretum_frozen.csv`](../00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv) |
| Phone-app height and diameter | Working Trees app (iPhone lidar) | one row per tree in [`method_offsets_per_tree.csv`](../00_cross_site/results/cross_site/method_offsets_per_tree.csv) (`h_app`, `dbh_app_cm`) |
| Drone-photo height (orchard only) | drone RGB photos, processed by K. Davis | same file, `h_drone_photos` |
| Drone lidar point clouds | YellowScan Explorer | Arboretum: [release pointclouds-arboretum-v1](POINT_CLOUDS.md). Orchard: not yet released (~15 GB) |
| Backpack lidar walks | Ouster OS0-128 | Arboretum: same release. Orchard: not yet released |
| GEDI satellite shots | NASA GEDI Level 2A, version 3 | one row per shot in `<site>/results/2_analysis/gedi/gedi_shots.csv` |
| GNSS checkpoints ("buckets", orchard) | Eos Arrow 100 | [`bucket_offsets.csv`](../02_orchard_Bartleson/results/1_georeferencing/bucket_check/bucket_offsets.csv) |
| Biosphere 2 coffee census | field survey | [`01_rainforest_B2/3_data/field_census/`](../01_rainforest_B2/3_data/field_census/) |
| Biosphere 2 3-D scan | Matterport | result tables only, in [`scan_analysis_results/`](../01_rainforest_B2/3_data/scan_analysis_results/) (scan ~50 GB, held by Biosphere 2) |

The field spreadsheets and phone-app workbooks are kept in co-author Kara Davis's lab repository. The analysis read
them once and recorded a SHA-256 fingerprint of each file
([`input_manifests/`](../00_cross_site/results/0_setup/input_manifests/)), so any later change to a spreadsheet would show.

Scripts below are in [`00_cross_site/scripts/`](../00_cross_site/scripts/). `<site>` is `02_orchard_Bartleson` or
`03_arboretum`. The pilot plots (orchard plot 9, Arboretum plot 5) are left out of every graded number.

---

## Capability map (Results)

| Poster row | 1 · Raw data | 2 · Processing | 3 · Result file → value |
|---|---|---|---|
| **Finding trees**, drone lidar: 99% of 119 / 57% of 46 | surveyed tree positions; drone canopy-height raster | `2_analysis/04_crown_agreement.py` (finds drone treetops) → `2_analysis/11_detection_rate.py`: a surveyed tree is "found" when it is matched one-to-one to a drone treetop within 4 m (orchard) / 5 m (Arboretum) | `<site>/results/2_analysis/pooled/detection_pooled.json` → `drone.rate` |
| **Tree height**, phone app: 19% error, +0.44 m / 6% error, +0.32 m | app heights; hypsometer heights | `2_analysis/14_app_vs_field.py`: app minus hypsometer, per tree; all trees with both values | [`method_offsets.json`](../00_cross_site/results/cross_site/method_offsets.json) → `height.app_all_trees` (`rel_rmse_pct`, `bias`, `sd`) |
| **Tree height**, drone lidar: 19% error, +0.50 m / 16% error, +0.47 m | drone point cloud and canopy-height raster; hypsometer | `2_analysis/02_height_vs_field.py` → `02c_overtopped_flag.py` → `02d_own_crown_height.py` (height only for trees that own their crown) → `14_app_vs_field.py` | `method_offsets.json` → `height.drone_lidar_own_crown_trees` |
| **Tree height**, GEDI vs drone: 67% / 49% error, r = −0.03 / −0.35 | GEDI shots; drone canopy-height raster | `0_setup/00_footprint_crosswalk.py` (which shot belongs to which plot) → `2_analysis/07_gedi_footprints.py` (GEDI RH98 against the drone's 98th-percentile height in the same 25 m circle) | `<site>/results/2_analysis/gedi/gedi_summary.json` → `sets["primary_V3 (pre-registered)"].gedi_rh98_vs_drone_p98` |
| **Canopy cover**, backpack vs drone: 0.44 vs 0.38 / 0.57 vs 0.51 | backpack walks; drone point cloud | `1_georeferencing/01b_register_slam_to_drone.py` (place each walk on the drone map) → `2_analysis/10_canopy_cover.py` (share of 0.25 m columns with a return above 1.3 m) | `<site>/results/2_analysis/pooled/canopy_cover_pooled.json` → `variants["1.3 m, k>=1 (primary)"]` |
| **Crown width**, backpack vs drone: 21% / 20% difference | backpack walks; drone point cloud | `01b_register_slam_to_drone.py` → `2_analysis/04_crown_agreement.py` → `04b_crown_edge_sensitivity.py` | `<site>/results/2_analysis/pooled/crown_edge_sensitivity.json` → `by_k["0 (primary)"]`: orchard `across_row_width`, Arboretum `equivalent_area_diameter` |
| **Trunk diameter**, backpack vs tape: +34 cm / +27 cm | backpack walks; DBH tape | `2_analysis/06_stem_dbh.py` (circle fit to a 10 cm-thick slice of the trunk at each site's field-protocol height: 0.10 m orchard, 1.30 m Arboretum) → `14_app_vs_field.py` | `method_offsets.json` → `trunk.walked_lidar.bias` |

**Grades** (✓ ~ ✕) come from `4_deliverables/class_table.py`, which applies the pass lines in [STANDARDS.md](STANDARDS.md)
and writes [`class_table.csv`](../00_cross_site/results/cross_site/class_table.csv). Those pass lines were fixed before
any result was seen ([pre-registration](../00_cross_site/docs/1_plan/PREREGISTRATION.md); section 13 logs every later
change and why). Two caveats are on the poster as **†**: GEDI, canopy cover and crown width compare two instruments
with each other, not with a field measurement.

## Biosphere 2 box

| Poster line | 1 · Raw data | 2 · Processing | 3 · Result file → value |
|---|---|---|---|
| **Position of matched plants**: 54/116 (47%), offset 0.25 m | coffee census ([`Book(Sheet1).csv`](../01_rainforest_B2/3_data/field_census/)); Matterport scan | Biosphere 2 scan pipeline → [`tree_matches_classified.csv`](../01_rainforest_B2/3_data/scan_analysis_results/tree_matches_classified.csv); `2_analysis/b2_summary.py` recomputes the counts and checks them | [`b2_summary.json`](../01_rainforest_B2/9_slo_extension/b2_summary.json) → `detection`, `placement` |
| **Plot structure**: canopy layering recorded | Matterport scan | [`01_rainforest_B2/5_code/structural_complexity.py`](../01_rainforest_B2/5_code/structural_complexity.py) | [`structural_complexity.json`](../01_rainforest_B2/3_data/scan_analysis_results/structural_complexity.json): foliage-height diversity 3.01, vertical complexity index 0.94, rumple 1.49 |
| **Plant size**: height off by 71% | census heights (`DBH&Height 2025`); scan | Biosphere 2 scan pipeline (stem-segment height) → [`scan_vs_field.csv`](../01_rainforest_B2/3_data/scan_analysis_results/scan_vs_field.csv); `b2_summary.py` recomputes the error. (`5_code/step3_height.py` is the original method, kept only as a record of why it was replaced) | `b2_summary.json` → `height_coffee.rel_rmse_pct` (n = 12) |

## Difference from Ground Measurements (charts)

| | |
|---|---|
| 1 · Raw data | per-tree field, app, drone-photo, drone-lidar and backpack values in [`method_offsets_per_tree.csv`](../00_cross_site/results/cross_site/method_offsets_per_tree.csv) |
| 2 · Processing | [`4_deliverables/poster_offset_chart.py --pct`](../00_cross_site/scripts/4_deliverables/poster_offset_chart.py): tool minus ground value, as a percent of the ground value; dot = mean, bar = ±1 SD, band = ±10% |
| 3 · Result | [`poster_figures/method_offsets_pct_1.png`, `_2.png`, `_3.png`](../00_cross_site/results/cross_site/poster_figures/): regenerated 6 December 2026, identical pixel for pixel to the printed charts |

## Figures

| Poster figure | 1 · Raw data | 2 · Processing | 3 · Result |
|---|---|---|---|
| **Figure 1**, side views (orchard plot 10, Arboretum tree 5.6) | backpack walks and drone clips, cut to 2 m strips into [`poster_figures/pack/side_views.npz`](../00_cross_site/results/cross_site/poster_figures/pack/) | `4_deliverables/poster_figures_print.py` (draws from the pack on any computer) | `side_views_print.png`, identical pixel for pixel to the printed figure |
| **Figure 2**, tree 23.1 overlay; heights 17.9 / 17.3 / 17.5 m | `pack/hero_slice.npz`; heights from `03_arboretum/results/2_analysis/own_crown/own_crown_per_tree.csv` | same script | `hero_slice_print.png`, identical pixel for pixel |
| Tool pictures (backpack, camera, drone, GEDI) | images, no data | none | `poster_figures/tool_*.png` |

## Tool selection guide (Discussion)

| Guide card | Backed by |
|---|---|
| Trunk diameter → *Tape or phone app, within 2 cm of the tape* | app minus tape: mean −2.4 cm (orchard), −2.0 cm (Arboretum), `method_offsets.json` → `trunk.app`. See note 2 below |
| Canopy cover → *Backpack or drone lidar, agree within 0.06* | site means differ by 0.05 and 0.06, `canopy_cover_pooled.json`. See note 3 |
| Height across a region → *GEDI, built for tall forest* (predicted, not tested here) | GEDI rows of the capability map |
| Open stand → *Phone app, about 0.4 m high* | +0.44 m orchard, +0.32 m Arboretum, `method_offsets.json` |
| Open stand → *Backpack lidar, within 0.2 m of drone* | orchard backpack minus drone +0.18 m, `02_orchard_Bartleson/results/2_analysis/pooled/pooled_summary.json` → `height.own_crown.ouster_vs_drone` |
| Open stand → *Drone lidar, whole site in one flight* | a practical point (coverage), not a measured result |
| Tall stand → *All trees: ground methods or app; lidar finds only about half* | 57% (drone) and 48% (backpack) found, `03_arboretum/.../detection_pooled.json` |
| Tall stand → *Canopy trees only: lidar ± 1.6 m* | Arboretum drone height SD 1.58 m, `method_offsets.json` |
| Closed canopy → *3-D camera, records canopy layers* | Biosphere 2 plot structure (above) |
| Closed canopy → *Close-range photos* (predicted, not tested) | shown on the poster; accuracy not yet validated |

Cost, access and skill ratings are the authors' judgement. Drone price: YellowScan quote YS2758 ($160,960, 2021
education price) plus Inspired Flight quote Q024-299 ($55,200, 2024) = $216,160, printed as "about $215k". Backpack
time per plot and field hours: [`hours_log.csv`](../00_cross_site/results/cross_site/hours_log.csv) and
[`cost_table.md`](../00_cross_site/results/cross_site/cost_table.md).

---

## Notes on the printed poster

The poster was printed before this check. These are the places where its wording simplifies the stored result.
The numbers on this page and in the result files are the ones to cite.

1. **GEDI r at the orchard** (capability map): printed **r = 0.03**; the stored value is **r = −0.026**. GEDI height
   has no relationship with drone height in the orchard either way.
2. **Phone-app trunk diameter** (tool guide, "within 2 cm of the tape"): the app's **average** is within about 2 cm
   (−2.4 cm orchard, −2.0 cm Arboretum), but its **typical error** (RMSE) is 4.3 cm and 7.5 cm, which misses the 2 cm
   pass line ([`method_offsets.json`](../00_cross_site/results/cross_site/method_offsets.json) → `trunk.app`). The tape
   remains the reference for trunk diameter.
3. **Canopy cover "agree within 0.06"** (tool guide): true for the site averages (0.05 and 0.06). Single plots differ
   by up to 0.08 (orchard) and 0.16 (Arboretum, one plot rated "near").
4. **Phone app "about 0.4 m high"** (tool guide): +0.44 m in the orchard, +0.32 m in the Arboretum.
5. **Biosphere 2 position offset 0.25 m**: the mean is over all **67** matched plants (54 confident plus 13
   ambiguous), not over the 54 alone. Maximum 0.36 m.
6. **Biosphere 2 "Plot structure ✓"**: the structure numbers exist (above), but no pass line was set for them, so
   this ✓ is the authors' judgement, not a graded result. In [`class_table.md`](../00_cross_site/results/cross_site/class_table.md)
   Biosphere 2 placement is listed as "As-is" (reported, not graded) for the same reason.
7. **Crown width** compares two slightly different measures: width across the row in the orchard and the
   diameter of a circle with the crown's area in the Arboretum, as set in the pre-registration for each site.
8. **Figure 2** shows tree 23.1, which stands in plot 5, the pilot plot. Its heights are real, but the tree is not in
   the graded statistics.
