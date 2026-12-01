# Large-diameter / non-coffee tree detection — findings (2026-08-06)

**Goal:** the next step after the coffee work — detect and measure the LARGER-diameter, non-coffee
trees in the Biosphere 2 rainforest scan, starting with the biggest trunks (they should be the
easiest case).

**Data:** dense stem band `/data/talps_work/coffee_se/stem_band.laz` (37.8 M pts, HeightAboveGround
0.15–1.00 m, RGB + intensity + return counts), full-height proxy `rainforest_proxy_10M.laz` (same
frame). Survey→scan transform (verified exact): `P_scan = t + [-sx, sy] @ R.T`
(`registration_final.npz`). Target set = 36 non-coffee/cacao trees with tape DBH ≥ 10 cm from
`Master_List_B2TRF_Trees_2026copy.xlsx` sheet "All"; largest are MalGla 179 cm, Hura 49 cm,
ArePin 43 cm, Ceiba 37 cm, Pterocarpus 33 cm. **Negative control baked into every run** (the lesson
from the 2026-08-05 coffee retraction): CONFIDENT coffee stems + random empty vegetated locations.

## What was run (three geometric detectors + one confirmatory test)
- **v1 — density / vertical-continuity.** Non-specific: fired 21/36 large but also 45/54 coffee and
  57/80 empty ground. Diameter vs DBH r = −0.11. (`detect_large_trunks.py`)
- **v2 — circle fit, wide window.** Fit a big circle to the whole neighbourhood → identical feature
  distributions for large / coffee / control (diam ≈ 0.82 m, frac_in ≈ 0.2, rms ≈ 0.023 m for all).
  (`detect_large_trunks_v2.py`)
- **v3 — tight adaptive circle/arc fit** (standard terrestrial-laser stem method; window tracks the
  fitted radius, excludes foliage, allows one-sided arcs for single-scan occlusion). Diameters became
  trunk-scale (~20–30 cm, RMS ~1.7 cm) BUT the classes stayed indistinguishable — median frac_in
  LARGE 0.49 / COFFEE 0.49 / CTRL 0.55; the empty-ground control fired **as much or more** than the
  targets at every operating point (e.g. LARGE 4/36, COFFEE 5/54, CTRL 22/80). Diameter vs DBH
  r = −0.50. (`detect_large_trunks_v3.py`)
- **Vertical-column test** on the full-height proxy (`vertical_column_test.py`): median points in a
  tight 0.35 m column above local ground —

  | height band | LARGE (n=20) | CONTROL (n=40) |
  |---|---|---|
  | 1.5–3 m | 194 | 150 |
  | 3–5 m   | 383 | 389 |
  | 5–8 m   | 526 | 332 |
  | **8–12 m** | **478 (85% occupied)** | **0 (38% occupied)** |

## Conclusion (verified, not asserted)
**Geometry/density alone cannot isolate a trunk at ANY height in this scan.** The Biosphere 2
rainforest is a dense closed-canopy system: foliage fills the vertical column almost everywhere from
1.5–8 m, so a trunk is geometrically indistinguishable from the vegetation around it — the same wall
the coffee re-run hit, now confirmed for large trees with a matched control at four height bands.
This is a property of the single-scan closed-canopy data, not of the method.

**One usable signal did emerge:** at **8–12 m**, large trees have a persistent column (crowns reach
the canopy) where empty locations do not. That is **crown/emergent-tree presence**, not a measurable
trunk — it can *locate* big-crowned dominants (strongest: ArePin R1098/R1099, PacAqu R1148, R1100,
Pterocarpus R1153) but cannot give DBH.

## Wood–leaf discrimination — tested, and the modality forecloses it (2026-08-06, same session)
The retraction doc named wood–leaf discrimination as the only path. Testing it revealed a decisive
**data-provenance fact**: `stem_band.laz`, `rainforest_full.laz` (2.1 B pts) and the proxies are
**100% single-return, zero-intensity, RGB — i.e. structure-from-motion photogrammetry, NOT LiDAR**
(consistent with `run_sfm.sh`/`run_mvs.sh` in `coffee_se/`). Therefore:
- **Multi-return wood-leaf: impossible** — every point is `number_of_returns=1`, `return_number=1`.
- **Intensity/radiometric wood-leaf: impossible** — intensity is identically 0 everywhere.
- **Colour wood-leaf (the only radiometric channel): tested and fails.** Per-point filtering to
  bark-coloured points (excess-green ≤ threshold), then re-running the arc-fit detector on the woody
  subset, does NOT separate — the empty control fires ≥ the large trees at every threshold
  (e.g. EXG≤−20: LARGE 11/36, COFFEE 14/54, CTRL 25/80; diameter r≈−0.3), because in a closed-canopy
  photogrammetric cloud brown/grey is ubiquitous (dead leaves, litter, soil, shadow, bark; 45% of the
  cloud is EXG≤0). (`wood_color_filter_test.py`)

## Revised conclusion — the LIMITER IS THE DATA MODALITY
Across geometry (density, circle/cylinder), vertical structure (four height bands), and every
radiometric channel present (returns/intensity absent; colour ineffective), **no signal in this
single-scan photogrammetric closed-canopy cloud isolates an individual understory/subcanopy trunk.**
This is a property of structure-from-motion over a closed canopy — cameras (like a single scan) barely
reconstruct occluded interior trunks — not of the detector. A learned LiDAR segmenter (SegmentAnyTree)
is trained on multi-return LiDAR with intact trunk geometry and is unlikely to transfer to this cloud.

## Crown-based mapping — DONE (2026-08-06, same session), the productive result
Pivoted from trunks to crowns (photogrammetry reconstructs the canopy *surface* well). Built a Canopy
Height Model from `rainforest_proxy_45M.laz` (0.25 m grid; ground = 5th-percentile per 2 m block; roof
= max Z per cell − ground; cached `_chm_cache.npz`). Scripts: `crown_mapping.py`, `tree_count_map.py`,
`forest_structure_map.py`, `canopy_crowns_final.py`. Figures: `forest_structure_map.png`,
`canopy_crowns_final.png`. Tables: `all_trees_located.csv`, `canopy_crown_metrics.csv`.

**What the data actually is (the reason blind detection caps low):** field heights (master list Height
cols, newest-first) show **median tree height 1.3 m** — the plot is a CLOSED CANOPY of a FEW tall trees
over an understory carpet. Vertical structure (402 trees): **16 emergent (≥15 m), 13 canopy (8–15 m),
75 midstory (3–8 m), 153 understory (1–3 m), 133 ground (<1 m).** Blind top-down apex detection
therefore finds only ~10–95 crowns and matches ~2% of survey trees — not a method failure, the canopy
is nearly continuous and made of few individuals. Cloud canopy-top vs field height: r≈0 across all
trees (cloud sees the roof), r≈0.39 for the 29 tall trees.

**Delivered result:** all **402 trees located** (survey-anchored) over the cloud canopy roof; the
**29 canopy-forming trees (field ≥8 m) identified and 28 crowns delineated** (seeded watershed at the
tall-tree locations, 8 m radius cap; crown area median ~45 m², total canopy cover ~1625 m²). This is
the clear, high-count, truthful location product the closed-canopy photogrammetric data supports —
individual trunk DBH is not recoverable, but every tree is located, height-classed, and the canopy
formers are crown-mapped.

## The genuinely productive paths (honest)
1. **Crown-based mapping on THIS data** — plays to photogrammetry's strength (it reconstructs the
   canopy *surface* well). The one signal that DID separate large trees from empty ground was 8–12 m
   **crown presence** (85% vs 38% occupied). Segment crowns from the canopy-height model, link each to
   a survey coordinate/species, and analyse per-crown. This maps the large/emergent trees by crown,
   not trunk (no DBH from the cloud).
2. **New sensing for trunks/DBH** — terrestrial or mobile LiDAR from *within* the understory
   (multi-return, sees trunks through gaps, records intensity): the standard stem-mapping modality
   (Liang et al.). The current photogrammetry cannot do it.
3. **December 2026 all-tree field census** (diameter + height) — represent individual large trees from
   field measurements + survey coordinates directly; no cloud extraction needed.

## Files
`detect_large_trunks.py` (v1), `detect_large_trunks_v2.py`, `detect_large_trunks_v3.py`,
`vertical_column_test.py`; outputs `large_trunk_detections*.csv`, `summary*.json`. All reran in ~70 s
on `/opt/pointcloud` (laspy/scipy).
