# Point clouds (Arboretum)

[← back to the main page](../README.md)

Drone and backpack lidar point clouds for the five analysed Arboretum plots are attached to the
[**pointclouds-arboretum-v1** release](https://github.com/steenholly12/accessible-tree-scanning/releases/tag/pointclouds-arboretum-v1)
(large files are kept out of the repository itself). Open them in CloudCompare (free), QGIS, or R (`lidR`).

| File | What it is |
|---|---|
| `plotN_drone_lidar.las` | YellowScan Explorer drone lidar, flight of 23 April 2025, every point within 25 m of the plot centre |
| `plotN_backpack_lidar.las` | Ouster OS0-128 backpack walk of 27 October 2026, as georeferenced by K. Davis, thinned to one point per 5 cm and shifted vertically onto the drone ground model |

Coordinates: EPSG:32610 (WGS 84 / UTM zone 10N), metres; heights are elevations (subtract the ground to get tree
height). Plot centres are the GEDI shots the plots were laid out on (`03_arboretum/results/2_analysis/gedi/gedi_shots.csv`).
Made by [`export_arboretum_pointclouds.py`](../00_cross_site/scripts/5_public_repo/export_arboretum_pointclouds.py).

## Check against the published results

[`check_arboretum_pointclouds.py`](../00_cross_site/scripts/5_public_repo/check_arboretum_pointclouds.py) reads the
files back and recomputes two plot numbers with the analysis scripts' own rules: canopy cover (share of 0.25 m columns
within 12.5 m with a return above 1.3 m) and the 98th percentile of the tallest point in each 0.25 m cell (P98).
Published values in brackets.

| plot | cover, drone | cover, backpack | P98 drone (m) | P98 backpack (m) |
|---|---|---|---|---|
| 1 | 0.654 (0.653) | 0.708 (0.736) | 12.27 (12.45) | 12.87 (12.68) |
| 2 | 0.298 (0.298) | 0.287 (0.312) | 11.18 (21.52) | 23.01 (22.87) |
| 3 | 0.705 (0.705) | 0.644 (0.674) | 12.38 (12.55) | 12.85 (12.62) |
| 5 | 0.813 (0.813) | 0.844 (0.873) | 16.42 (16.55) | 16.35 (16.27) |
| 6 | 0.391 (0.391) | 0.475 (0.555) | 8.11 (8.46) | 9.16 (9.54) |

- **Drone cover** matches the published value on every plot, so the drone files hold the same points the analysis used.
- **Backpack cover** is 0.02 to 0.08 lower than published. The published analysis placed each walk with its own
  registration on the lab computer; these files use the georeferenced walks from K. Davis. Backpack and drone cover
  still agree within 0.10 on every plot, as in the published result.
- **P98** agrees within 0.4 m on every plot except the drone value at plot 2. Plot 2 is mostly open ground with one tall
  tree: only 2% of its cells are taller than 15 m, so the 98th percentile falls on the edge between the understory
  (about 11 m) and that tree (about 23 m). The published value comes from a smoothed canopy-height raster made in R
  (lidR), which fills crown edges and gives 21.5 m; the raw points give 11.2 m. The points themselves reach 23.9 m.
  Treat plot-level P98 at plot 2 as unstable.
