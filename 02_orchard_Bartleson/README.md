# Lemon orchard (Bartleson Ranch): results

[← back to the main page](../README.md) · [where each poster number comes from](../docs/RESULTS_TRACE.md)

9 graded plots (field plots 3–8 and 10–12) plus the pilot plot 9, which is left out of every graded number; 10 backpack walks (O01–O10). Field tree list:
[`field_trees_bartleson_frozen.csv`](../00_cross_site/results/0_setup/field_trees_bartleson_frozen.csv).

**Start here: the final numbers are in [`results/2_analysis/pooled/`](results/2_analysis/pooled/).**

| Folder | What it holds | On the poster? |
|---|---|---|
| `results/2_analysis/pooled/` | **final site numbers**: `pooled_summary.json` (height, crowns), `detection_pooled.json`, `canopy_cover_pooled.json`, `crown_edge_sensitivity.json`, `crown_volume_pooled.json` | **yes** |
| `results/2_analysis/own_crown/` | adopted height rule: a tree gets a lidar height only if it owns its crown | **yes** (height rows) |
| `results/2_analysis/gedi/` | every GEDI shot with the drone and backpack heights under it | **yes** (GEDI row) |
| `results/2_analysis/footprints/fpNN/` | the same measurements for each plot separately; `crown_sensitivity/k*` = crown-edge rule tests | inputs to `pooled/` |
| `results/2_analysis/all_trees/` | heights from the original search-circle rule (reported beside the adopted rule) | no |
| `results/2_analysis/own_crown_amb_er05*`, `own_crown_upgrades/` | settings tried before the own-crown rule was adopted, and two rejected "hidden tree" add-ons (PREREGISTRATION s13, 16 Nov 2026) | no, kept for transparency |
| `results/2_analysis/pooled_without_plot12/` | the pooled numbers without the late-added plot 12 (check that adding it changed nothing material) | no |
| `results/2_analysis/datum_comparison_2026-10-20/` | test of two coordinate datums for the field positions | no |
| `results/1_georeferencing/` | how each backpack walk was placed on the drone map (`walks/Onn_fpNN/registration.json`, `registration_table.csv`) and the independent GNSS-bucket check (`bucket_check/`: median 0.28 m) | supports every backpack row |
| `results/figures/` | site figures, including the placement overlay for every walk | graphic 7 on the main page |
| `results/pilots/` | first single-plot trial runs (19–20 Oct 2026) | no |
