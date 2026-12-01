# Large-tree biomass, carbon, and crown volume from the rainforest scan

*Analysis date: 2026-08-08. Biosphere 2 rainforest, single whole-biome photogrammetric scan.*

## The two questions

1. **Why does the survey grid not let us find every tree?** We have exact survey
   coordinates for all 402 mapped trees and a verified transform into the scan
   frame, so we can point at where every tree is. Detection still fails for most.
   Why?
2. **For the large trees specifically, can biomass, carbon, and crown volume be
   estimated from the point cloud (or the point cloud with its image overlay),
   even though individual trunk diameter is not recoverable?**

## Method

- **Trees:** the 402-tree master survey list (coordinates, field diameter at breast
  height (DBH), field height by year). Large-tree set = 36 non-coffee/cacao trees
  with field DBH >= 10 cm.
- **Scan crown geometry:** reused the survey-anchored canopy height model and
  watershed crowns (crown area, crown radius, canopy height) from the
  `large_trees_2026-08-06` product, and additionally extracted, for each
  canopy-exposed tree, a **direct 3-D crown volume** as the convex hull of the
  crown points in `rainforest_proxy_45M.laz` (crown points = returns within the
  crown radius whose height above local ground exceeds 5 m).
- **Crown-geometry allometry** (remotely sensible height H and crown diameter CD),
  Jucker et al. 2017, *Global Change Biology* (angiosperm):
  - above-ground biomass: `AGB = 0.016 (H*CD)^2.013 * exp(0.204^2/2)` kg
  - trunk diameter: `DBH_pred = 0.557 (H*CD)^0.809 * exp(0.056^2/2)` cm
- **Field-truth biomass** (validation reference), Chave et al. 2014, *Global Change
  Biology* pantropical: `AGB = 0.0673 (rho * DBH^2 * H)^0.976` kg, basic wood
  density rho assumed 0.60 g/cm^3 (pantropical mean; biomass scales as rho^0.976,
  so the estimate rescales trivially once species wood densities are applied).
- **Carbon** = 0.47 x biomass (IPCC default).

## Q1 - Why the grid does not find every tree

The limit is the **sensing modality, not the search method**. A single-viewpoint
structure-from-motion photogrammetric scan reconstructs only the surfaces its
cameras can see, so over a closed canopy it reconstructs the **canopy skin** and
almost nothing beneath it.

- Only **29 of 402 trees (7.4%)** are canopy-forming (field height >= 8 m). The
  median tree is **1.3 m** tall - an understory carpet under a few tall trees.
- Field height vs the scan's canopy-surface height directly above each tree
  correlate at **r = -0.04 across all 402 trees** (no relationship). For the tall
  trees alone it rises to r = 0.39. In other words, for 93% of trees the canopy
  surface the scan sees at their coordinate belongs to a **taller neighbour**, not
  to them.
- Concrete illustration: the largest-diameter tree in the plot (R1167, *MalGla*,
  179 cm DBH) is only 3.5 m tall. The scan assigns it an 11 m "crown" - which is
  the canopy of a taller tree standing over it.

**So the grid gives location, not signal.** Knowing exactly where an understory
trunk is does not help when the sensor never saw it. This is the same wall the
coffee-stem detection and the large-trunk detection both hit, quantified here for
the whole census.

## Q2 - Large-tree biomass, carbon, and volume

**Per-individual trunk diameter is not recoverable**, even for canopy-exposed
trees: scan crown geometry predicts field DBH at only r = 0.06 (all exposed) to
0.39 (emergent, crown volume). The deeper reason is intrinsic to this stand -
even **field height predicts field DBH at only r = 0.24** (r = 0.11 for
emergents). This is a species-rich planting where architecture and wood density
vary widely, so the height-diameter relationship any remote proxy relies on is
itself loose.

**But 3-D crown volume carries real biomass signal, and the 3-D point cloud beats
the 2-D canopy model:**

| predictor (canopy-exposed / emergent >=15 m) | vs field DBH | vs field biomass |
|---|---|---|
| crown **volume** (3-D convex hull, point cloud) | 0.18 / **0.39** | 0.45 / **0.52** |
| crown **area** (2-D canopy height model) | 0.14 / 0.04 | 0.29 / 0.10 |

The flat crown-area metric is nearly useless for the emergent trees (r ~ 0.04-0.10);
the 3-D crown volume recovers a moderate relationship (r ~ 0.39-0.52). **The value
of the point cloud over a rasterised canopy model is precisely its third
dimension.**

**What the scan can therefore deliver for the large canopy trees:**
- A **directly measured 3-D crown volume** per tree (emergent crowns ~ 100-590 m^3;
  see `results/large_tree_biomass.csv`).
- A **stand-level** above-ground biomass / carbon estimate for the 26 canopy-exposed
  large trees: ~5.5 Mg biomass / ~2.6 Mg carbon (rho = 0.6; order-of-magnitude, not
  per-individual accurate).
- These are ecosystem-scale products, not per-tree inventory. Per-tree biomass
  still needs the field DBH.

## Workarounds and path forward

1. **Use 3-D crown volume, not 2-D crown area.** Already a large improvement
   (r 0.04 -> 0.39 for emergent DBH). This is the single cheapest gain and it is
   free from the existing data.
2. **Restrict biomass claims to the canopy-exposed / emergent trees** - the only
   trees the scan actually reconstructs. The understory is out of reach for this
   modality regardless of method.
3. **Learn the allometry instead of borrowing it.** Because this stand's own
   height-diameter relationship is weak, the generic pantropical equations
   under-perform. Train a stand-specific model (crown volume + height + crown area
   + colour/texture features -> biomass) against the **December 2026 field census**.
   This is the learned-allometry step already planned for the next research phase,
   and this analysis shows crown *volume* is the feature that carries the signal.
4. **Use the image overlay for species identity.** The scan's embedded per-sweep
   images (in the E57) give species, hence species-specific wood density, which
   tightens the Chave reference and the learned model far more than the assumed
   rho = 0.6.
5. **Fuse a metric reference (drone LiDAR)** to fix crown segmentation and height
   scale, removing the neighbour-crown mis-assignment that caps the current result.

## Honest limitations

- Single-scan closed-canopy photogrammetry: no penetration, understory occluded.
- Small sample (26 exposed / 16 emergent large trees); correlations are indicative.
- Wood density assumed constant (rho = 0.6); species-level values will change
  absolute biomass (not the scan-vs-field relationship).
- Crown segmentation from a rasterised model mis-assigns interlocking crowns; the
  3-D volume extraction reduces but does not remove this.

## Files

- `analyze_large_tree_biomass.py` - main analysis (allometry + cloud crown volume)
- `refine_and_report.py` - predictor comparison + figures C/D
- `results/large_tree_biomass.csv` - per-tree: field DBH/height, scan crown
  diameter/height, predicted DBH, scan biomass, Chave reference biomass, carbon,
  crown volume
- `results/biomass_summary.json`, `results/predictor_comparison.json`
- `figures/A_field_vs_cloud_height.png` - the occlusion result (Q1)
- `figures/B_dbh_pred_vs_field.png` - trunk-diameter recovery (fails per-individual)
- `figures/C_crownvol_vs_dbh.png` - 3-D crown volume vs DBH (the positive result)
- `figures/D_crownvol_vs_agb.png` - crown volume vs biomass

## Provenance and disclosure

Data are the author's own measurements (Biosphere 2 rainforest scan and mapped
census). Analysis code and this write-up were produced with assistance from Claude
Code (Anthropic); every number is reproducible from the scripts and the cited
input files. Allometric equations are from the cited primary literature (Jucker et
al. 2017; Chave et al. 2014); carbon fraction from IPCC default.
