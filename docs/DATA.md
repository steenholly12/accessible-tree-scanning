# What data are here

[← back to the main page](../README.md)

Everything here is a plain-text table (`.csv`), a summary (`.json`) or a picture (`.png`). Open the CSV files in
Excel, Google Sheets or any text editor.

## Field measurements (the ground reference)

| File | One row per | Main columns |
|---|---|---|
| `00_cross_site/results/0_setup/field_trees_bartleson_frozen.csv` | orchard tree | plot, tree label, position, hypsometer height, DBH |
| `00_cross_site/results/0_setup/field_trees_arboretum_frozen.csv` | Arboretum tree | same |
| `00_cross_site/results/0_setup/footprint_crosswalk*.csv` | field plot | which GEDI shot each plot sits under |
| `00_cross_site/results/cross_site/method_offsets_per_tree.csv` | tree | field height and DBH next to each tool's value (phone app, drone photos, drone lidar, backpack lidar) |

Tree labels read *plot.tree*: tree 9.2 is tree 2 in plot 9.

## Results, per site

`02_orchard_Bartleson/results/` and `03_arboretum/results/` share one layout:

| Folder | Holds |
|---|---|
| `1_georeferencing/walks/Onn_fpNN/` | how each backpack walk was placed (walk *nn* over field plot *NN*): `registration.json` |
| `1_georeferencing/bucket_check/` | the independent GNSS-bucket check of each placement (orchard only) |
| `2_analysis/footprints/fpNN/` | per plot: heights, crowns, near-ground structure, trunk diameters |
| `2_analysis/own_crown/` | heights under the "own crown" rule |
| `2_analysis/gedi/` | every GEDI shot with the drone and backpack heights under it |
| `2_analysis/pooled/` | **the site's final numbers**: `pooled_summary.json` and the per-measurement files |

## Results, all sites

`00_cross_site/results/cross_site/`: `class_table.csv/.md` (the full capability map), `margin_calculator.csv/.md`,
`cost_table.csv/.md`, `hours_log.csv`, `method_offsets.json`, `kara_crosscheck.md` (our numbers reproduce Kara
Davis's own outputs).

## Biosphere 2

`01_rainforest_B2/3_data/`: the Matterport scan analysis tables (plant identification, structure, light, large
trees) with their scripts; `01_rainforest_B2/5_code/`: the structure, height and light analyses.

## Not here yet

| Data | Size | Plan |
|---|---|---|
| Drone lidar point clouds (`.las`) | ~15 GB orchard | Arboretum plots are released: [POINT_CLOUDS.md](POINT_CLOUDS.md) |
| Backpack walk point clouds | several GB | Arboretum plots released; orchard later |
| Drone canopy-height and ground rasters | ~100s of MB | same |
| Biosphere 2 Matterport scan | large | held by Biosphere 2 |

Placeholders such as `<SHARED_DATA>`, `<DRONE_DATA>` and `<OUSTER_DATA>` inside logs and JSON files stand for the
folders these files lived in on the machine that ran the analysis.
