# Cal Poly Leaning Pine Arboretum: results

[← back to the main page](../README.md) · [where each poster number comes from](../docs/RESULTS_TRACE.md)

4 graded plots (field plots 1, 2, 3 and 6); plot 5 was the pilot, and plot 4 was dropped because it overlaps plot 6 and was laid out on an older (version 2)
GEDI shot that is not used (PREREGISTRATION s13, 10 Nov 2026). Field tree list:
[`field_trees_arboretum_frozen.csv`](../00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv).
Point clouds for these plots: [docs/POINT_CLOUDS.md](../docs/POINT_CLOUDS.md).

**Start here: the final numbers are in [`results/2_analysis/pooled/`](results/2_analysis/pooled/).**

| Folder | What it holds | On the poster? |
|---|---|---|
| `results/2_analysis/pooled/` | **final site numbers**: `pooled_summary.json`, `detection_pooled.json`, `canopy_cover_pooled.json`, `crown_edge_sensitivity.json`, `dbh_cylinder_summary.json` | **yes** |
| `results/2_analysis/own_crown/` | adopted height rule: a tree gets a lidar height only if it owns its crown (20 of 46 trees do) | **yes** (height rows, Figure 2) |
| `results/2_analysis/gedi/` | every GEDI shot with the drone and backpack heights under it | **yes** (GEDI row) |
| `results/2_analysis/footprints/fpNN/` | the same measurements for each plot separately | inputs to `pooled/` |
| `results/2_analysis/footprints_excluded/fp04/` | plot 4, run before it was dropped; kept, not deleted | no |
| `results/2_analysis/all_trees/` | heights from the original search-circle rule (reported beside the adopted rule) | no |
| `results/2_analysis/own_crown_v0`, `own_crown_amb*`, `own_crown_upgrades/` | settings tried before the own-crown rule was adopted, and two rejected "hidden tree" add-ons (PREREGISTRATION s13, 16 Nov 2026) | no, kept for transparency |
| `results/0_prep/` | drone treetops and a check of the tree-segmentation settings | inputs |
| `results/1_georeferencing/` | how each backpack walk was placed on the drone map (`walks/`, `registration_table.csv`) | supports every backpack row |
| `results/pilots/` | trials: which walk belongs to which plot, levelling to the drone ground, per-plot tilt for walk O5 | no |
