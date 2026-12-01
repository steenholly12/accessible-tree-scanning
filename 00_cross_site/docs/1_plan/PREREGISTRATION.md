# Pre-registration — SLO Extension: Sensor-Reliability Across Arboretum, Bartleson, and Biosphere 2

**Author:** Holly Steen (Cal Poly SLO). **Drafted:** 2026-10-19.
**Status:** FROZEN 2026-10-19 (the Git commit that set this line is the freeze timestamp).
Per-site thresholds and their sources: `ERROR_THRESHOLDS.md` (frozen with this file).
After freezing, any change is logged in Section 13 (Deviations) with a date and reason; the original text stays.

**Why pre-register at all.** Deciding the tests, thresholds, and inclusion rules *before* looking at
results separates predictions from post-hoc explanations (Nosek et al. 2018) and is recommended
practice in ecology (O'Dea et al. 2021). This project has already had one retraction caused by
drifting criteria (the B2 coffee-stem result, `03_DATA/large_trees_2026-08-06/FINDINGS_large_trees.md`),
so where a metric fails must be a finding, not a moving target.

---

## 0. Disclosure — what had already been seen when this was written

Thresholds below were chosen from the literature, but some results already existed. They are listed
so a reader can judge for themselves:

| Result already seen | Source | Treated as |
|---|---|---|
| Arboretum drone vs field height: 61/81 matched, bias +0.90 m, MAE 1.83 m, RMSE 3.19 m | Kara Davis, `height_comparison_within_footprints_04m.xlsx` (Aug–Sep 2026) | Known baseline |
| Bartleson drone vs field height, 200/204 matched, bias +0.40 m, MAE 0.41 m | Kara Davis, Dalponte notebook (2026-10-05) | Known baseline |
| Bartleson field footprint 9 pilot: Ouster–drone offset 2.0 m; Ouster/drone/fused vs field (Section 14) | This project, 2026-10-19 | **Pilot** — excluded from confirmatory claims |
| All Biosphere 2 Matterport results | B2 poster / `03_DATA` | Fixed, reported as-is |

**Confirmatory** (not yet seen): Ouster and fused results at every Bartleson footprint other than 9,
all Arboretum Ouster results, all near-ground structure, crown, and stem/DBH results, and GEDI
footprint simulations.

---

## 1. Question and design

**Question.** For accessible sensors — walked backpack Ouster OS0-128 lidar, YellowScan drone
lidar, GEDI, and (B2) a consumer Matterport scan — which tree-structure metrics does each sensor,
alone or fused, measure reliably enough to replace field measurement, and does that pattern change
across structurally different sites?

**What makes this distinct from Kara Davis's MS work** (same sites, shared data): her question is
biomass/carbon accuracy by method. This project does **not** estimate biomass. It tests structural
reliability, registration of a GNSS-free backpack scan, and whether fusion adds information below the
canopy.

**Sites.**
| Site | Structure | Sensors | Role |
|---|---|---|---|
| Bartleson lemon orchard (4A/4B, planted 1996) | Short (2–4 m), regular, open-grown | Drone (flown 2026-08-29), Ouster (2026-09-22, 2026-10-13), GEDI V3, field | Easy-structure case; full sensor stack |
| Cal Poly Arboretum | Tall, mixed species, multi-stem, closed in places | Drone (flown 2025-04-23), Ouster (status to confirm), GEDI V3, field | Hard-structure case |
| Biosphere 2 rainforest | Enclosed, closed canopy | Matterport (photogrammetry, not lidar) | Understory / sensor-limited comparison only |

**Unit of analysis:** the individual tree (crown-level, see 2.3); GEDI is analysed per footprint.

---

## 2. Inclusion, exclusion, and matching rules

### 2.1 Which trees count
- **Bartleson:** every tree in the field layer with a field height, in all 11 field footprints
  (204 trees). Excluded *only* because they aren't trees: `OUS1 F6`, `Wind turbine height test`,
  `Tall eucalyptus test` (hard-coded in `scripts/slo_common.py: NON_TREE_LABELS`).
- **Arboretum:** every tree record inside or partly inside the six measured GEDI footprints with a
  field height (81 records; 65 trees with complete height + DBH).
- **B2:** the 116 mapped coffee plants (validated tier). Census trees are a separate, secondary tier,
  added only when position, field measurement, and scan coverage all check out.
- **Never** exclude a tree because of its sensor error. Gross errors (|error| ≥ 5 m) stay in the primary
  statistics. A secondary analysis without them may be reported, labelled as such.

**Why:** if you exclude by sensor error, the sensor looks better than it is. The 5 m flag follows
Kara's existing notebook, so it isn't a new knob.

### 2.2 Matching sensor trees to field trees
- One-to-one nearest-neighbour matching within a cap: **4.0 m Bartleson** (≈ median crown diameter,
  4.37 m), **5.0 m Arboretum** (Kara's existing rule). Report median match distance.
- **Why:** restricted nearest-neighbour matching is the standard in individual-tree-detection benchmarks
  (Kaartinen et al. 2012; Eysn et al. 2015). The cap must stay below tree spacing so a tree can't
  be matched to its neighbour.
- **Known limitation:** Bartleson field positions were logged by iPhone 16e (Field Maps reports
  10 m horizontal accuracy for every record; no Arrow 100 receiver recorded). Matching therefore relies on the
  regular orchard grid. For the drone and Ouster heights the extraction is position-based (Section 4.1), so position
  error is part of the measured error, and it is reported as such.
  *Correction 2026-10-20:* the positions **are** Arrow 100 positions. The Arrow streams over Bluetooth into the
  iPhone's location services, so Field Maps records "iPhone 16e" with a nominal 10 m. The ~2 m error was a
  **datum mismatch** (Arrow SBAS ≈ ITRF2020 at the current epoch vs the drone's NAD83(2011) epoch 2010), not
  phone-grade GNSS. It is corrected by the Section 13 amendment of 2026-10-20.

### 2.3 Multi-stem trees
An individual is defined at the **crown** level. Stem count is recorded as a descriptor. Multi-stem
DBH uses the equivalent diameter √(Σdᵢ²), as in the Arboretum workbook.

### 2.4 Footprint naming crosswalk — `results/0_setup/footprint_crosswalk.csv` (`scripts/0_setup/00_footprint_crosswalk.py`)
Field footprints are numbered on the Field Maps map in reading order (top→bottom, left→right). GEDI
labels and Ouster clip names (`F1`, …) use GEDI shot labels instead. The crosswalk is built from
**coordinates, not names**: each field footprint's tree centroid is matched to the nearest GEDI shot
(must lie within the 12.5 m footprint radius). All 11 match within 0.6–4.8 m. Ouster `F1` = GEDI
Label 1 (shot 78141100200076577, 2020-04-29) = **field footprint 9**.
**Field footprints 1 and 2 are 2024-07-26 GEDI Version 2 shots with no Version 3 counterpart**
(the nearest V3 shots are 150 m and 97 m away). The V3 quality filter or reprocessing dropped them.
They are kept for every lidar-vs-field analysis. In the GEDI analysis (Section 9) they are reported
separately as V2 shots.

### 2.5 Which Ouster footprints count
- **Confirmatory set = every Bartleson field footprint with a 2026-10-13 Ouster walk georeferenced by
  the data cutoff (2.7).** The 10/13 walks are primary because they are the most complete. 9/22 walks are
  used only for the partial repeat check (7, step 5a). Inventory: `results/bartleson/1_georeferencing/ouster_inventory.csv`
  (footprint, walk file, georeferenced Y/N, date), filled in as clips are produced. Field footprint 9
  is the pilot (Section 14) and is reported separately.
- **Clip-usability rule** (`01_ouster_drone_registration.py`): a clip enters the Ouster arms only if the
  best Ouster-vs-drone canopy correlation is ≥ 0.30 **and** the offset uncertainty is ≤ 1.0 m. Below that,
  the data-driven correction itself can't be trusted. Excluded clips are listed with the reason, never dropped silently.
  *Why 0.30:* below r = 0.3 a correlation is conventionally "negligible to weak" (Mukaka 2012), so the
  peak can't be told apart from noise. *Why 1.0 m:* it keeps the corrected position inside the
  MARGINAL placement band (Section 3).

### 2.6 Time gaps between captures
Bartleson: drone 2026-08-29; field 2026-08-18 to 2026-10-04; Ouster 2026-09-22 / 2026-10-13. Arboretum:
drone 2025-04-23; field and Ouster 2026. **Rule:** days between each tree's field visit and each sensor's
capture are recorded as a covariate and shown in the error diagnostics. Trees with a field note of pruning,
removal, hedging or replanting between captures are excluded *before* analysis, and listed. Trees are never
excluded because the gap is large. *Why:* growth or management between dates is a real source of
disagreement. Recording it explains error without hiding it, and an exclusion based on a field note
doesn't depend on sensor error.

### 2.7 Data cutoff
No new field, Ouster or drone data enter the confirmatory analysis after **2026-11-06 23:59 PT**
(the analysis freeze in the project schedule). Later data can only appear as clearly labelled post-cutoff additions.

---

## 3. Registration of the Ouster to the drone frame

**Why it matters.** The Ouster OS0 has no GNSS; its cloud is in a local SLAM frame. It is placed with
Arrow 100-surveyed bucket ground-control points in QGIS, horizontal only, so Z stays local. Every
Ouster-vs-field and fused number depends on this placement. In the pilot, the as-georeferenced Ouster
heights went from r = 0.25 against the drone to r = 0.94 after correcting a 2 m offset. Registration
quality is therefore reported as a **result in its own right**: how well can bucket GCPs place a
GNSS-free backpack scan?

**Steps** (`scripts/1_georeferencing/01_ouster_drone_registration.py`):
1. Convert Ouster XY (UTM 10N) to the drone frame (EPSG:6423).
2. Build the Ouster ground (2nd percentile of Z per 1 m cell, ≥ 20 points) and normalize heights.
3. Rasterize the Ouster canopy onto the 0.25 m drone CHM grid. Shift ±6 m in 0.25 m steps and take the
   shift that maximizes canopy-cell correlation (image cross-correlation registration).
4. Report: offset as georeferenced, its uncertainty (radius of shifts within 0.02 r of the peak), r
   before and after.
5. **Both arms are reported**: "as georeferenced" (tests the GCP method) and "after correction"
   (tests the sensor itself). The *corrected* arm is primary for sensor accuracy. The
   *as-georeferenced* arm is primary for the registration question.
6. **Bucket GCP log.** Export the Arrow 100 bucket points from Field Maps with their recorded
   horizontal accuracy, fix type, satellite count and correction age (`results/bartleson/1_georeferencing/bucket_gcps.csv`). The
   PASS ceiling (0.60 m) assumes the receiver performed to spec, and the log shows whether it did. If
   any bucket's recorded accuracy is worse than 0.60 m, that clip's registration class is reported
   against the recorded value, and the receiver, not the method, is named as the limit.

**Thresholds — horizontal offset as georeferenced:**
| Class | Offset | Why |
|---|---|---|
| PASS | ≤ 0.60 m | Upper bound of the Arrow 100's real-time SBAS spec (30–60 cm; Eos Positioning). A GCP method can't be expected to beat its receiver. |
| MARGINAL | up to ½ the site's median crown radius: **1.10 m Bartleson** (4.37 m ÷ 4), **1.68 m Arboretum** (6.73 m ÷ 4) | A field position still lands inside its own crown. |
| FAIL | above that | Tree-level pairing becomes ambiguous between neighbours. |

Published fused backpack + UAV pipelines that use automated tree-position matching report sub-metre
registration (e.g., the QuadrantSearch method). The thresholds above are set from our receiver and
tree spacing, not from those methods.

**Also reported:** the vertical datum is not tested, because the Ouster Z is local. All Ouster heights are
relative to the Ouster's own ground.

---

## 4. Primary metric — tree height

**Why it's the primary metric.** It's measurable by every sensor and by the field crew. It's the
quantity GEDI reports. And B2 already has a height result (MAE 0.885 m, n = 12) for cross-site comparison.

### 4.1 Extraction rules (`scripts/2_analysis/02_height_vs_field.py`)
- **Field:** hypsometer total height.
- **Drone:** max CHM cell within 1.5 m of the field position (≈ ⅓ median crown diameter).
  Secondary: Kara's Dalponte-segmented treetop height.
- **Ouster:** 99.5th percentile of normalized height within 1.5 m, ≥ 50 points, full circle inside the clip;
  otherwise "not observed". (The 99.5th percentile rather than the max is used because single stray
  returns survive SLAM.)
- **Fused:** max(drone, Ouster) where both observe the tree.

### 4.2 Statistics
Bias, MAE, RMSE, **relative RMSE (% of mean field height)**, Bland–Altman 95% limits of agreement
(Bland & Altman 1986), Lin's concordance correlation coefficient (CCC; Lin 1989), Pearson r, and
percentile-bootstrap 95% CIs (2000 resamples, seed 20261019, **resampling footprints, not trees**,
because trees in one footprint are not independent). Equivalence: two one-sided tests at ±10% of mean
field height (Lakens 2017).

### 4.2a How a class is assigned (applies to every metric in this plan)
The class comes from the **point estimate**. If the metric's 95% bootstrap CI crosses a class boundary,
the class is labelled **"(uncertain)"**, e.g. "MARGINAL (uncertain)". The CI is always reported next to the
class. *Why:* a point estimate alone overstates certainty with n ≈ 15–200, and a CI-only rule would let
small samples avoid ever failing. Koo & Li (2016) likewise recommend judging reliability by the CI, not
the point value. Implemented in `slo_common.classify()`.

### 4.3 Thresholds — relative RMSE vs field
| Class | Relative RMSE | Why |
|---|---|---|
| PASS | ≤ 10% | The USDA Forest Service accuracy standard for field-measured total height is a 10% tolerance (FSVeg Common Stand Exam, Appendix L). Handheld/backpack MLS achieves 2–10% (Hyyppä et al. 2020); UAV lidar in orchards reaches RMSE 0.09 m (Hadas et al. 2018). |
| MARGINAL | 10–20% | Up to double the field tolerance. Still useful for plot-level summaries, not tree-level substitution. |
| FAIL | > 20% | Error is a large fraction of the quantity being measured. |

### 4.3a Orchard vs forest / arboretum settings
**Decision: one threshold set for all settings.** Full per-site tables and source-by-source
justification: `ERROR_THRESHOLDS.md`.
- **Why one set.** The question is whether reliability *changes* across structure. If thresholds
  differed by site, that difference would be partly built in rather than observed. The USDA 10% height
  tolerance applies to any tree, and orchard-specific UAV lidar studies report errors well *below* it
  (RMSE 0.09 m; Hadas et al. 2018). So the orchard literature argues for stricter thresholds, not looser ones.
- **Considered and rejected (Option B):** widen only the Arboretum MARGINAL band to 25%. Sources
  show larger *absolute* field error on tall, complex trees (Wang et al. 2019; Sibona et al. 2017), but
  no source found gives a relative-error basis for 25%, and hypsometer repeatability work points the
  other way (`ERROR_THRESHOLDS.md` s2). It can be revisited only before Arboretum Ouster results are
  seen, and only with a new source logged in Section 13.
- **Either way:** report RMSE in metres as well as %, because relative error is inflated for short trees
  (10% of a 3 m lemon tree is only 0.30 m).

### 4.4 The fusion question for height
Fusion is **worthwhile** for height only if the upper 95% CI of fused RMSE is below the best
single-sensor RMSE. **Prediction (stated in advance):** fusion will *not* help height at Bartleson,
because the drone already sees the tops of short, open-grown trees. It *may* help at the Arboretum if
the Ouster under-reads tall crowns (OS0 range ≈ 35 m at 10% reflectivity per reseller specs; confirm against the Ouster OS0 hardware manual rev7 in SharePoint `Ouster/`) and the drone misses occluded
sub-canopy trees.

### 4.5 Reference check (is the hypsometer the weak link?)
Field height isn't truth. Field measurements can be less reliable than lidar, depending on crown shape,
species, and stand complexity (Wang et al. 2019; Sibona et al. 2017), and common field methods carry
substantial method error (Larjavaara & Muller-Landau 2013). **Rule:** if the two lidars agree with
each other (CCC) better than either agrees with the field, the field reference is flagged as limiting.
The result is then reported as "sensors agree; reference uncertain", not "sensor fails".

### 4.5a Error diagnostics (`scripts/2_analysis/03_height_error_diagnostics.py`) — never change the primary class
For every height comparison, report alongside the class:
- **Precision vs bias.** SD of errors vs mean error. A constant offset is a calibration or definition
  issue (e.g., where the hypsometer sights the top of a rounded crown). Scatter is a measurement issue.
- **Robust spread.** NMAD = 1.4826 × median absolute deviation (Höhle & Höhle 2009). Also the share
  of squared error from the 5 worst trees.
- **Tall-neighbour flag.** The search circle contains CHM > 2× the tree's field height. No lemon tree
  exceeds 4 m, so such a cell is a non-orchard object (e.g., windbreak tree) captured because of field
  position error.
- **Search-radius sensitivity** (0.5–2.5 m). Separates position error (small radii miss the apex) from
  neighbour capture (large radii pick up adjacent crowns).
- **Paired bootstrap** of RMSE differences between sensors on the same trees (does one sensor really
  beat the other?).

### 4.6 Why correlation (r) is *not* a pass/fail criterion — change from the 2026-09-29 plan
The earlier plan used r bands (< 0.3 fail, 0.3–0.6 marginal, > 0.6 reliable). That is dropped as a
decision rule. Correlation measures association, not agreement, and depends on the range of the
data (Bland & Altman 1986; Mukaka 2012). Bartleson heights span only 2.0–3.9 m, so r is uninformative
there even when errors are small. r is still reported with a 95% CI (precision depends strongly on n:
Bonett & Wright 2000).

---

## 5. Completeness (detection)

**Definition:** % of field trees the sensor observes (Ouster: ≥ 50 points inside the 1.5 m circle;
segmentation: matched treetop). The max-CHM drone extraction always returns a value, so its completeness
is not meaningful. Use the segmented-treetop arm instead.

| Class | Completeness | Why |
|---|---|---|
| PASS | ≥ 90% | UAV lidar separated 92% of orchard trees (Hadas et al. 2018). Best single-scan TLS stands reach ~75% completeness / 90% correctness only in easy stands (Liang et al. 2018). |
| MARGINAL | 70–90% | |
| FAIL | < 70% | ALS individual-tree detection averaged ~47% in heterogeneous forest (Eysn et al. 2015), the regime the Arboretum partly resembles. |

---

## 6. Secondary metric — crown size

**Why secondary, and why there is no field validation.** Crown diameter is only obtained from the
drone. The Bartleson SOP assigns it to the drone, and no field crown-spread measurement exists or is
planned. Crown is therefore **not** an accuracy test against the field. It is a **cross-sensor
agreement** test: does the walked Ouster, seeing crowns from below, give the same crown size as the
drone seeing them from above? Agreement shows the metric is sensor-robust. It does not show either
sensor is correct. That limitation is stated in the Methods.

**Steps** (`scripts/2_analysis/04_crown_agreement.py`, to write):
1. **Segment each sensor independently.** Build an Ouster canopy raster on the same 0.25 m grid
   (after the step-1 correction), then run the same smoothing + `lmf` + Dalponte parameters as Kara's
   drone segmentation. The Ouster crown is *not* cut out with the drone polygon, because that would
   build agreement in.
2. Pair Ouster and drone crowns by treetop distance (≤ ½ crown radius, Section 3 rule) and to field trees.
3. **Bartleson:** primary = **across-row** crown width (perpendicular to the row azimuth), because lemon
   rows grow into a near-continuous hedge, so along-row crown limits are set by the algorithm, not the
   tree. Secondary = along-row width and equivalent-area diameter 2√(A/π). The two perpendicular widths
   follow Popescu et al. (2003). **Row azimuth** per footprint = the axial circular mean of the vectors
   from each field tree to its nearest neighbour (in-row spacing is the shortest), checked visually against
   the drone CHM, and recorded in `results/bartleson/2_analysis/row_azimuth.csv`. Width = extent of the crown's points
   (> 1 m height) projected onto the across-row axis, trimmed to the 2nd–98th percentile to drop stray
   points. **Arboretum:** primary = equivalent-area diameter.
4. Volume: alpha-shape as primary, convex hull as secondary (convex hulls overestimate; Ma et al. 2025).
5. Only footprints with a registered Ouster clip.

**Thresholds (Ouster vs drone):** relative RMS difference PASS ≤ 10%, MARGINAL 10–22%, FAIL > 22%,
and Lin's CCC PASS ≥ 0.95, MARGINAL 0.90–0.95, FAIL < 0.90 (McBride 2005). Both must meet a class for
it to be assigned. Sources for 10% and 22%: `ERROR_THRESHOLDS.md` s4.

---

## 7. Near-ground vertical structure — the core fusion test

**Why:** this is where fusion should matter. The drone sees from above and the Ouster from below.
Ladder fuels (2–4 m cover) separate treated from untreated forest (Kramer et al. 2014), and vertical
continuity / ladder fuels predict California wildfire severity better than canopy volume in
extreme conditions (Hakkenberg et al. 2024). This also ties to the B2 height-band occupancy result
(85% vs 38% occupied at 8–12 m).

**Steps** (`scripts/03_near_ground_structure.py`, to be written):
1. Voxelize each registered cloud at 0.25 m within each footprint. Height bands: 0–0.5, 0.5–1, 1–2,
   2–4 m, > 4 m.
2. Per band: occupancy = share of 0.25 m × 0.25 m columns **inside the 25 m-diameter footprint
   circle** that contain ≥ 1 return in that band (the denominator is the footprint area, the same for every
   sensor). Sensor completeness = columns occupied by the sensor ÷ columns occupied by the union.
   **Negative control:** 30 random points per footprint, each ≥ 2.5 m (half the tree spacing) from every
   field tree, scored with the same 1.5 m circles used for trees, seed 20261019.
3. **Which Ouster data.** The 2026-10-13 walks are primary (most complete). No footprint was walked
   twice in full. The 2026-09-22 walks cover footprints only partly, and the backpack mount was
   later set to medium height to reduce jitter.
4. **Fusion gain** per band = union occupancy − best single-sensor occupancy.
5. **Uncertainty without a repeat walk.** "Scan-to-scan noise" here does *not* mean backpack shake
   (jitter, already reduced by the medium mount height). It means two walks of the same trees giving
   slightly different clouds, from a different path (different occlusion), SLAM drift, and wind-moved
   leaves. With no repeat walk it is estimated in two ways:
   (a) **Partial repeat:** wherever a 9/22 walk overlaps a 10/13 walk, compare band occupancy on the
       overlapping voxels only. ICC(2,1) is reported with Koo & Li (2016) labels, as descriptive context only:
       the two walks differ in mount height, so this is an upper bound on noise.
   (b) **Spatial bootstrap:** resample 5 × 5 m blocks within the footprint to get a CI on each band's occupancy.

**Thresholds.**
| Class | Rule | Why |
|---|---|---|
| Fusion WORTHWHILE in a band | gain > the upper 95% bootstrap CI half-width of the best single sensor's occupancy | A gain inside sampling noise is not a real gain (Bland & Altman 1986 logic) |
| Negative control | occupancy at tree positions exceeds randomly placed between-row locations in the same footprint, with non-overlapping 95% CIs | The same design as B2's 85% vs 38% test |
| Repeatability (partial overlap) | Descriptive only (ICC, Koo & Li 2016 labels) | No full repeat exists |

**Prediction:** fusion gain will be largest in 0–2 m at Bartleson (drone shadowed under crowns) and in
the sub-canopy at the Arboretum.

**Crown base height (exploratory, new):** the lowest height band above 0.5 m with continuous occupancy
under each crown, cloud vs cloud (Ouster vs drone). No thresholds. Reported descriptively. Lidar
canopy-base-height estimation is established in fuels work (Andersen et al. 2005).

---

## 8. Exploratory — stems / DBH (reliability, not biomass)

**Why exploratory:** B2 showed stems unrecoverable from single-view photogrammetry. The Ouster is a
walked multi-view lidar, the standard fix (Liang et al. 2018), and one pilot tree matched tape within
1.8 cm (eucalyptus 49.4 vs 51.2 cm). DBH is framed as *stem detection reliability*, not as a biomass input.
That keeps it separate from Kara's work.

**Steps** (`scripts/2_analysis/06_stem_dbh.py`):
1. Slice: points within ±5 cm of the field measurement height above the Ouster ground (10 cm at
   Bartleson, per the Bartleson SOP; 1.3 m at the Arboretum).
2. Seed: the matched field position after the step-1 correction. Search within 0.6 m, then re-centre on the
   densest 2 cm cell.
3. Fit: RANSAC circle (inlier tolerance 2 cm, 500 iterations), then an algebraic least-squares refit on the
   inliers (Kåsa 1976), the same fit already used in Kara's Ouster DBH test.
4. Quality gates, fixed: ≥ 30 inlier points, ≥ 120° of arc covered, fitted diameter within 5–100 cm.
   A stem failing a gate counts as **not detected** (lowers completeness); it is not dropped.
5. Multi-stem (Arboretum): fit each stem, then equivalent DBH √(Σdᵢ²).

**Thresholds** (relative to tape):
| Class | DBH RMSE | Why |
|---|---|---|
| PASS | ≤ 2 cm | TLS benchmark best practice 1–2 cm (Liang et al. 2018); handheld MLS 1.11 cm (Bauwens et al. 2016) |
| MARGINAL | 2–4 cm | Backpack/handheld MLS 2–8% RMSE (Hyyppä et al. 2020) |
| FAIL | > 4 cm | |

---

## 9. GEDI — context, not a tree-level test

**Why no tree-level test:** GEDI footprints are 25 m, with ~10 m (1σ) horizontal geolocation in
Version 3 (NASA Earthdata 2025). Even best-case GEDI canopy height RMSE is ~3.6 m (strong beams, night;
Liu et al. 2021), which is larger than the Bartleson canopy itself (~3 m).

**Steps** (`scripts/2_analysis/07_gedi_footprints.py`):
1. **Primary — percentile method:** per footprint, compare GEDI RH98 with the drone CHM 98th percentile
   inside the 12.5 m-radius circle. This is the comparison used in Kara's notebooks and in the UAV-lidar
   GEDI benchmarking she follows (Mishra & Singh 2026). It is feasible by the cutoff and matches the
   submitted abstract's wording ("drone lidar as a plot-scale metric reference").
2. **Geolocation:** Monte Carlo of 300 footprint shifts, σ = 10 m (Roy et al. 2021 design; V3 1σ from
   NASA Earthdata 2025), reporting the IQR of drone P98 across shifts.
3. **Secondary, only if time allows before the cutoff:** simulate full GEDI waveforms from the drone
   point cloud with the GEDI simulator (Hancock et al. 2019) and compare simulated vs real RH metrics.
   Not running it is not a deviation.

**Prediction (stated in advance):** GEDI will not resolve Bartleson canopy height (predicted negative
result). Arboretum has only 5 clipped V3 shots, so it gets descriptive, footprint-by-footprint reporting only.

---

## 10. Biosphere 2

No new capture. Matterport results stand as published (photogrammetry: 100% single-return, zero
intensity). **Census tier rule** (secondary tier, beyond the 116 coffee plants): a census tree enters
only if (a) its survey position lies inside the registered scan extent, (b) it has a 2025 field height
and DBH > 0 with no "dead"/"removed" note, and (c) the scan has ≥ 50 points in a 1 m-radius column at its
position between 0.5 m and its field height. The 2025 census is used unless the 2026 census arrives
before the cutoff (2.7). The measurement-date gap is stated either way. Cohort counts are reconciled before any slide: **detection n = 116** (54 confident, 13
ambiguous, 49 not recovered); **height n = 12** (plants with both a scan height and a field height,
`03_DATA/scan_analysis_results/scan_vs_field.csv`: MAE 0.885 m, RMSE 1.16 m, relative RMSE 71% →
FAIL under the shared thresholds). B2
enters the cross-site comparison as the sensor-limited case, and it is not one of the folds in the
leave-one-site-out demonstration.

---

## 11. Cross-site comparison and the deliverable

- Per site × sensor × metric: the PASS / MARGINAL / FAIL class with its CI. **Thresholds are allowed to
  trip at different sites. That variation is the finding.**
- Leave-one-site-out between Arboretum and Bartleson (two folds) is a *demonstration*, not a validated model.
- **Margin-of-error calculator:** expected error range per metric by descriptor bin, with bootstrap CIs.
  Descriptors, fixed:
  - field height bin (< 5 m / 5–15 m / > 15 m)
  - stem count (1 / > 1)
  - local canopy closure = share of drone CHM cells > 1.5 m within 5 m of the tree (< 0.5 / ≥ 0.5)
  - site

  A bin with < 10 trees is reported as "insufficient data", not estimated.
- **Cost-vs-accuracy table**, per sensor combination:
  - field person-hours per footprint, from field logs
  - processing hours: wall-clock from script logs, plus manual steps timed
  - equipment tier: < $1k (phone/app), $1k–20k (Ouster backpack), > $20k (survey drone lidar)
  - skill tier: field crew / GIS / lidar-processing

### 11.1 Arboretum design (applies when its Ouster scans arrive)
- **Core tier:** the 81 tree records in the six measured GEDI footprints (Section 2.1).
- **Structure groups, used as descriptors, not separate tests** (from the 2026-10-02 plan): redwoods (tall,
  dense), California buckeyes (multi-stem), freely grown broadleaf trees.
- **Buckeye stem-count case study (exploratory):** crown diameter and crown volume vs stem count for all
  measured buckeyes. Prediction: crown metrics don't depend on stem count; stem-level DBH does.
- **Phenology:** record leaf-on/leaf-off at Ouster scan time per tree, for buckeyes especially (summer-deciduous).
  The drone flight (April 2025) is leaf-on, so leaf state is a covariate.

---

## 12. Software and reproducibility

All analysis is scripted in `09_SLO_EXTENSION/scripts/`, with the method, the reason for it, and the frozen thresholds in each file's
header. Thresholds live as named constants at the top of each script, and changing them requires a
deviation entry in Section 13. Outputs go to `09_SLO_EXTENSION/results/`. Projection maths: Snyder (1987).
Validation: our EPSG:6423 conversion reproduces Kara's lidR coordinates to < 1 cm. Known limitation:
the NAD83(2011)–WGS84 datum difference (~1 m) is ignored; it is a constant shift absorbed by step 3.3.

| Step | Script | Status |
|---|---|---|
| Footprint crosswalk | `00_footprint_crosswalk.py` | Done |
| Input snapshot | `freeze_input_manifest.py` | Done (2026-10-19) |
| Registration check | `01_ouster_drone_registration.py` | Done (pilot run) |
| Height vs field (drone / Ouster / fused) | `02_height_vs_field.py` | Done (pilot run) |
| Height error diagnostics | `03_height_error_diagnostics.py` | Done (pilot run) |
| Crown agreement (Ouster vs drone) | `04_crown_agreement.py` | Written 2026-10-20; pilot-tested on footprint 9 (see Section 13) |
| Near-ground structure + fusion gain | `05_near_ground_structure.py` | Done 2026-10-20 (all footprints) |
| Sensor overlap (exploratory, Section 13) | `08_sensor_overlap.py` | Done 2026-10-20 (METHODS 11) |
| Stem / DBH | `06_stem_dbh.py` | Done 2026-10-20 (Bartleson: FAIL, occlusion; METHODS 12.5) |
| GEDI footprint Monte Carlo | `07_gedi_footprints.py` | Done 2026-10-20 (METHODS 12.4) |
| Registration table | `01c_registration_table.py` | Done 2026-10-20 (METHODS 12.1) |
| Crown-edge sensitivity / crown base height | `04b_crown_edge_sensitivity.py`, `09_crown_base_height.py` | Done 2026-10-20 (METHODS 12.3, 12.6) |

### 12.1 Input snapshot
At freeze, `scripts/0_setup/freeze_input_manifest.py` recorded SHA-256, size and modified time of every input file
(`results/0_setup/input_manifests/input_manifest_2026-10-19.csv`). Most inputs are live, shared SharePoint files. Before any
confirmatory run the script is re-run and diffed against this manifest, and any changed input is logged in Section 13.

**Current scope (2026-10-19):** Bartleson only. Arboretum Ouster scans are still being collected,
and the Arboretum sections apply unchanged once they arrive.

---

## 13. Deviations log

| Date | Section | Change | Reason |
|---|---|---|---|
| — | — | Per the author (2026-10-19), rules adopted here as recommendations will be revised if new information requires it, and every such revision is logged here with date, reason and source. | — |
| 2026-10-20 | 6 step 1 | Crown segmentation grid is **0.5 m**, not 0.25 m. | Step 1 asks for both "the same 0.25 m grid" and "the same parameters as Kara's drone segmentation". These conflict: Kara's segmentation (the source of the 4.37 m median crown diameter used in Sections 3 and 6) was run on the 0.5 m CHM, and its parameters (3×3 median = 1.5 m, `lmf` ws 5 m, `max_cr` 10 m → 20 px) are tuned to that grid. The parameters are kept, and the grid follows them. Source: `Biomass_Monitoring_Research/notebooks/tree_segmentation_dalponte.ipynb` (cfg cell, `res = "0.5m"`). |
| 2026-10-20 | 6 step 1 | Both sensors are segmented with one numpy port of lidR `lmf` + `dalponte2016` (`04_crown_agreement.py`), not with lidR. Results are used only if the port reproduces Kara's drone crowns (≥ 95% of treetops in the same cell, median crown-area difference 0). | There is no R/lidR on the analysis PC. Running identical code on both sensors also tightens the bias guard. Footprint 9 check: 16/16 treetops in the same cell, 100% identical crown areas (`results/bartleson/pilots/2026-10-20/bartleson_fp09/port_check.json`). |
| 2026-10-20 | 6 step 3 | Crown width comes from the crown's **raster cell centres** (2nd–98th percentile extent plus one cell), for both sensors, not from points. The Ouster point-based width is reported as a sensitivity check only. | The drone point cloud isn't in the SharePoint library (GSL `E:` drive), so a point-based drone width isn't possible, and cells keep the two sensors symmetric. Pilot: the Ouster point-percentile width reads 1.44 m narrower than the cell width. A walked scanner samples the near side of the crown far more densely, so a percentile of points is density-weighted and is not a fair comparator. |
| 2026-10-20 | 6 steps 2, 5 | (Clarification; the plan didn't specify these.) A crown pair is compared only if **both crowns lie entirely inside the Ouster coverage**: cells with ≥ 10 returns, 1-cell holes closed, one cell in from the edge. Primary sample = all Ouster–drone pairs in coverage; the field-linked subset (≤ 4.0 m, Section 2.2) is secondary. Relative RMS difference is relative to the drone mean, as in `agreement_stats`. A class needs both statistics; the result is the worse of the two. | The clip edge truncates Ouster crowns (the F1 clip is a ~25 m circle), which would create artificial disagreement. |
| 2026-10-20 | 6 step 4 | Crown volume is deferred. | Alpha-shape volume needs the drone point cloud (see above). It will be run if the drone LAS is obtained; otherwise it is reported as not tested. |
| 2026-10-20 | 3 | **Ouster walks are placed by rigid registration to the drone CHM** (`01b_register_slam_to_drone.py`: Kara's RANSAC leveling, then a heading + shift search scored by masked Pearson r, with the field-footprint centre as the only prior), not by QGIS bucket GCPs. A walk is usable if r ≥ 0.30, shift uncertainty ≤ 1.0 m, and the best solution beats any solution > 2 m or > 10° away by ≥ 0.05 r (the orchard grid is repetitive). | Decided by the author on 2026-10-20. Only O1 of the ten 10/13 walks had been georeferenced by hand, and the raw SLAM clouds are available on `<OUSTER_DATA>`. Tested on O1 first, against Kara's hand georeferencing (`results/bartleson/pilots/2026-10-20/O1_rigid_from_kara_leveled/compare_to_kara.json`): heading within 0.1° of Kara's; 0.18 m RMS from Kara + step-1 correction; 2.14 m from Kara as georeferenced (consistent with the step-1 2.0 m finding); unambiguous (margin 0.19 r); the same result from the raw file with the leveling ported here (heading 295.1° vs 295.0°). Consequence: the bucket-GCP registration result (old NEXT_STEPS 2.4) is only available for O1. |
| 2026-10-20 | 7 | (Clarifications plus one added sensitivity band.) Footprint circle = 12.5 m around the GEDI shot position. Drone height = Z − Kara's 1 m DTM (on the ground-classified clips, class-2 points sit at −0.02 m, IQR 5 cm); Ouster height = its own step-1 ground filter. Added a **sensitivity band 0.1–0.5 m**, labelled as not pre-registered. | In the pre-registered 0–0.5 m band, ground returns fill almost every column for both sensors (footprint 9: drone 0.99, Ouster 1.00), so that band can't show a fusion gain. |
| 2026-10-20 | 2.2, 4, 7 | **Arrow 100 field positions are shifted from ITRF2020 to NAD83(2011)** before any comparison: +1.982 m E, −0.803 m N in the EPSG:6423 grid (`slo_common.ARROW_TO_NAD83_*`, default `--field-frame nad83`). Results with the frozen positions (`--field-frame as_logged`) are reported alongside. | All 11 footprints, logged on six different days, were off from the drone treetops by the same vector (+1.70 E, −0.90 N; scatter 0.35–0.6 m once it was removed), as was Kara's Arrow-bucket georeferencing of O1 (+1.75 E, −1.0 N). That points to a frame difference, not to GNSS noise. The 40 Bartleson OPUS solutions (GSRL `Ground Survey Crew/*/opus/*.xml`) give NAD83(2011) − ITRF2020 at this site = +1.982 E, −0.803 N (sd 2 mm), an independent geodetic value, not fitted to our data. After the shift: median field-to-treetop distance 2.12 → 0.98 m; trees within the 1.10 m ceiling 9% → 59%; leftover mean shift −0.25 E, −0.08 N (inside the Arrow 100 30–60 cm spec). This supersedes the candidate trunk-position amendment for *position* (NEXT_STEPS Priority 3). |
| 2026-10-20 | 2, 4, 6, 7 | **Confirmed non-tree structures are removed from the sensor data** before any analysis (`00b_detect_non_tree_structures.py` → `results/bartleson/1_georeferencing/non_tree_structures.csv`; `--keep-structures` reproduces the earlier behaviour). **A detection is a non-tree structure only if all three hold:** (1) its drone top is > 2 × the tallest field-measured lemon (3.90 m → 7.8 m); (2) it has a *pole profile*: between 5 m and 70% of its top height, 90% of drone returns lie within 1.0 m of its vertical axis; (3) it is confirmed by field evidence (record, photo, or the author's site knowledge). Everything else is a tree. Removal applies only *above 4.5 m* (the lemon canopy; 99th-percentile detection height 4.43 m) and within the structure's radius (99th-percentile spread + 0.5 m). The detection is also removed from the segmented-treetop list. **No field tree is ever dropped.** | Decided by the author on 2026-10-20 for Bartleson. With corrected positions, the wind machine (detection 2028, 13.45 m) was matched as the segmented "treetop" of lemon 8.2, causing 77% of that arm's squared error. Tests (1)–(2) only flag candidates; (3) prevents removing an unusual real tree. Flagged in the clips: 2028 (footprint 8, spread 0.42 m, confirmed by the "Wind turbine height test" record) and 546 (footprint 5 clip, spread 0.44 m, same 13.4 m top, **unconfirmed, so not removed**). |
| 2026-10-20 | 7 step 2 | (Clarification.) Negative-control trees are those whose 1.5 m circle lies wholly inside the footprint, the same domain as the random points. Pooled results exclude footprint 9 (pilot); the pool including it is reported as a sensitivity. Pooled CIs resample footprints. | Field trees reach > 15 m from the GEDI shot centre. Scoring them outside the area the random points are drawn from gave empty circles and an automatic FAIL in 5 of 8 footprints, which is a domain mismatch, not a sensor result. |
| 2026-10-20 | all | **Folders reorganized; no rule or result changed.** Documents → `docs/` (this file is now `docs/1_plan/`); scripts → `scripts/0_setup`, `1_georeferencing`, `2_analysis`; results → `results/0_setup` and `results/bartleson/{1_georeferencing,2_analysis,pilots,logs}`. File paths in this document were updated to match. | Organization for the shared repository. Verified by rerunning the pipeline: the pooled results were identical before and after the move. |
| 2026-10-20 | 7 (new 7a) | **Sensor overlap analysis added (`scripts/2_analysis/08_sensor_overlap.py`). Exploratory and descriptive: no PASS/FAIL.** It asks *where* in the tree each sensor sees structure the other misses, and how much a single-sensor survey would miss. Rules fixed before running: (1) **Unit:** 0.25 m voxels on the 05 grid, heights 0.1–8 m above each sensor's own ground. The ground layer (< 0.1 m) is excluded, because ground returns fill 0–0.5 m for both sensors (row above). Results are reported in the pre-registered bands, with 0.1–0.5 m replacing 0–0.5 m. (2) **Domain:** the 12.5 m footprint circle, limited to 1 m cells with ≥ 10 Ouster returns, so that areas the walk never covered are not counted as "drone only". (3) **Tolerance:** a voxel counts as seen by the other sensor if the other sensor has a voxel within 0.5 m horizontally and 0.25 m vertically. *Why:* the worst walk placement is a 0.35 m shift plus a 1.0° heading uncertainty (0.22 m at the 12.5 m edge), about 0.42 m combined, rounded up to the 2-voxel grid. One voxel vertically covers the −0.06 m Ouster–drone height bias and the difference between ground models. Zero tolerance is reported as a sensitivity. (4) **Main numbers:** *missed if drone only* = Ouster voxels with no drone voxel within tolerance ÷ (drone voxels + those voxels); *missed if Ouster only* is the mirror image. Strict Jaccard overlap is also reported. All three are given for every column and split by column class: *under crown* (drone CHM ≥ 1.0 m, the crown threshold in 04) vs *open*. (5) **Noise floor:** Ouster voxels more than 0.5 m above the highest drone CHM cell within the tolerance. The drone sees the canopy top from above, so these can't be occlusion. They are SLAM noise, placement error, or change between captures (drone 8/29, Ouster 10/13). Their share of all Ouster voxels is the noise floor. (6) **Density sensitivity:** the denser sensor is randomly thinned to the sparser sensor's point count in the domain (seed 20261019). (7) **Interpretation:** a sensor's unique contribution in a band is *distinguishable from noise* if its pooled lower 95% CI exceeds the noise floor's upper 95% CI. It is *material* if the point estimate is ≥ 10%. That is the same 10% materiality used for height (USDA tolerance, Section 4.3), so one rule for "large enough to matter" applies across the project. Pooled = mean of the 8 confirmatory footprints with a footprint cluster bootstrap; footprint 9 (pilot) is excluded. **Disclosure:** the 05 column occupancy was already seen (METHODS Section 10), so this analysis is not blind. **Prediction:** a drone-only survey misses ≥ 10% of structure at 0.1–1 m under crowns. An Ouster-only survey's misses are smaller and concentrated at crown tops (2–4 m). | The 05 rule asks whether the fusion gain exceeds between-place sampling variability. The gains are positive in every band (CI above 0) but smaller than that yardstick, and 05 doesn't show *where* the sensors differ. Column occupancy also collapses the vertical layers: one return marks a whole column as occupied. The overlap answers the practical question behind the cross-site deliverable (Section 11): which sensor a monitoring program needs for which canopy layer. It also tests the AGU abstract's claim about where accessible scans "must be fused". |
| 2026-10-20 | all | **One site configuration for every script; no rule changed.** Paths and site rules (match cap, extraction radius, placement ceiling, crown pairing distance, primary crown width, pilot footprint, structure rules) moved from the scripts into `slo_common.SITES`. Every script takes `--site`, and `run_bartleson.py` became `run_site.py --site <name>`. An Arboretum setting not yet decided is marked TBD, and the scripts refuse to run until it is decided and logged here. The Arboretum field loader reads Kara's *Biomass Calcs* sheet: 81 trees, 81 with height, 66 with height and DBH (Section 2.1 says 65; to reconcile before the Arboretum run). | So the Arboretum runs on identical code, with every difference visible in one place. Verified by rerunning Bartleson: every result value is identical; only the added `site` / `primary_metric` labels and the recorded input-file paths differ (`results/bartleson/logs/run_site_2026-10-20_refactor.log`). |
| 2026-10-20 | 4.5 (addition) | **The field reference's own error is estimated and carried into the height result** until a direct-measurement check exists (the pole check is not yet scheduled). (1) **Random error of each method**, by the three-cornered hat (Grubbs 1948; Gray & Allan 1974): with three methods on the same trees (drone max-CHM, Ouster, hypsometer), σ²_A = ½[var(A−B) + var(A−C) − var(B−C)]. Confirmatory pool (147 trees); 95% CI by footprint cluster bootstrap. The drone segmented-treetop arm replaces the max-CHM arm as a sensitivity. *Caveat:* the two lidars share the field position and the extraction circle, so their errors are positively correlated. This makes σ_hypsometer an **upper bound** and the lidar σ's lower bounds. (2) **Error bracket for each lidar.** The bias against the hypsometer can't yet be attributed. If all of it is the hypsometer's, the lidar's error is σ_lidar. If all of it is the lidar's, it is √(bias² + σ²_lidar). Both ends are classified with the Section 4.3 thresholds and reported next to the primary class. (3) **The primary class (vs hypsometer) is unchanged.** A pole check, if done, decides where the bias belongs (rule to be logged before collection). | The reference check (4.5) is flagged: the lidars agree with each other (CCC 0.95) far better than with the hypsometer. Reporting "MARGINAL" without saying how much of it belongs to the reference would misstate the sensors. |
| 2026-10-20 | 9 (clarifications and extensions) | **GEDI (`07_gedi_footprints.py`).** *Primary, as pre-registered:* each field footprint's crosswalk shot (V3; field footprints 1–2 separately as V2). GEDI RH98 vs drone CHM P98 (0.25 m cells within 12.5 m of the shot). *Clarifications:* (a) Monte Carlo = 300 shifts with σ = 10 m **per axis** (the conservative reading of "10 m 1σ"; radial RMS 14 m), seed 20261019. Reported: IQR of drone P98 across shifts, and the share of shifts in which drone P98 ≥ RH98 − 1 m ("geolocation could explain a high RH98"). (b) Agreement uses the Section 4.3 thresholds, applied at **plot level** and labelled as such. One threshold set across sensors (4.3a) puts GEDI in the same capability table, while Section 9 still rules out a tree-level test. *Extensions (not pre-registered):* (c) **All quality V3 shots inside the drone coverage**, not only the 10 selected: `quality_flag2` = 1, `degrade_flag` = 0, ≥ 95% of the 12.5 m circle with valid CHM. This gives a larger n for the same comparison. (d) **Ouster P98** (max height per 0.25 m cell inside the circle) for walked footprints: GEDI vs the walked lidar. (e) **Descriptive strata:** beam type (power: 0101, 0110, 1000, 1011) and night vs day (solar elevation < 0 at the shot's UTC time). (f) **Tall shots** (RH98 > 2× the drone P98) are checked against drone CHM maxima within 12.5 m and 25 m, which separates geolocation onto windbreaks from waveform error. | GEDI is the satellite the "ground reference" framing serves. The pre-registered set (n = 10) is small, and the full quality-shot table is already in Kara's outputs. The time gap (shots 2019–2024, drone 2026, mature orchard) is stated. |
| 2026-10-20 | 6 (sensitivity) | **Crown-edge sparsity sensitivity** (`04 --ouster-min-returns k`): Ouster crown cells (0.5 m) with fewer than k returns above 1 m are treated as empty, k = 2, 5, 10, and the crown widths are recomputed. Also reported: the returns per voxel in the Ouster-only 2–4 m fringe (08) vs voxels both sensors see. The primary crown result is unchanged. | The overlap (Section 13, "7a") located the crown-width disagreement in a 0.5–1.5 m fringe. If the +0.6 m bias disappears once sparsely sampled edge cells are excluded, the crown FAIL comes from how an edge is defined, not from the sensors seeing different crowns. That decides the crown rule to carry to the Arboretum. Only the Ouster is thinned, because the drone side is a CHM raster; this asymmetry is stated. |
| 2026-10-20 | 7 (crown base height, specified) | **Crown base height (`09_crown_base_height.py`), exploratory, no thresholds** (as Section 7). For each crown pair from 04, both sensors are profiled inside the **drone crown polygon** (the same horizontal extent for both, so only the vertical result is compared). Occupancy per 0.25 m layer = share of the polygon's 0.5 m cells with ≥ 1 return. CBH = bottom of the lowest layer at or above 0.5 m from which occupancy stays ≥ 10% in every layer up to the crown top. The crown top is the layer holding the sensor's 95th-percentile height in the polygon; if that layer is itself below 10%, the highest layer at or above 10% is used. Sensitivity: 5% and 20%. Reported: Ouster vs drone bias, RMSE, CCC, and the share of crowns whose CBH sits at the 0.5 m floor (skirted to the ground). | This is the "ladder" part of Section 7. A below-canopy sensor should see crown bases best, so CBH is the one structural metric where the walked lidar is expected to differ from the drone. In fuels work it is the ladder-fuel link (Andersen et al. 2005). Bartleson tests the code and gives the open-canopy value. The Arboretum is where it matters. |
| 2026-10-20 | 2, 3, 11.1 (Arboretum, before any Arboretum Ouster result is seen) | **Arboretum decisions.** (1) **Pilot = field footprint 5**, the first footprint walked (2026-10-06), chosen by the author before any Ouster processing. It is excluded from the confirmatory pool, as Bartleson 9 was. (2) **Field positions are Arrow 100** (author). (3) **No datum shift for the Arboretum:** the drone products are EPSG:32610 (WGS84 / UTM 10N, the Arrow's frame). The field-to-drone-treetop median offset is 0.36 E, −0.41 N (n = 47 trees ≥ 5 m, as logged), with no ~2 m systematic shift like Bartleson's. Scripts project per site (`slo_common.project`). (4) **Height extraction radius stays TBD** (1.5 m vs ⅓ crown diameter = 2.24 m). It is decided and logged after data collection and **before** the Arboretum Ouster heights are computed. (5) **Crown segmentation:** no Arboretum Dalponte crowns exist (Kara's `tree_heights_04m.csv` holds lmf treetops only, UTM). The Arboretum will be segmented with the 04 port of Kara's Bartleson Dalponte method; the parameters for tall trees will be logged before running. | The author's decisions of 2026-10-20 (pilot, position source). The datum check uses only drone-vs-field data, which was already seen (Section 0). |
| 2026-10-20 | 12.1 | Two inputs were added to the fingerprint manifest: `Rasters/bart_chm_0.5m_clipped.tif` and `dalponte_0.5m/tree_heights.csv`. | They are required by `04`. The frozen inputs were unchanged on 2026-10-20 (`results/0_setup/input_manifests/input_manifest_2026-10-20.csv`). |

---
| 2026-10-21 | 3 (new step G6) | **Independent bucket check of every walk placement (`01d_bucket_gcp_check.py`).** Source: Kara's `data/Ouster_GPS_coordinates.gpkg` (pushed 2026-10-21), 30 Arrow bucket points (B, C, E for walks O1–O10). Each bucket is projected, given the Arrow datum shift (as the trees), and searched for in the 01b-placed cloud: a 0.20 m disk of returns 0.15–0.55 m above ground with an empty ring (0.32–0.60 m) and nothing above 0.7 m. **Accepted only if** score ≥ 4, runner-up peak ≤ 0.35 of the best, top 0.35–0.60 m, not within 0.3 m of the ±2.5 m search edge. Offsets are classed against Section 3 (PASS ≤ 0.60 m, MARGINAL ≤ 1.10 m). | The buckets are the only check of 01b that doesn't use the drone. **Disclosure:** the acceptance rules were set after a first look at the O1 neighbourhoods (post hoc), so a looser (score ≥ 3, ratio ≤ 0.5) and a stricter (score ≥ 6, ratio ≤ 0.25) rule are reported with it. The Field Maps accuracy fields are the iPhone placeholder (h_rms 10 m), so Section 3 step 6 (true Arrow accuracy per point) is still open. |
| 2026-10-21 | 4.1, 12 | **lidR cross-check of the Ouster ground (`1_georeferencing/lidr_crosscheck/`).** lidR 4.x, terra, sf, RCSF installed in the user R library (R 4.6.1) on the analysis PC. Kara's Ouster CHM route (CSF cloth 0.5 / threshold 0.2, TIN DTM, `p2r`) is run on the leveled O1 file and compared with our numpy ground (2nd percentile per 1 m cell). Diagnostic only; the primary pipeline is not changed. | The 2026-10-20 row (Section 6 step 1) said there was no R/lidR on the PC; that is no longer true. The ground model sets every Ouster height, and the Ouster reads +0.3–0.5 m above the hypsometer, so we check whether our port causes part of that. |
| 2026-10-21 | 3 (G6, tier 2) | **Bucket check, tier 2 (author decision).** A second tier counts compact objects that are shorter or partly hidden: not tier 1, top 0.20–0.60 m, score ≥ 2.2, offset ≤ 1.2 m, each confirmed by eye on a top + side view (`bucket_tier2_zooms.png`). Tiers 1 and 2 are reported separately and pooled. | The author confirmed a bucket stood at every walk, often by the trees. Under a lemon skirt the tier-1 rule (empty ring, nothing overhead) cannot see a bucket, and occlusion shortens it. Post hoc, said so. |
| 2026-10-21 | 7 (near-ground) | **Near-ground rerun with a noise floor and a density-fair measure (`05b_understory_density.py`; author decision).** (1) The 0.1–0.5 m sensitivity band is replaced by **0.3–0.5 m**. (2) Next to occupancy (≥ 1 return per 0.25 m column, as 05), each band gets the **normalized relative density** NRD = returns in [lo, hi) / returns in [0, hi) (Campbell et al. 2018, *Remote Sens. Environ.* 215: 330–342), per footprint and per 5 m block (bootstrap as 05). (3) **Noise check:** a band counts only if bare open-ground columns (nothing above 0.6 m) are ≤ 10% occupied for that sensor. (4) Negative control as 05, also on NRD. 05 and its results are kept unchanged. | On bare open ground the Ouster occupies 88–94% of columns in 0.1–0.5 m and the drone 33–52%. Ground-surface noise reaches above 0.1 m (ground layer 0.10–0.12 m thick), and the Ouster's much higher density makes "≥ 1 return" reward noise. At a 0.3 m floor bare ground drops to 2–7% (Ouster). The 2026-10-20 sensitivity result (Ouster 0.91 vs drone 0.56) is therefore withdrawn until rerun. Floor set from the measured noise, not from vegetation results. |
| 2026-10-21 | new (canopy cover) | **Canopy cover, drone vs Ouster (`10_canopy_cover.py`; author decision).** Cover = share of 0.25 m columns whose centre lies in the 25 m GEDI footprint with ≥ 1 return above **1.3 m** (each sensor on its own ground, as 05). Sensitivity: 2.0 m, and ≥ 5 returns (the edge rule of 04b). Agreement = Ouster − drone, absolute. **PASS ≤ 0.10, MARGINAL ≤ 0.20, FAIL > 0.20** (the project's single 10% materiality rule; no external cover standard was used). Negative control: none needed (no field cover). GEDI L2B cover is not in the extracted files; added when downloaded. | Cover is the stand-level number managers and GEDI use; it gives a second footprint-level triplet next to height. 1.3 m = breast height, the usual cover cut. |
| 2026-10-21 | 5 (detection, now run) | **Detection rate (`11_detection_rate.py`).** As Section 5: share of the footprint's field trees matched one-to-one to a segmented treetop within the 4.0 m cap (2.2), for each sensor, using the treetops 04 already wrote (same segmentation, both sensors). The Ouster point arm (≥ 50 points in the 1.5 m circle) is reported too. Commission = segmented treetops in the footprint circle with no field match, reported but not classed (unmapped trees exist). Pilot footprint 9 is excluded from the pool. | Section 5 was specified but never run. "Can the sensor find the tree?" comes before "how tall is it?" in the capability map. |
| 2026-10-21 | 11.1 (Arboretum) | **Arboretum footprints 7 and 8 have no field measurements** (author: data lost in the Working Trees app, to be recovered later). Until then they enter as sensor-vs-sensor only (overlap, cover, near-ground, crown agreement), not in height-vs-field or detection. | Missing link logged so no field-referenced number silently drops two plots. |
| 2026-10-21 | 12.1 (input change) | **Kara's Bartleson segmentation outputs changed upstream; the field list is now frozen in this repo.** The 2026-10-21 manifest diff shows 4 changed inputs (`dalponte_0.5m/ground_height_comparison.csv`, `tree_heights.csv`, `crowns.gpkg`, `treetops.gpkg`; Kara reran notebook 7 at 14:24). The comparison file went from 204 trees to her 120 matched trees inside the GEDI circles, so a rerun would have silently cut the pooled height set from 147 to ~105 trees. Fix: `0_setup/freeze_field_trees.py` writes `results/0_setup/field_trees_bartleson_frozen.csv`, the default source of `slo_common.field_trees` from now on. Labels and heights come from our 2026-10-20 run, positions from the raw Field Maps export (≤ 4.5 mm from Kara's on 110 shared trees), else Kara's file. Checked: 02 reproduces every field and drone height exactly; Ouster heights within 0.5 mm. Five trees with no recoverable position (1.10, 1.15, 2.10, 9.1, 9.10; unwalked footprints and pilot) drop from the drone-vs-field set (204 → 199). The segmented-drone sensitivity arm (`h_drone_seg`) still re-pairs to Kara's live `tree_heights.csv` and drifted on 5 trees (1 by 0.05 m, 4 matched/unmatched). The whole Bartleson pipeline was rerun on the frozen list (`logs/run_site_2026-10-21_frozen_field.log`). | Field data must not depend on a segmentation run. Found when the margin calculator counted 105 trees where the pool said 147. Nothing in Kara's file was wrong; the change was one of scope. **Rerun outcome:** every confirmatory result identical (height, crown, near-ground, cover, detection, GEDI, buckets). Changed: the segmented-drone sensitivity arm (n 144 → 147, CCC 0.61 → 0.64, still MARGINAL) and DBH (one more stem fitted, bias +36.4 → +36.2 cm, still FAIL). Also found: Kara's new treetops are capped at 7 m (on purpose, per the author), which made `00b` overwrite the structure list with an empty file. It was restored from git; `00b` now refuses an empty result, and `run_site` keeps the committed list unless `--detect-structures` is given. |
| 2026-10-21 | 6 step 4 (crown volume, now run) | **Crown volume, Ouster vs drone (`12_crown_volume.py`; author: "do whatever you can to make crowns work").** For every 04 crown pair, both sensors' points inside the **drone crown polygon** (same horizontal extent, as 09), at or above **0.5 m** (the crown floor of 09). To make the two densities comparable, each sensor is first thinned to one point per **0.10 m voxel**. Then: **alpha-shape volume, alpha radius 0.5 m (primary)**, i.e. the summed volume of Delaunay tetrahedra with circumradius ≤ 0.5 m; **convex hull (secondary)**; alpha 1.0 m as sensitivity. Classes as ERROR_THRESHOLDS 5: CCC ≥ 0.95 PASS, 0.90–0.95 MARGINAL, otherwise FAIL; bias and relative RMSE are also reported. | Volume was deferred only because the drone cloud was missing; the clips now exist. The alpha radius (0.5 m = 2 cells of the 0.25 m grid, ~5 voxels) was set from point spacing before any volume was computed. A density-fair thinning is used because 14.1 showed that raw density decides "any return" metrics. |
| 2026-10-21 | 6 (crown width, reporting) | **Crown width is reported in two parts** (no threshold changed). The pre-registered primary stays (k = 0: FAIL, CCC 0.56). The edge-rule result (k = 5: relative RMSE 8.3%, which is within PASS, but CCC 0.88) is reported next to it, with the reason it still fails: between-tree spread is small (drone SD 0.77 m), and CCC rewards spread. The Arboretum uses k = 5 as already planned. | The author asked for every legitimate route to a usable crown result. Changing the primary rule after seeing results would not be legitimate; reporting the tension openly is. |
| 2026-10-21 | 11 (cost table) | **Hours log started (`results/cross_site/hours_log.csv`).** Sources: the author's field notes (10/21) and the Ouster pcap timestamps (walk recording 6.8–10.2 min, median 7.6). | Inputs to the cost-vs-accuracy table. |
| 2026-10-21 | 6 step 4 (post hoc) | **Crown volume follow-up (exploratory, post hoc).** (a) A ≥ k returns-per-voxel rule was tried (k = 2, 5). It *removed drone volume*, not Ouster noise (drone 22 → 11 m³, Ouster 28 → 23 m³), so it is not used. (b) Each crown is also built from both sensors' voxels, and each sensor's share of that combined alpha volume is reported (in `12`, step 5). | (a) showed the gap is occlusion, not noise. The drone is the sparse sensor inside the crown. (b) turns "the sensors disagree" into a capability statement: which sensor sees how much of the crown. |
| 2026-10-21 | 3 (G5) | **01c placement uncertainty floored at the 0.25 m search step.** O7 and O8 had reported 0.00 m. Automated placement uncertainty is now 0.30–0.42 m (was 0.17–0.42); all 10 walks still PASS. | An uncertainty below one grid step can't be resolved by the search. |
| 2026-10-22 | 10, 11 (B2 cells; no number changed) | **B2 capability-map cells are computed from the B2 tables** (`2_analysis/b2_summary.py` → `01_rainforest_B2/9_slo_extension/b2_summary.json`), with `slo_common.agreement_stats`, and checked against the published values (12/12 match; `class_table.py` stops on any mismatch). Two cells were corrected to ERROR_THRESHOLDS 10: placement PASS → **As-is** (n/a for B2), crown width FAIL → **Not recoverable** (not tested, no second sensor). Crown volume added as **Described** (r = 0.52 with field biomass, emergent trees, n = 15). Height of the canopy-exposed large trees added as an **exploratory** row (relative RMSE 35%, n = 25), not a map cell. | The B2 cells had been typed in by hand, against the rule that every cell is read from a result file; two contradicted the frozen thresholds. |
| 2026-10-22 | 6 step 1, 2.2 (Arboretum segmentation; before any Arboretum Ouster result) | **Arboretum crown segmentation = setting C (author choice).** Same 04 port and code, site settings in `slo_common.SITES['arboretum']['seg']`: 3×3 median smoothing, `lmf` window **6.55 m**, hmin 2 m, Dalponte th_tree 2 m, th_seed 0.45, th_cr 0.55, max_cr **15.4 m**, on a **0.5 m grid made from the 0.25 m drone CHM by cell maximum** (no 0.5 m file exists). Rule: Kara's current window (4.25 m) and our crown cap (10 m) scaled by the median-crown ratio 6.73 / 4.37 = 1.54 (both from ERROR_THRESHOLDS 1). Chosen among A (Bartleson unchanged: 15% of crowns stopped by the cap, 4% suspected split pairs, large crowns visibly cut), B (×1.54 of our 5 m window: 7.70 m) and C (195 treetops, median crown 8.6 m, 2.6% capped, 0% suspected splits) from the **drone CHM only** (`0_setup/arboretum_segmentation_check.py`; quicklooks in `03_arboretum/results/0_prep/segmentation_check/`). Field-tree detection was **not** used to choose (it is a capability-map cell). Drone treetops for 02/00b/04 come from this port (`0_setup/arboretum_drone_treetops.py` → `drone_treetops_C.csv`, Kara's column format); the 04 port check is skipped there (it would compare the port with itself) and rests on its Bartleson validation. Bartleson settings unchanged (regression: identical treetops and crowns in three 60 m windows). | No Kara segmentation exists for the Arboretum, and the orchard settings split 20 m crowns. A size-scaled rule fixed before results keeps the crown arm comparable across sites without tuning to an outcome. Kara's 10/21 orchard notebook (window 4.25 m, hmin 1.5 m) is not adopted at Bartleson, where the port is frozen. |
| 2026-10-22 | 2.1, 4.1, 8 (Arboretum; before any Arboretum Ouster result) | **Arboretum: height radius, missing values, tree count, structures.** (1) **Height extraction radius = 2.24 m** (author), the 4.1 rule (⅓ of the median crown, 6.73 m), as at Bartleson (1.5 m ≈ ⅓ of 4.37 m); **1.5 m is run as a sensitivity check** (`02 --radius 1.5`). (2) **A 0 in Kara's workbook means "not measured"**: field height and DBH of 0 are read as missing (3 heights, 15 DBH). So **78 trees enter the height arm and 66 have height + DBH**; Section 2.1's "65" was a hand count, one short. (3) **Structure rule = known structures only:** Bartleson's test 1 (> 2 × the tallest lemon) cannot work among 20 m redwoods; a detection is removed only if it passes the pole-profile test and is confirmed by the author. The Arboretum list stays open until the author confirms whether a structure ("one windmill") lies inside a measured plot; `run_site` stops at 00b until then. | (1) Same rule at both sites keeps them comparable; the sensitivity check covers the risk that a 2.24 m circle catches a taller neighbour, which is likelier among redwoods (Bartleson's offset grew with radius, METHODS 14.7). (2) A 0 m tree or 0 cm trunk is not a measurement; left in, they would be gross errors of the field data, not of the sensors. (3) The orchard rule does not transfer. |
| 2026-10-22 | 6 step 1, 12.1 (error review; no result changed) | **Crown port check and Kara's live treetops.** Every Bartleson 04 run since 2026-10-21 18:12 wrote `port_check accepted: false` (93–100% treetops, crown area −2.75 m²) and the warning "do not report", because Kara re-ran her segmentation upstream (window 4.25 m, treetops capped at 7 m; tree_heights.csv sha 998066e3 → a9f8a295), not because the port changed: it reproduced her 10/20 crowns exactly (100%, 0.0 m²) in every run up to commit a209200. 04 now runs the check only against the validated reference (sha 998066e3) and otherwise records "reference changed upstream" with this evidence. Her 10/21 treetops are frozen in the repo (`results/0_setup/kara_treetops_bartleson_frozen_2026-10-21.csv`, identical content) for 02's segmented sensitivity arm and 00b. **GEDI cell** of the class table now reads `gedi_summary.json` (its typed note "power beams ~0.3 m, n = 2" was stale: 16 power-beam shots, 0.49 m, MARGINAL (uncertain)). | Found in the end-of-day error review. The crown numbers themselves are unaffected (same code, same settings); the warnings clear when 04 reruns on the GSL machine. |
| 2026-10-30 | schedule (no rule changed) | **No separate analysis cutoff.** The 11/06 cutoff is dropped; processing continues until a rough poster draft is posted before Sat 2026-11-21 (author). | Author's schedule change after the 10/28 group talk. |
| 2026-10-30 | 4.1 (field height; information, no rule changed) | **Hypsometer procedure (Kara Davis, via the author):** standard procedure, sighting the base and then the treetop from the observer's standpoint, keeping to level ground where possible. Model and reference height were not given. | Answers the 10/21 question about how the base was sighted. It supports reading the +0.3 to +0.5 m Bartleson offset as part definition (where the top is called) and part instrument use, not a sensor error. |
| 2026-10-30 | 3 (Arboretum inputs; before any Arboretum Ouster result) | **Arboretum Ouster and drone inputs.** (1) **Ouster:** Kara's SLAM of the five 2026-10-27 walks (O1, O2, O3, O5, O6; no O4 file exists) with `ouster-cli` (`clip RANGE 1.25m:`, `slam --voxel-size 0.25 --deskew-method imu_deskew`; `scripts/batch_pcap_to_las.py` in her repo), **her `_leveled` copies** (author), re-leveled by 01b `--level` as a check (residual tilt reported). (2) **Drone clips:** 25 m around each plot's tree centroid from `<DRONE_DATA>\Arboretum Project\export\25-04-23_Arboretum.las`, the local copy of the SharePoint `CODE/25-04-23_Arboretum.las` (same size, 3,695,316,057 bytes; LAS 1.2 format 3, 102.6 M points, EPSG:32610). The crosswalk row `4_6` (one tree shared by plots 4 and 6) gets no clip of its own; it lies 11 m from plot 4's centre and 16 m from plot 6's, inside both clips. | Recording where every input comes from before it is used. The E: copy avoids a 3.4 GB cloud download and is the file Kara exported from. |
| 2026-10-30 | 3, 4 (Ouster height ceiling; before any Arboretum Ouster result) | **The Ouster height ceiling is now a site setting (`ouster_hmax_m`).** It was a hard-coded 8 m in 01b, and it applies both to placement and to the saved heights every later script reads. **Bartleson stays at 8 m** (results unchanged). **Arboretum: 36 m** = 1.5 × the tallest drone CHM cell within 25 m of any plot (24.0 m, plot 2; the tallest field tree is 23.7 m, the same *Washingtonia robusta*). `08_sensor_overlap` still has its own 8 m band ceiling; it is reset with its height bands before 08 runs at the Arboretum. | A fixed 8 m would have cut every Arboretum tree above 8 m, silently. Same headroom idea as Bartleson (8 m over ~5 m lemons), set from the drone alone. |
| 2026-11-09 | 3 (Arboretum placement; before any Arboretum Ouster result) | **Arboretum walks are levelled to the drone ground (`01b --level-to-dtm`) for all walks** (author). The 10/30 ground check passed for O1, O2, O3 and O6; O5 failed on tilt (0.87° left at plot 6) and is rechecked per plot before the run. | Levelling to the drone ground removed the 4–8° slope that RANSAC levelling flattened, and it lowered placement uncertainty on every walk tested (e.g. O1 0.56 → 0.35 m). Source: `03_arboretum/results/pilots/dtm_level_test/`. |
| 2026-11-09 | 3 (Arboretum walks; information) | **Plot 4 was not walked separately** (author). Plot 4 trees are covered only by the walk that also covers plot 6 (O5: 13 of 24 plot 4 trees within 20 m at the 10/30 placement). | Explains why no O4 file exists. Plot 4 coverage is reported as partial, not as a placement failure. |
| 2026-11-09 | 4, 6 (which trees count; before any Arboretum Ouster result) | **A tree belongs to a plot if its trunk is inside the footprint radius, or if roughly a quarter or more of its crown is inside** (author). Crown share is measured from the drone crown polygon. | Matches the industry trunk-in rule and keeps large crowns that overhang the footprint, which is what GEDI and the lidars actually see. Applies to the Arboretum from the first run; Bartleson results are unchanged (orchard trees are well inside or outside). |
| 2026-11-09 | 3 (Arboretum walk-to-plot assignment; before any Arboretum Ouster result) | **Walks are assigned to plots by where they land, not by file name: O1 → plot 1, O2 → 2, O3 → 3, O5 → plots 6 and 4, O6 → plot 5** (Field Maps numbers). | The author walked the circles right to left (east to west), top to bottom. Recording times match that route exactly: O5 09:18 (east end, plots 6/4), O3 09:36, O2 09:48, O1 10:10, O6 10:32 (west end, plot 5). Placement agrees: O5 r 0.91 on plots 6/4, O6 r 0.94 on plot 5 (`03_arboretum/results/pilots/walk_plot_match/`). So the walks are right and only the two end names are 5/6-swapped against Field Maps, most likely from the numbering used on the day. Plot 4 has no V3 GEDI shot (V2 only) and is left out of GEDI comparisons. |
| 2026-11-09 | 8, 11 (Arboretum poster scope; before any Arboretum Ouster result; no rule or threshold changed) | **What the Arboretum is reported for on the 11/13 poster** (author). (1) **Core:** the Arboretum capability map next to Bartleson's (§11), same pipeline and thresholds; only site settings differ. (2) **Explanatory question: does height error grow with tree height?** Reported by the §11 field-height bins (< 5 / 5–15 / > 15 m) for both sites, with the §11 rule that a bin with < 10 trees is "insufficient data". The primary evidence is lidar-vs-lidar agreement per bin; the hypsometer comparison is shown as a check, because hypsometer error also grows with height (as at Bartleson, §4.5 addition). (3) **Trunk diameter (DBH, §8, exploratory)** is included for the Arboretum: equivalent DBH √(Σdᵢ²) for multi-stem trees, at 1.30 m (`dbh_height_m`), §8 classes, labelled exploratory. **Prediction, written before running:** Ouster DBH does better than at Bartleson (FAIL there from skirt occlusion), because Arboretum trunks are exposed at breast height; multi-stem trees do worse than single-stem (§11 stem-count descriptor). (4) **Slope** is a methods note only (levelling to the drone ground, row above), no new analysis. (5) **Not a poster message:** Arboretum near-ground/understory (still computed by the pipeline; no field reference for it, and the Bartleson near-ground result was weak) and crown base height (stretch, only if time). | The study's deliverable is the site × sensor × metric map across a structure gradient (§0 of NEXT_STEPS). The Arboretum's contribution is the tall, mixed end of that gradient, so the poster explains *why* classes change from the orchard (tree height) instead of repeating every Bartleson analysis. DBH is the one metric whose Bartleson failure had a site-specific cause, so the Arboretum can test that cause directly. Choosing these before any Arboretum Ouster result keeps the choice blind to the outcome. |
| 2026-11-09 | 3 (Arboretum O5 levelling; before any Arboretum Ouster result) | **Walk O5 is levelled per plot** (planned in NEXT_STEPS 11/09: "per-plot tilt if one plane can't fit both"). New `01b --level-fit-radius R` fits the drone-ground tilt only within R of the footprint centre instead of over the whole walk; default off, so every earlier placement is unchanged. O5 is placed twice, once per plot, with R = 12.5 m (the footprint circle): O05_fp06 and O05_fp04. All other walks keep the whole-walk fit (they passed 01e). **What can still be tested:** fitting and checking the same circle makes leftover tilt ≈ 0 by construction, so after a local fit the 01e tilt is not evidence. The remaining checks are (a) residual MAD ≤ 0.15 m (unchanged rule) and p95, i.e. bending inside the plot, and (b) the canopy match (best_r, shift and heading uncertainty), which uses the CHM, not the DTM. **Disclosure:** chosen after seeing the 01e failures below, before any tree result. | The 01e recheck on 11/09 (`03_arboretum/results/pilots/o5_per_plot_tilt/`), on the whole-walk drone levelling: tilt FAILS at both plots and both radii (plot 6: 0.87° at 20 m, 0.61° at 30 m; plot 4: 0.76°, 1.28°), with MAD passing (0.07–0.10 m). The tilt direction swings by more than 200° between runs (−175°, 144°, −98°, 64°), so the misfit is a bend, not one leftover plane: O5's centre lies between plots 6 and 4 (13.6 m and 16.8 m), and one plane cannot fit both slopes. Effect on results: Ouster heights are normalised on the Ouster's own 1 m ground, so a 0.9° tilt changes a height by ~0.01 m, but it moves a 30 m treetop ~0.46 m sideways (tree matching, crowns). |
| 2026-11-09 | 2.4, 3 (Arboretum settings; before any Arboretum Ouster result; Bartleson unchanged) | **Open Arboretum settings decided** (author). (1) **`gedi_selected` = not applicable.** It is only used to centre a walk that has no field plot (Bartleson O8). Every Arboretum walk has one; its centre comes from the crosswalk and the V3 shot table, or, for plot 4, the nearest V2 shot (rule 2.4). The V2 lookup now also reads GeoJSON (the Arboretum V2 file), with the same nearest-shot rule. All six plot centres reproduce the crosswalk distances (9.6, 9.1, 5.5, 5.9, 5.9, 6.0 m). (2) **Pole rule (`structure_canopy_top_m` = 36 m, `structure_confirmed` empty):** removal needs field confirmation and the author knows of no pole or tower in plots 1–6, so nothing is removed; candidates are flagged only above the 36 m Ouster ceiling. **Known non-tree objects next to the plots** (author): a wooden deck with hammocks, a small patio and a wooden sign, all low and just outside the circles. They cannot be mistaken for treetops; if they enter a clip they can only add returns near the ground (understory and canopy cover, which are not poster messages). Locations are to be collected if those results are used. (3) **Step 08 height bands** are now a site setting (`overlap_bands`): Bartleson keeps 0.1–0.5 / 0.5–1 / 1–2 / 2–4 / > 4 m (to 8 m); the Arboretum continues the doubling, 4–8 / 8–16 / 16–36 m, to its Ouster ceiling. | (1) The setting was marked TBD only because the Bartleson file does not apply; nothing reads it here. (2) The Bartleson rule (2 × the tallest lemon) cannot separate poles from 24 m trees; field confirmation, the rule's third test, carries the decision. (3) Arboretum heights range from 2 to 24 m, and an 8 m ceiling would cut most of the canopy out of the overlap. |
| 2026-11-09 | 11 (height by height bin; new descriptive analysis; before any Arboretum Ouster result) | **Canopy-surface height agreement by height bin, drone vs Ouster** (author approved; `2_analysis/13_canopy_height_agreement.py`). Unit: 1 m cells inside the 12.5 m footprint circle. Drone height = max of the 0.25 m drone CHM in the cell; Ouster height = max normalised Ouster return in the cell. Cells kept if drone height ≥ 2 m (the segmentation's tree threshold) and the cell has ≥ 10 Ouster returns (08's coverage rule). Bins = §11 height bins on the drone height (< 5 / 5–15 / ≥ 15 m). Per bin: n cells, bias (Ouster − drone), RMSE, relative RMSE (RMSE ÷ mean drone height); 95% CI by plot-cluster bootstrap (2000, seed 20261019); pilot plot reported but not pooled; a bin with < 10 cells in a plot does not count that plot. **Descriptive only: no PASS/FAIL** (neither sensor is truth; cells are spatially correlated; 5 non-pilot plots). Run for Bartleson too, so both sites sit on one figure. **Prediction:** relative error is steady or falls with height, but absolute bias turns negative above 15 m if the Ouster misses tall tops. | Only 7 field trees (and 3 drone-segmented trees, 1 outside the pilot) exceed 15 m in the plots, below §11's 10-tree minimum, so per-tree bins cannot answer the height question. Canopy-top height per cell is what GEDI measures and gives hundreds of cells per plot. The per-tree field comparison stays as the check. |
| 2026-11-10 | 3 (Arboretum walks; information, updates the 2026-11-09 plot 4 row) | **Plot 4 coverage is now 24 of 24 field trees**, not 13 of 24: O5 placed on plot 4 at a 30 m radius with the local tilt fit (r 0.917, 0.50 m, ground MAD 0.128 m; installed as walks/O05_fp04). | The 13/24 figure came from the 10/30 whole-walk placement at 20 m. Source: 03_arboretum/results/pilots/o5_per_plot_tilt/local_fp4_r30/, session_notes/2026-11-09_session_summary.md. |
| 2026-11-10 | 2.7, 4 (Bartleson field list; plot 12 / walk O8 added; no rule or threshold changed) | **Bartleson plot 12 is included** (author). Its field records (12.1–12.11, Working Trees app, Kara's `data/bart_11_3_2026.xlsx`) were re-measured 10/31–11/03 because the original app measurements were lost. They fall **before the §2.7 cutoff (11/06)**, so they are confirmatory data, but they came in after the 10/19 field-list freeze: they are added to the frozen list as a dated addition, labelled as recovered records. Walk O8 gets placed against plot 12 with the same 01b workflow as the other walks. Bartleson pooled results are reported **with and without plot 12** (pre-registered as an 8-footprint pool, so the 8-footprint numbers stay the reference). | Original records lost in the app; re-measured later by the same team. The corrected 11/09 reading (column-shift bug fixed) puts plot 12 in line with the other plots (drone − field +0.63 m vs +0.39 to +0.70 m for plots 3–11; Ouster − field +1.04 m vs +0.65 to +1.10 m, Kara's values), so it is not an outlier being added for convenience. Source: session_notes/2026-11-09_pc_session_summary.md. **Implementation (2026-11-10, before running):** positions must be Arrow, as for every other Bartleson tree, so only the 8 trees with a Field Maps (Arrow) position in Kara's `gis_selected_trees_in_gedi_foot.xlsx` are added (12.1–12.6, 12.8, 12.9; Field Maps labels 8.01–8.08). 12.7, 12.10 and 12.11 have only the Working Trees phone position (2–3 m from the Arrow positions of the same trees, too coarse for the 1.5 m height radius) and are left out. Hypsometer height and DBH are identical in both workbooks for every shared tree. Appended to the frozen list by `0_setup/add_plot12_records.py` (the 199 existing rows unchanged); the crosswalk gains a plot 12 row (nearest GEDI shot to the tree centroid, the 2.4 rule); walk O8 becomes O08_fp12; a 25 m drone clip is cut for plot 12 only. **Result (rerun 2026-11-10):** O08_fp12 placement PASS (bucket O8E 0.28 m), 0/8 plot 12 trees overtopped. Height, 9-plot pool with plot 12 (n 155): drone +0.49 m / RMSE 0.53 m, Ouster +0.43 / 0.49 m (both MARGINAL); without plot 12 (n 147, `pooled_without_plot12/`): drone +0.48 / 0.52 m, Ouster +0.42 / 0.49 m. Plot 12 does not change any class. |
| 2026-11-10 | 3 (Arboretum run; code fixes only, no rule or threshold changed; Bartleson outputs byte-identical) | **Two Arboretum run-stoppers fixed before the full run.** (1) **00b:** with zero tall-structure candidates and no decided list yet, it now writes an empty `non_tree_structures.csv` instead of stopping (tallest Arboretum drone treetop 23.8 m, below both the 2× tallest-tree threshold 47.4 m and the 36 m ceiling, so nothing is removed, as decided 11/09). The stop is kept when a decided list exists (the Bartleson 10/21 guard). (2) **01d:** the bucket file is now a site setting (`SITES bucket_gpkg`). It was hard-coded to Kara's `Ouster_GPS_coordinates.gpkg`, whose 30 points are all Bartleson buckets (10/13), so Arboretum walks were being matched by name to Bartleson positions. No Arboretum bucket file is exported yet, so 01d is skipped there for now. **Correction (author, 11/10): there ARE Arboretum buckets** (the larger buckets, mostly on the walk path), logged as points in Field Maps; once that layer is exported, set `bucket_gpkg` for the Arboretum and run 01d. **Bucket size (author, 11/10): standard 5-gallon buckets** (about 0.37 m tall, 0.30 m across), which the 01d detector already assumes (0.20 m disk, top 0.35–0.60 m), so the detector is unchanged and identical to Bartleson. | Until then, Arboretum placements rest on the 01b canopy match (uncertainty 0.48–0.72 m, 3 PASS / 3 MARGINAL in 01c) and the 01e ground check. Source: 03_arboretum/results/logs/run_site_arboretum_2026-11-10.log. |
| 2026-11-10 | 9 (Arboretum GEDI; code fix only, Bartleson outputs byte-identical) | **07 reads the V2 GEDI shots from GeoJSON as well as GeoPackage.** The Arboretum V2 file (`arb_test_1_gedi_shots_clipped.geojson`, 6 shots) is GeoJSON; 07 assumed the Bartleson GeoPackage and stopped. Same columns, same nearest-shot rule. | Needed for plot 4, which has only a V2 shot (s13 2026-11-09). |
| 2026-11-10 | 11 (step 13; new descriptive diagnostics, no rule changed; logged before running) | **Step 13b: where the low-canopy bias comes from** (`2_analysis/13b_canopy_bias_diagnostics.py`, planned in NEXT_STEPS A2). On exactly the step 13 cells: T1 Ouster halo (0.25 m sub-cells with ≥ k returns, k = 2/5/10, the 04b rule); T2 distance to the nearest drone cell ≥ 15 m (crown edges, CHM pits); T3 share of cells within 0.5 m of the drone 3 × 3 maximum (≤ 1 m offset; placement uncertainty 0.48–0.72 m); T4 what remains far from tall crowns with ≥ 20 Ouster returns > 1 m above the drone surface, consistent with change over the 18-month gap (drone 2025-04-23, Ouster 2026-10-27). Descriptive only. | The step 13 rerun (11/10, with O5 → plot 4) gives +2.56 m [+1.86, +3.62] in < 5 m cells (Bartleson +0.54 m); the poster can't call it a sensor disagreement before these explanations are tested. |
| 2026-11-10 | 11 (step 13 reporting; decided AFTER seeing 13b, so the sensitivity is post hoc) | **Step 13 reports two canopy-top definitions, at both sites, in every height bin** (author). **Primary (as registered):** Ouster cell top = highest return. **Sensitivity (labelled post hoc):** Ouster cell top = the 5th-highest return, i.e. a top reached by at least 5 returns. k = 5 is not tuned here: it is the 04b minimum-return rule set on 2026-10-21 for Bartleson crowns, before any Arboretum data. Same rule at both sites; not a site-specific procedure. **Poster (author):** one short line, not a section: e.g. "In low vegetation, a few stray returns per cell set the walked-lidar top; on a top reached by ≥ 5 returns the two lidars agree within ~0.5 m at both sites." Keep it simple. | 13b (11/10): < 5 m cells, Arboretum +2.56 m (highest) vs +0.53 m (5th highest); Bartleson +0.54 vs +0.04 m. Halo, tall-crown edges and the date gap explain little; a ≤ 1 m offset explains 58% of cells. The stricter rule also lowers taller cells (Arboretum 5–15 m: +0.40 → −0.33 m), so both are reported in all bins. Whether the stray returns are noise or thin branches is open (A4 side view). **Answered 11/10 (A4, `4_deliverables/poster_pointcloud_figures.py`, `00_cross_site/results/cross_site/poster_figures/stray_returns.*`): noise.** In the 79 stray-driven Arboretum cells, 172 returns sit > 1 m above the drone top; 90% have no other Ouster point within the surrounding 0.3 m voxels (median count 1 = the point itself), against a median of ~2,800 for ordinary canopy points (0.05% isolated). They float metres above any structure (side views), so they are isolated range noise, not thin branches. |
| 2026-11-10 | 6 step 4 (12 crown volume; numerical bug fix, no rule changed; logged before rerunning) | **12 computes alpha-shape and hull volumes in local coordinates** (points centred on their mean). Found in the 11/10 full-project audit: on raw Arboretum UTM coordinates the Delaunay / circumradius algebra lost precision on the 0.1 m voxel lattice, so the primary alpha-0.5 m volume came out at 0.44 m³ per crown (alpha 1.0 m: 333 m³; hull: 718 m³). Same bug class as 06 (above). Both sites rerun. **Arboretum** (19 pairs): alpha 0.5 m drone 0.44 → 285.0 m³, Ouster 0.48 → 384.4 m³, now CCC 0.91 [0.72, 0.95], rel RMSE 43%, MARGINAL (uncertain); alpha 1.0 m 333 → 406 m³ (drone); hull unchanged (718 / 973 m³), which confirms the fix touches only the alpha algebra; Ouster share of the combined crown 93%, drone 66%. **Bartleson** (116 pairs): alpha 0.5 m drone 22.3 → 24.3, Ouster 28.1 → 30.2 m³, CCC 0.78 → 0.80, still FAIL; shares unchanged (Ouster 96%, drone 78%). | Audit 2026-11-10. |
| 2026-11-10 | 2.1, 11 (Arboretum plots; author decision after the audit; changes the Arboretum pool) | **The Arboretum has five plots: 1, 2, 3, 5, 6. Plot 4 is dropped** (author): it is the northern circle that overlaps plot 6 (centres 19.1 m apart, ~13% of each circle shared, both from walk O5) and was laid out on the V2 GEDI shot that is disregarded. Its 24 field trees and tree 28.4 (footprint "4_6", which the author places in circle 4) leave every analysis. `SITES excluded_footprints = ("4", "4_6")`, honoured by `field_trees`, `run_site.walks` and 07; the placed walk `walks/O05_fp04` and the old `footprints/fp04` results are moved to `walks_excluded/` and `footprints_excluded/` (kept, not deleted). With plot 5 the pilot, the Arboretum pool is now plots 1, 2, 3, 6 (4 plots), with plot 5 reported in the with-pilot pool. Supersedes the 2026-11-09 and 2026-11-10 plot 4 coverage rows. | Removes the double-counted overlap (audit problem 3) and the orphan tree (problem 4). Fewer plots widen every Arboretum CI. **Result (rerun 2026-11-10, plots 1, 2, 3, 6):** height all trees (n 43): drone +2.05 m / RMSE 3.71 m, Ouster +1.08 / 2.87 m (FAIL); excluding the 12 overtopped trees (n 31, post hoc): drone +0.92 / 2.07 m (CCC 0.91), Ouster +0.04 / 1.19 m (CCC 0.97, MARGINAL). Reference split still gives Ouster sigma 0.00 with the shared max-CHM definition, but 1.15 / 1.91 / 0.54 m (hypsometer / drone / Ouster) with the segmented drone height, i.e. independent definitions decorrelate it. Crown volume 16 pairs CCC 0.85; GEDI Ouster-vs-drone n 5 after the 07 fix. |
| 2026-11-10 | 9 (07 GEDI; bug fix found in the audit) | **07's shot → plot lookup overwrote plot 6 with "4_6"** (both crosswalk rows carry V3 shot 184280800200188204; a dict keeps the last), so plot 6's GEDI shot had no walk and no Ouster P98 (Ouster-vs-drone n = 4, should be 5). Fixed by dropping excluded footprints before building the lookup. Bartleson's only duplicate is a V2 granule (plots 1 and 2 take different nearest shots within it): unaffected. | Audit 2026-11-10. |
| 2026-11-10 | 4 (height; author option A; POST HOC, after seeing the audit's largest errors; logged before running) | **Overtopped trees are flagged and reported separately** (`2_analysis/02c_overtopped_flag.py`, run after 04). A field tree is overtopped if the drone crown covering its trunk (04's drone segmentation) has its top more than the height radius away AND nearer the trunk of a TALLER measured tree (field height) than to this one. **Revision 1 (same day, after seeing the first flags, before any rerun):** the first version also flagged a crown top beyond half the crown diameter and did not require a taller neighbour; it flagged 22/56 trees including the tallest on site (14.1, a 23.7 m palm whose head is offset from its logged trunk) and a 15.3 m cedar beside shorter ones. Comparing field heights selects on the reference value, not on the tree's error. Positions and crowns only, never the tree's own height or error (the existing 03 "tall neighbour" flag uses CHM > 2 × field height, which selects trees by their error, so it is not used). Pooled height reports the registered all-trees result unchanged plus `excluding_overtopped`, with the flagged labels. Both sites. | All 10 largest Arboretum errors are understory trees measured as the neighbour's crown (audit problem 1); both lidars share the error, so lidar-vs-lidar agreement cannot reveal it. |
| 2026-11-10 | 8 (06 DBH; numerical bug fix, no rule or gate changed; logged before rerunning) | **06 fits stem circles in local coordinates** (points centred on their mean, centre added back). On raw Arboretum UTM coordinates (northing ~3.9 × 10⁶ m) the circle algebra lost the centimetres in float64 rounding: every Arboretum fit came out at ~4 × 10⁸ cm with ~0° of arc, so 0/56 stems passed. Same RANSAC, gates and seed. Bartleson (NAD83 / CA zone 5, smaller coordinates) is rerun too, and any change is reported here. | Found in the A3 DBH check (11/10): the 0/56 Arboretum result was the bug, not the trees. **Result of the rerun:** Bartleson 116 → 128/148 detected (completeness 78 → 86%, MARGINAL), bias +36.2 → +33.5 cm, still FAIL (conclusion unchanged: skirt occlusion at 0.10 m). Arboretum 0 → 32/56 detected (57%, completeness FAIL), bias +26.9 cm, RMSE 41.4 cm, r = −0.25, FAIL. Slice pictures (`06b_dbh_slice_figure.py`, `03_arboretum/results/2_analysis/pooled/dbh_slices.png`): one clean single trunk fits within 2 cm (13.2, a palm: 48 vs 50 cm). **Correction (audit 11/10):** 21.1 (45 vs 48 cm) was first described as a clean single trunk; it is an 8-stem *Cedrus deodara* whose combined-DBH tape value the cluster circle matches by coincidence. Of 23 detected single-stem trees only 1 is within 5 cm (single-stem bias +32.9 cm; multi-stem +9.4 cm); small stems inside foliage get a circle around the foliage (8.2: 10 vs 84 cm); large multi-stem / partly seen trunks are fit too small (25.4: 84 vs 45 cm). |
| 2026-11-10 | 8 (DBH; new exploratory method, POST HOC: chosen after seeing the 06 slice failures; logged before running) | **06c: stacked-slice cylinder DBH** (author asked for a cylinder instead of one slice). Band 0.8–1.8 m at the Arboretum (DBH height ± 0.5 m) and 0.05–0.35 m at Bartleson (below the first branches), ten / three 10 cm slices. Per slice: 06's circle fit, usable if ≥ 10 inliers, ≥ 90° arc, ≤ 100 cm. Axis: RANSAC over slice pairs, a slice agrees if its centre is ≤ 5 cm from the axis and its radius within 30%; lean ≤ 20°; ≥ 5 agreeing slices (Arboretum; Bartleson's band has only 3 slices, so it cannot pass and is reported for completeness only). Diameter: one circle fitted to all agreeing slices' inliers with the lean removed; 06's gates (≥ 30 inliers, ≥ 120°, 5–100 cm). Reported beside 06 (registered), by tape size (< 20 / ≥ 20 cm). | A trunk repeats the same circle up the stem on one axis; foliage and twigs do not (standard TLS stacked-circle / cylinder approach, Liang et al. 2012; Olofsson et al. 2014). **Result (Arboretum, non-pilot):** 7/56 detected (completeness FAIL); stems ≥ 20 cm track the tape (5 stems, r 0.80, bias −7.9 cm, RMSE 13.7 cm) but only 2/23 stems < 20 cm pass; overall RMSE 35.1 cm (one foliage 'cylinder': 8.1, 10 → 97 cm). Why: 39/56 stems give a usable circle in all 10 slices, yet only 2–4 slices share one axis, so each slice's strongest circle is a different object (neighbouring stem, branch, foliage clump). Not tuned further. |
| 2026-11-16 | 2.7, 4 (Bartleson field list; dated addition, no rule or threshold changed; logged before running) | **Five more footprint 11 trees are added to the frozen field list** (author: "important to the Bartleson data"): 11.0, 11.12, 11.13, 11.14, 11.15, from Kara's Field Maps (Arrow) layer `gis_selected_trees_in_gedi_foot.xlsx` (labels 7.01, 7.11-7.14; Arrow fix 2026-10-13, height and DBH 2026-11-03, before the §2.7 cutoff). Same rules as the plot 12 addition: Arrow positions only, existing rows unchanged (`0_setup/add_fp11_records.py`). 11.12 has two stems; the workbook DBH (0.178 m) is used, as in Kara's file. 11.0 lies 13.0 m from the shot (outside the 12.5 m circle, flagged `in_gedi_circle` False). 11.10 stays in our list (from Kara's 10/21 file; no longer in her workbook). The crosswalk centroid is rebuilt; if footprint 11's nearest shot changes, that is reported. Bartleson is rerun; results are reported against the 11/10 numbers. **Result (rerun 2026-11-16, 19.6 min, 73 steps):** height pool n 155 → 160; drone +0.49 m / RMSE 0.54 m, Ouster +0.43 / 0.49 m (both MARGINAL), Ouster vs drone CCC 0.95; DBH 136 → 141 stems (still FAIL); crown and near-ground unchanged in class. **No class changes.** | Found in the 11/16 cross-check with Kara's files: her 0.25 m comparison has 14 footprint 11 trees, ours 10. On the 9 shared footprint 11 trees her positions match ours to <= 4 mm and her heights exactly, so the records come from the same survey. |
| 2026-11-16 | 4.1, 2.2 (tree height extraction; EXPLORATORY prototype, POST HOC: after the 11/16 Kara reconciliation showed the Arboretum errors; NOT adopted, author decision pending) | **Own-crown height prototype (`2_analysis/02d_own_crown_height.py`; outputs `<site>/results/2_analysis/own_crown*/`).** Rule uses positions and crowns only, never field heights: each 04 drone crown is owned by the candidate trunk (inside the crown or within 0.5 m of its edge) nearest its treetop, one-to-one; no owner if the runner-up trunk is within 1.0 m of the same distance (combined position uncertainty) or the top is beyond max(crown radius, 1 m) from the trunk (lean tolerance). Unowned trees = 'not visible from above' (omission, Kaartinen et al. 2012; Eysn et al. 2015). Height = the 4.1 rule restricted to the tree's own crown (highest raw 0.25 m CHM cell inside the crown AND the site radius). Ouster read inside the crown shrunk by 0.5 m (placement uncertainty) AND the radius; five top definitions compared against the drone. **Results (variant `_amb_er05_rad`):** Bartleson 155/161 trees owned, drone − field +0.50 m / RMSE 0.54 (registered +0.49 / 0.54: unchanged); Arboretum (4-plot pool) 20/46 owned, drone − field +0.47 / 1.61 m (n 19) vs registered +2.86 / 4.79 (all trees) and +0.92 / 2.07 (overtopped excluded). Ouster top vs drone, Bartleson / Arboretum: 99.5th percentile −0.06 / −0.71 m; 20th-highest return +0.11 / −0.11; isolated-voxel filter (0.25 m voxels with >= 3 returns) then max +0.18 / +0.16. Variants without the radius (raw max over the whole crown) were worse at both sites (Bartleson +0.67 / 1.31) and are not proposed. **Disclosure:** chosen after seeing field errors; the selection criteria were Bartleson unchanged and Ouster-vs-drone agreement consistent across sites, not field error. | The search circle attributes a taller neighbour's crown to understory and co-dominant trees (11/16 reconciliation: 19 of 52 trees differ from Kara's hand-picked cells; 02c misses 10). The 99.5th percentile depends on return density (~350k returns per Arboretum tree vs ~110k at Bartleson). |
| 2026-11-16 | 4.1, 2.2 (tree height; AUTHOR DECISION, POST HOC; logged before the full reruns) | **Own-crown heights are ADOPTED as the primary height arm at both sites (author, 11/16: "adopt the fixes and run").** Settings fixed as in the prototype row above: `02d_own_crown_height.py` with ownership one-to-one, 1.0 m ambiguity margin, lean tolerance max(crown radius, 1 m); drone height = highest raw 0.25 m CHM cell inside the own crown AND the site height radius; **Ouster top = isolated-voxel filter (0.25 m voxels with >= 3 returns) then the highest point**, inside the own crown shrunk by 0.5 m AND the radius (replaces the 99.5th percentile in the primary arm). Trees without their own crown are reported as not visible from above (omission) and enter completeness, not accuracy. `run_site` runs 02d after 02c; `pool_results` reports `height.own_crown` as PRIMARY; the registered search-circle numbers (`height.methods`) and `excluding_overtopped` stay in the JSON and are reported beside it. **Known consequence (checked on existing outputs before rerunning):** Bartleson Ouster vs hypsometer goes from +0.43 m (MARGINAL) to +0.68 m (FAIL), because the new top is +0.18 m above the drone (previously −0.06 m) and the hypsometer is the flagged reference (lidars agree, CCC 0.87 under the new rule). Arboretum: 19/43 trees own a crown (44%); drone +0.47 / 1.61 m, Ouster +0.64 / 1.79 m. The 95th percentile was also checked on author request: Bartleson −0.42 m vs drone, Arboretum −1.79 m (depth-dependent, not adopted). | The search circle attributes neighbour crowns (11/16 reconciliation) and the percentile top is crown-depth and density dependent (prototype row above). Choosing the Ouster top by cross-site consistency vs the drone, not by agreement with the flagged hypsometer. |
| 2026-11-16 | 4.1, 11 (hidden trees; SENSITIVITY, POST HOC; author asked to run both upgrades; rules fixed and logged before running) | **`02e_hidden_tree_upgrades.py`, applied only to trees 02d leaves without their own crown.** (A) *Split merged drone crowns:* raw 0.25 m CHM local maxima inside the crown (highest within 1.5 m, >= 2 m), matched one-to-one to all trunks in that crown, nearest first, cap = site height radius; a top whose runner-up trunk is within 1.0 m of the same distance has no owner; height = the top's CHM value. (B) *Ouster understory height:* returns within 1.0 m of the trunk in 0.5 m layers from 1.0 m; a gap = two consecutive layers each < 10% of the densest layer below, with a layer >= 10% above (an overtopping crown); height = the gap's lower edge; otherwise 'cannot separate'. Field heights are never used by either rule. Results are reported as a sensitivity beside the own-crown primary arm (tested 11/16 on single trees: A gave 5.3 −0.54 m but bad tops to its redwood-clump neighbours; B gave 8.2 +0.3 m and correctly refused 8.1). Adoption needs a separate author decision. **Result (2026-11-16, both sites, after the own-crown reruns):** Arboretum, 26 unowned non-pilot trees: (A) 9 gained, bias +1.44 m, RMSE 3.40 m, 3 off by > 2 m (redwood clumps; worse than the own-crown arm, +0.47 / 1.61 m); (B) 4 gained, bias −5.97 m, RMSE 10.2 m (8.2 correct at +0.3 m, but tall trees such as 1.1 got false low gaps), 21 'cannot separate', 1 too few returns. Bartleson: (A) 1 gained (11.8, +0.39 m), (B) 0 (no understory gaps in the orchard, as expected). **Neither upgrade is recommended for adoption:** both add trees at a quality far below the primary arm. Hidden and clumped trees stay 'not visible from above' and are reported as an omission (a capability limit), not given a height. | 02d leaves 24 of 43 Arboretum trees unmeasured (merged co-dominant crowns, understory). The Ouster sees under the canopy, which the drone cannot; B tests whether that is usable without the field height. |
| 2026-11-16 | 4, 8, 11 (new tool: Working Trees app; EXPLORATORY, POST HOC: added after the lidar results were seen; author request, the advisor built the app and it was used beside the hypsometer and tape at both sites; logged before running) | **`2_analysis/14_app_vs_field.py`: the Working Trees phone app as a tool, and every height tool reported as offset + scatter.** App height and app trunk diameter are compared with the same field reference as the lidars (hypsometer; tape), on the frozen field trees, pilot plots excluded, with the unchanged thresholds (height: relative RMSE 10 / 20 %; trunk: RMSE 2 / 4 cm as in 06; footprint-cluster bootstrap). Sources: Kara's `outputs/Bartleson_Height_comparisons.xlsx` (APP HEIGHT, APP EQ Dt; also her drone-photogrammetry height) and `data/WorkingTrees_Arboretum_Data.xlsx` sheet Biomass Calcs (WT Height, WT DBH); file hashes in `results/cross_site/method_offsets.json`. Per tool the mean offset from the field reference and the tree-to-tree SD are reported separately, because at Bartleson one shared offset decides every height class (audit 2026-11-16, F3). **Not changed:** the class table, the capability-map classes of the lidars, any threshold. **Caveats to carry:** app and field reference were recorded by the same team at the same visit (not independent observers); whether the app measured Bartleson trunks at the tape's 10 cm height is unchecked. **Result (2026-11-16):** Bartleson, same own-crown trees: app +0.46 m (SD 0.28, 19%, MARGINAL uncertain, n 109), drone lidar +0.50 (0.22, 19%, n 155), walked lidar +0.68 (0.27, 25%), drone photos +0.16 (0.21, 9%, n 109); app vs drone lidar −0.04 m (RMSE 0.25). Arboretum: app on all surveyed trees +0.32 m (SD 0.48, 6%, PASS, n 42), on the 19 own-crown trees +0.34 (0.32, 4%); drone lidar +0.47 (1.58, 16%), walked lidar +0.64 (1.71, 17%). Trunk diameter: app −2.4 cm (RMSE 4.3 cm, FAIL uncertain, n 114) at Bartleson and −2.0 cm (RMSE 7.5 cm, FAIL uncertain, n 37) at the Arboretum, against +34 cm and +27 cm for the walked lidar. | Author and advisor want the app in the comparison; the audit found it in no script. Whether the app becomes a column of the generated class table is a separate author decision. |

## 14. Pilot results (2026-10-19, Bartleson field footprint 9 / Ouster clip F1) — disclosed, not confirmatory

`results/bartleson/pilots/2026-10-19/`. Registration as georeferenced: **2.0 m offset (± 0.35 m) → FAIL**
(correction 1.75 m E, 1.0 m S; canopy correlation r 0.08 → 0.42).

| Arm (n = 14–15) | Bias (m) | MAE (m) | RMSE (m) | Rel. RMSE | Class |
|---|---|---|---|---|---|
| Drone (max CHM) | +0.30 | 0.39 | 0.45 | 14.7% | MARGINAL |
| Drone (segmented) | +0.42 | 0.42 | 0.47 | 15.4% | MARGINAL |
| Ouster (corrected) | +0.25 | 0.32 | 0.39 | 12.7% | MARGINAL (uncertain) |
| Ouster (as georeferenced) | +0.56 | 0.56 | 0.60 | 20.0% | FAIL (uncertain) |
| Fused | +0.31 | 0.38 | 0.44 | 14.5% | MARGINAL |

Ouster vs drone: RMSE 0.13 m, CCC 0.94 → **reference check flagged** (the lidars agree with each
other far better than either agrees with the hypsometer). Paired RMSE difference drone − Ouster =
0.04 m (95% CI −0.03 to 0.10; n = 14), so **neither sensor is better** for height here. Fusion for
height: **not worthwhile** (as predicted in 4.4).

**All 204 Bartleson trees, drone (max CHM, 1.5 m) vs field — height only:**
| | Bias | SD | RMSE | Rel. RMSE | Class |
|---|---|---|---|---|---|
| Primary (all trees, rule 2.1) | +0.32 | 0.61 | 0.69 m | 23.5% | **FAIL (uncertain)**: CI crosses 20% |
| Pre-specified secondary (without \|error\| ≥ 5 m) | +0.29 | 0.35 | 0.45 m | 15.4% | MARGINAL |

Diagnostics (4.5a):
- **One tree (8.3) contributes ~50% of the squared error.** A 13.6 m non-orchard tree stands 1.5–2.8 m from
  its phone-logged position. The lemon itself reads ~3.0 m in the CHM (field 2.7 m), so this is a
  position/neighbour artefact, not drone error.
  *Correction 2026-10-20:* the 13.6 m object is the **windmill**, not a tree. It has a 2.8 m² footprint
  (about 1.8 × 2.2 m), stands 0.9–3.2 m from 8.3, and its height matches the field note on the "Wind
  turbine height test" record ("13.7 m to top of plane, 11 m to top of tower"). The author confirmed
  the windmill is in footprint 8. The primary rule (2.1) still keeps 8.3; this only explains the outlier.
- **Without it, the drone is precise but offset:** SD 0.35 m, NMAD 0.31 m, bias +0.29 m on nearly every tree.
- **Radius sensitivity:** RMSE is lowest at 1.5 m (0.45 m). Smaller radii miss the apex (1.0 m: bias
  −0.01 but RMSE 0.64; 0.5 m: RMSE 1.14), which is consistent with ~2 m field-position error (median
  match distance 2.1 m). Larger radii add neighbour crown (2.5 m: bias +0.48).
- **Per footprint,** relative RMSE is 11.8–22.8% everywhere except footprint 8 (59%, tree 8.3).
- **Interpretation (pilot, not confirmatory):** the Bartleson height "fail" is driven by phone-grade
  field positions and the hypsometer reference, not by the drone.
  *Correction 2026-10-20:* not "phone-grade". The positions are Arrow 100 positions with a ~2 m datum offset
  (Section 13). These pilot numbers use the uncorrected positions. The Ouster (an independent lidar with
  its own ground) reproduces the drone to 0.13 m.

**Crown agreement pilot (2026-10-20, footprint 9; `results/bartleson/pilots/2026-10-20/bartleson_fp09/`):** this is a
smoke test of `04_crown_agreement.py`, not a result. Only 6 drone and 7 Ouster crowns lie wholly inside the
circular F1 clip, giving 5 pairs. Across-row width: bias +0.07 m, RMSE 0.99 m, 22.2%, CCC 0.34. With n = 5
the CIs span every class, so crown agreement needs pooling across all registered footprints. Row
azimuth: 43.9° from field nearest-neighbour vectors (R = 0.87); 56.4° from the CHM (difference 12.6°, within
the 15° check). Observation: at footprint 9 the lemon crowns are still discrete along the row (visible gaps),
so the "continuous hedge" rationale for across-row width may not hold everywhere at Bartleson. Along-row width is
kept as the pre-specified secondary.

---

## References

- Andersen, H.-E., McGaughey, R. J., & Reutebuch, S. E. (2005). Estimating forest canopy fuel parameters using LIDAR data. *Remote Sensing of Environment*, 94(4), 441–449. https://forsys.sefs.washington.edu/Publications/Andersen_et_al_2005_fuel_estimation.pdf
- Bauwens, S., Bartholomeus, H., Calders, K., & Lejeune, P. (2016). Forest inventory with terrestrial LiDAR: A comparison of static and hand-held mobile laser scanning. *Forests*, 7(6), 127. https://doi.org/10.3390/f7060127
- Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. *The Lancet*, 327(8476), 307–310. https://www-users.york.ac.uk/~mb55/msc/clinimet/week3/limagree.pdf
- Bonett, D. G., & Wright, T. A. (2000). Sample size requirements for estimating Pearson, Kendall and Spearman correlations. *Psychometrika*, 65, 23–28. https://www.cambridge.org/core/journals/psychometrika/article/sample-size-requirements-for-estimating-pearson-kendall-and-spearman-correlations/840CA9F25E521DBD1C389D48638CE2F1
- Eos Positioning Systems. Arrow 100 GNSS receiver specifications (30–60 cm real-time with SBAS). https://geo-matching.com/products/arrow-100
- Eysn, L., et al. (2015). A benchmark of lidar-based single tree detection methods using heterogeneous forest data from the Alpine Space. *Forests*, 6(5), 1721–1747. https://hal-sde.archives-ouvertes.fr/hal-01170682
- Hadas, E., Jozkow, G., Walicka, A., & Borkowski, A. (2018). Determining geometric parameters of agricultural trees from laser scanning data obtained with unmanned aerial vehicle. *Int. Arch. Photogramm. Remote Sens. Spatial Inf. Sci.*, XLII-2, 407–410. https://isprs-archives.copernicus.org/articles/XLII-2/407/2018/
- Hakkenberg, C. R., et al. (2024). Ladder fuels rather than canopy volumes consistently predict wildfire severity even in extreme topographic-weather conditions. *Communications Earth & Environment*. https://pmc.ncbi.nlm.nih.gov/articles/PMC11578889
- Höhle, J., & Höhle, M. (2009). Accuracy assessment of digital elevation models by means of robust statistical methods. *ISPRS Journal of Photogrammetry and Remote Sensing*, 64(4), 398–406. https://doi.org/10.1016/j.isprsjprs.2009.02.003
- Hyyppä, E., et al. (2020). Comparison of backpack, handheld, under-canopy UAV, and above-canopy UAV laser scanning for field reference data collection in boreal forests. *Remote Sensing*, 12(20), 3327. https://acris.aalto.fi/ws/portalfiles/portal/52388778/remotesensing_12_03327.pdf
- Hancock, S., et al. (2019). The GEDI simulator: A large-footprint waveform lidar simulator for calibration and validation of spaceborne missions. *Earth and Space Science*, 6, 294–310. https://doi.org/10.1029/2018EA000506
- Kåsa, I. (1976). A circle fitting procedure and its error analysis. *IEEE Transactions on Instrumentation and Measurement*, IM-25(1), 8–14.
- Mishra, N. B., & Singh, P. B. (2026). Mountains of error: UAV LiDAR benchmarking of GEDI and GEDI-derived global canopy height products in steep Himalayan forests. *Int. J. Applied Earth Observation and Geoinformation*, 147, 105203. (As cited in Kara Davis's processing notebooks.)
- Kaartinen, H., et al. (2012). An international comparison of individual tree detection and extraction using airborne laser scanning. *Remote Sensing*, 4(4), 950–974. https://www.mdpi.com/2072-4292/4/4/950
- Koo, T. K., & Li, M. Y. (2016). A guideline of selecting and reporting intraclass correlation coefficients for reliability research. *Journal of Chiropractic Medicine*, 15(2), 155–163. https://pmc.ncbi.nlm.nih.gov/articles/4913118
- Kramer, H. A., Collins, B. M., Kelly, M., & Stephens, S. L. (2014). Quantifying ladder fuels: A new approach using LiDAR. *Forests*, 5(6), 1432–1453. https://www.mdpi.com/1999-4907/5/6/1432
- Lakens, D. (2017). Equivalence tests: A practical primer for t tests, correlations, and meta-analyses. *Social Psychological and Personality Science*, 8(4), 355–362. https://pmc.ncbi.nlm.nih.gov/articles/PMC5502906
- Larjavaara, M., & Muller-Landau, H. C. (2013). Measuring tree height: A quantitative comparison of two common field methods in a moist tropical forest. *Methods in Ecology and Evolution*, 4(9), 793–801. https://doi.org/10.1111/2041-210X.12071
- Liang, X., et al. (2018). International benchmarking of terrestrial laser scanning approaches for forest inventories. *ISPRS Journal of Photogrammetry and Remote Sensing*, 144, 137–179. https://doi.org/10.1016/j.isprsjprs.2018.06.021
- Lin, L. I.-K. (1989). A concordance correlation coefficient to evaluate reproducibility. *Biometrics*, 45(1), 255–268.
- Liu, A., Cheng, X., & Chen, Z. (2021). Performance evaluation of GEDI and ICESat-2 laser altimeter data for terrain and canopy height retrievals. *Remote Sensing of Environment*, 264, 112571. https://bibbase.org/network/publication/liu-cheng-chen-performanceevaluationofgediandicesat2laseraltimeterdataforterrainandcanopyheightretrievals-2021
- Ma, H., et al. (2025). Calculation method of canopy effective volume for fruit tree based on LiDAR point cloud data. *Frontiers in Plant Science*. https://doi.org/10.3389/fpls.2025.1679027
- McBride, G. B. (2005). *A proposal for strength-of-agreement criteria for Lin's concordance correlation coefficient.* NIWA Client Report HAM2005-062. (Scale as summarized at https://www.medcalc.org/manual/concordance.php)
- Mukaka, M. M. (2012). Statistics corner: A guide to appropriate use of correlation coefficient in medical research. *Malawi Medical Journal*, 24(3), 69–71. https://pmc.ncbi.nlm.nih.gov/articles/PMC3576830
- NASA Earthdata (2025, June 26). GEDI back online with updated release (Version 3: 10 m 1σ horizontal geolocation, 3.5 m better than Version 2). https://www.earthdata.nasa.gov/news/gedi-back-online-updated-release-footprint-aboveground-biomass-density
- Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The preregistration revolution. *PNAS*, 115(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114
- O'Dea, R. E., et al. (2021). Towards open, reliable, and transparent ecology and evolutionary biology. *BMC Biology*, 19, 68. https://doi.org/10.1186/s12915-021-01006-3
- Popescu, S. C., Wynne, R. H., & Nelson, R. F. (2003). Measuring individual tree crown diameter with lidar and assessing its influence on estimating forest volume and biomass. *Canadian Journal of Remote Sensing*, 29(5), 564–577. https://objects.lib.uidaho.edu/iftnc/iftnc3475.pdf
- QuadrantSearch: A novel method for registering UAV and backpack LiDAR point clouds in forested areas (East China Normal University). https://pure.ecnu.edu.cn/en/publications/quadrantsearch-a-novel-method-for-registering-uav-and-backpack-li/
- Roy, D. P., Kashongwe, H. B., & Armston, J. (2021). The impact of geolocation uncertainty on GEDI tropical forest canopy height estimation and change monitoring. *Science of Remote Sensing*, 4, 100024. https://doaj.org/article/96ecf1add6bf4cbd8a64d458ef6c7955
- Sibona, E., et al. (2017). Direct measurement of tree height provides different results on the assessment of LiDAR accuracy. *Forests*, 8(1), 7. https://iris.univpm.it/handle/11566/258424
- Snyder, J. P. (1987). *Map Projections — A Working Manual.* USGS Professional Paper 1395.
- USDA Forest Service. FSVeg Common Stand Exam User Guide, Appendix L: Accuracy Standards (height tolerance 10%). https://www.fs.usda.gov/sites/default/files/fsveg-userguide-apdx-l-acc-standards.pdf
- Wang, Y., et al. (2019). Is field-measured tree height as reliable as believed — A comparison study of tree height estimates from field measurement, airborne laser scanning and terrestrial laser scanning in a boreal forest. *ISPRS Journal of Photogrammetry and Remote Sensing*, 147, 132–145. https://acris.aalto.fi/ws/portalfiles/portal/30191468/1_s2.0_S0924271618303046_main.pdf
