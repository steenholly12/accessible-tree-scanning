# Biosphere 2 rainforest: results (separate study)

[← back to the main page](../README.md) · [where each poster number comes from](../docs/RESULTS_TRACE.md#biosphere-2-box)

One Matterport whole-biome scan of the Biosphere 2 rainforest, compared with a field census of 116 mapped coffee
plants. This study came first; the orchard and Arboretum work extends it. No new scan was made for the poster.

**Start here: [`9_slo_extension/b2_summary.json`](9_slo_extension/b2_summary.json)** holds every Biosphere 2 number on
the poster, recomputed from the tables below and checked against their published values (`checks`).

| Folder | What it holds | On the poster? |
|---|---|---|
| `3_data/field_census/` | **raw field data**: coffee census positions, heights and stem diameters | reference for every row |
| `3_data/scan_analysis_results/` | result tables from the scan pipeline: plant matches, scan vs field, plot structure | **yes**: matched plants, plant size, plot structure |
| `9_slo_extension/` | `b2_summary.json`: the Biosphere 2 rows of the capability map | **yes** |
| `5_code/` | structure, light and height analyses (Python); `step3_height.py` is the original height method, kept to show why it was replaced | structure: yes |
| `3_data/large_trees_2026-08-06/`, `large_tree_biomass_2026-08-08/` | follow-up: larger non-coffee trees, crowns and biomass | crown volume row of the full map only |
| Sensor towers (not included) | Biosphere 2 tower sensor records (light/PAR, radiation, air temperature, humidity) belong to Biosphere 2 and are not published here. Additional data available upon request. | no |

`<B2_PROJECT>` and `<B2_SCAN_DATA>` inside scripts stand for the project folder and the scan-data folder on the
Biosphere 2 workstation where these scripts ran. The scan itself (~50 GB) is held by Biosphere 2.
