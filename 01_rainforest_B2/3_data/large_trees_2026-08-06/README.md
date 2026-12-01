# Large / non-coffee tree detection & canopy crown mapping — Biosphere 2 rainforest

**Date:** 2026-08-06 · **Scan:** structure-from-motion photogrammetric point cloud of the
Biosphere 2 rainforest biome (`rainforest_proxy_45M.laz`, single-return, RGB, no laser intensity).
**Goal:** the next step after the coffee work — detect and measure the larger-diameter, non-coffee
trees, and produce a tree-count / location result for the whole plot.

This folder is the complete, reproducible record: narrative findings, the analysis scripts in
pipeline order, the numeric result tables, and the figures.

---

## Headline result

**Individual-tree location, reliably resolved *from the cloud*: ~22% of the 402 surveyed trees**
(88/402; 75/402 = 19% at the strictest, confident-only setting). The rest are known only from the
field survey, because they sit occluded beneath a closed canopy.

Reliable cloud location splits sharply by canopy layer:

| tier | trees | cloud-reliable | rate |
|---|---|---|---|
| Canopy-forming (field height ≥ 8 m) | 29 | crown delineated in the roof | 21/29 ≈ **72%** |
| Coffee understory (dedicated prior pipeline) | 116 | confident + ambiguous | 67/116 ≈ **58%** |
| Non-coffee mid- & understory | ~245 | occluded, no separable signal | **0%** |
| **All surveyed trees** | **402** | **88** | **≈ 22%** |

Blind top-down detection **without** using the survey coordinates as seeds resolves only ~2% of
canopy-reaching trees — the closed continuous canopy defeats unaided detection.

## Forest vertical structure (all 402 trees, field-measured height)

| layer | count | share |
|---|---|---|
| emergent (≥ 15 m) | 16 | 4.0% |
| canopy (8–15 m) | 13 | 3.2% |
| midstory (3–8 m) | 75 | 18.7% |
| understory (1–3 m) | 153 | 38.1% |
| ground (< 1 m) | 133 | 33.1% |

The plot is a **closed canopy of ~29 tall trees over an understory carpet** (median tree height
1.3 m). That structure — not any method failure — is why blind crown detection caps low.

## The 402 inventory

Every tree in the master list sheet "All" with a species tag and a field survey coordinate.
Location for all 402 comes from the **field survey**, not the cloud (100% survey-located; 383 have a
measured diameter, 390 a measured height). Composition: 130 coffee + 98 cacao = 228 (57%) crop
species; 174 (43%) across 76 other (native canopy / understory) species.

---

## Why individual trunk diameter is NOT recoverable from this cloud

Tested and ruled out, each with a matched empty-ground control (see `FINDINGS_large_trees.md`):
- **Geometry** (point density, circle fit, tight arc fit): non-specific — empty ground fires as much
  as real trunks, at every height band (0.9 m and the full 1.5–8 m column).
- **Multi-return & laser intensity wood-vs-leaf:** impossible — the cloud is photogrammetric
  (single-return, zero intensity), not LiDAR.
- **Colour wood-vs-leaf:** ineffective — in a closed-canopy reconstruction brown/grey is ubiquitous
  (litter, soil, shadow, bark all identical; 45% of points are already bark-coloured).

The limiter is the **data modality** (single-viewpoint photogrammetry over a closed canopy), not the
detector. Per-tree diameter needs terrestrial/mobile LiDAR from inside the understory, or the
field census.

---

## Folder layout

```
FINDINGS_large_trees.md      full narrative: every method tried, results, honest conclusion
figures/                     the maps
  forest_structure_map.png     402 trees over the canopy roof + vertical-structure bar chart
  canopy_crowns_final.png      29 canopy-forming trees + 28 delineated crowns (definitive figure)
  tree_count_map.png           apex detection calibrated against the survey
  crown_map.png                early crown segmentation (superseded by canopy_crowns_final)
results/                     numeric outputs
  all_trees_located.csv        the 402 trees: id, species, scan x/y, DBH, field height, layer
  canopy_crown_metrics.csv     per canopy tree: field height, DBH, apex height, crown area/radius
  *_summary.json               run summaries for each stage
  large_trunk_detections*.csv  the (negative) trunk-detection results, v1–v3
  detected_tree_tops.csv       blind apex detections + survey match
scripts/                     pipeline in order (1a → 7)
  1a/1b/1c  trunk detection: density → circle fit → tight arc fit (all non-specific)
  2         vertical-column test (foliage fills the column 1.5–8 m everywhere)
  3         wood-vs-leaf colour filter test (ineffective)
  4         crown segmentation (canopy height model + watershed)
  5         apex detection calibrated to the survey
  6         forest-structure map (402 trees + layers)
  7         canopy crown map (definitive: 29 canopy trees, 28 crowns)
```

## Reproduction

Scripts run under the `/opt/pointcloud` Python environment (laspy, scipy, matplotlib, numpy).
Data inputs are the local analysis store, not committed here (point clouds are tens of GB):
- `/data/talps_work/rainforest_proxy_45M.laz` — canopy height model source
- `/data/talps_work/coffee_se/stem_band.laz` — dense 0.15–1.0 m understory band (trunk tests)
- `/data/talps_work/coffee_se/registration_final.npz` — survey→scan transform (verified exact)
- `Master_List_B2TRF_Trees_2026copy.xlsx` sheet "All" — the 402-tree survey (coords, DBH, height)

Scripts write their outputs back to the working analysis folder; the copies here are the record of
this run.
