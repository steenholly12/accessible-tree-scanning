# Error Thresholds by Site and Metric — Bartleson, Arboretum, Biosphere 2

**Companion to `PREREGISTRATION.md`.** That file says *how* each analysis runs. This file says
*how much error is acceptable* for each metric at each site, and **why that number**, with the
source and what the source actually shows.
**Status:** FROZEN 2026-10-19 together with `PREREGISTRATION.md`. Classes come from the point estimate; a class whose 95% CI crosses a boundary is labelled "(uncertain)" (PREREGISTRATION.md 4.2a). Changes go in PREREGISTRATION.md Section 13.

## How to read the classes

| Class | Meaning in plain words |
|---|---|
| **PASS** (high reliability) | Error is small enough that the sensor can stand in for the field measurement for individual trees. |
| **MARGINAL** (medium) | Usable for plot or footprint summaries and comparisons, but not to replace a field measurement for one tree. |
| **FAIL** (low) | Error is a large share of the quantity itself. Report it as a limit of that sensor at that site. |
| **NOT TESTED** | No independent reference exists. Stated as a limitation, never silently dropped. |

**General principle — one threshold set for all three sites.** The study's finding is *where* each
metric's reliability changes across structure (orchard → arboretum → enclosed rainforest). Separate
thresholds per site would build some of that difference in rather than measure it. Site-specific
values appear only where a threshold is defined *relative to something physical at that site*
(e.g., crown size), and the rule is the same everywhere.

---

## 1. Ouster placement (registration) — horizontal offset from the drone, as georeferenced

| Site | PASS | MARGINAL | FAIL |
|---|---|---|---|
| Bartleson | ≤ 0.60 m | 0.60–1.10 m | > 1.10 m |
| Arboretum | ≤ 0.60 m | 0.60–1.68 m | > 1.68 m |
| Biosphere 2 | Not applicable: no Ouster or drone. B2's scan-to-survey registration is reported as-is (mean positional offset 0.25 m, max 0.36 m, n = 67 matched plants). | | |

**Why these numbers**
- **PASS ≤ 0.60 m:** the bucket GCPs are surveyed with an Eos Arrow 100, whose real-time accuracy with
  free SBAS corrections is 30–60 cm (Eos Positioning spec). A GCP-based placement cannot be expected to
  beat the receiver that surveyed the GCPs, so the receiver's worst-case spec is the PASS ceiling.
- **MARGINAL ceiling = half the site's median crown radius:** within that distance a field position
  still falls inside its own crown, so tree-level pairing stays unambiguous. Bartleson median drone
  crown diameter 4.37 m (Kara's Dalponte segmentation, 4,256 crowns) → radius 2.19 m → ½ = 1.10 m.
  Arboretum median crown diameter 6.73 m (41 field-matched drone crowns) → ½ radius = 1.68 m. Same rule,
  different crowns.
- **Context:** published backpack-to-UAV registration methods that match tree positions automatically
  reach sub-metre error (e.g., QuadrantSearch). Our PASS level is in that range.
- **Pilot (Bartleson fp 9):** 2.0 m → FAIL as georeferenced; corrected by CHM cross-correlation (±0.35 m).

---

## 2. Tree height — relative RMSE vs hypsometer (also always reported in metres)

| Site | PASS | MARGINAL | FAIL |
|---|---|---|---|
| Bartleson | ≤ 10% | 10–20% | > 20% |
| Arboretum | ≤ 10% | 10–20% *(see Option B)* | > 20% |
| Biosphere 2 | ≤ 10% | 10–20% | > 20% |

**Why these numbers**
- **10% = the operational field standard.** The USDA Forest Service accuracy standard for field-measured
  total height is a 10% tolerance (FSVeg Common Stand Exam, Appendix L). A sensor that is as close to the
  hypsometer as one field crew must be to another can substitute for it.
- **The literature shows lidar can meet 10%:** backpack/handheld mobile lidar measured height with RMSE
  2–10% (Hyyppä et al. 2020). UAV lidar in an apple orchard reached RMSE 0.09 m, r = 0.96 (Hadas et al.
  2018). Mobile lidar in an urban park reached height RMSE 0.46 m (street trees 0.36 m; *Landscape and
  Ecological Engineering* 2019). So 10% is achievable, not aspirational.
- **20% = double the field tolerance.** Beyond that, error is a fifth or more of the tree, too large even
  for plot summaries without correction.
- **Why relative, plus metres:** relative error lets a 3 m lemon and a 20 m redwood be compared.
  But 10% of a 3 m tree is only 0.30 m, close to the hypsometer's own sighting error on a rounded
  crown, so RMSE in metres is always reported beside it.

**Option B — 25% MARGINAL ceiling for the Arboretum only: literature checked, NOT recommended.**
The argument for it is that field height error grows in tall, complex stands: field crews tend to
overestimate tall codominant trees (Wang et al. 2019), and direct measurement shows hypsometer error on
tall conical crowns (Sibona et al. 2017). But that is evidence of larger *absolute* field error on tall
trees, not larger *relative* error. Hypsometer repeatability studies found during this review report
relative differences between repeated measurements that are *smaller* for taller trees (e.g., the
Brașov Bulletin Series II study linked in Sources; figures to confirm from the full text). No source
found gives a basis for a specific 25% figure, so the 20% ceiling stays for all sites.
The reference check (Section 8) covers the tall-tree case instead.

**Baselines already known (not confirmatory):** Bartleson drone 23.5% FAIL (all 204 trees) and 15.4%
MARGINAL without the one tall-neighbour artefact. Arboretum drone RMSE 3.19 m on a mean field height of
~10.3 m ≈ 31% FAIL (Kara Davis). B2 Matterport RMSE 1.16 m, 71% FAIL (MAE 0.885 m, n = 12).

---

## 3. Detection / completeness — % of field trees the sensor finds

| Site | PASS | MARGINAL | FAIL |
|---|---|---|---|
| All three | ≥ 90% | 70–90% | < 70% |

**Why these numbers**
- **90%:** UAV lidar separated 92% of trees in an orchard (Hadas et al. 2018), the closest analogue
  to Bartleson. Terrestrial lidar reaches ~90% correctness in easy stands (Liang et al. 2018).
- **70%:** best single-scan terrestrial lidar averages ~75% completeness even in easy stands (Liang et
  al. 2018), and UAV-imagery detection of deciduous crowns was 71% (Grznárová et al. 2019). Below
  70%, a sensor misses close to a third of trees.
- **Why FAIL is not lower:** airborne individual-tree detection averaged ~47% in heterogeneous forest
  (Eysn et al. 2015). That is a known failure regime, not a floor to accept.

**Known results:** Bartleson drone segmentation 98% (200/204) PASS; Arboretum drone 75% (61/81)
MARGINAL; B2 Matterport 47% confident (54/116), or 58% including ambiguous → FAIL.

---

## 4. Crown diameter — Ouster vs drone (cross-sensor agreement, no field reference)

Crown diameter comes only from lidar; there is no field crown measurement. So this is **not** an
accuracy test. It asks whether a walked under-canopy scan and an over-canopy flight give the *same*
crown size. Agreement means the metric is sensor-robust. It does not mean either one is correct.

| Site | Statistic | PASS | MARGINAL | FAIL |
|---|---|---|---|---|
| Bartleson | **Across-row** crown width, relative RMS difference | ≤ 10% | 10–22% | > 22% |
| Arboretum | Equivalent-area crown diameter, relative RMS difference | ≤ 10% | 10–22% | > 22% |
| Both | Lin's CCC (McBride scale) | ≥ 0.95 | 0.90–0.95 | < 0.90 |
| Biosphere 2 | NOT TESTED: no second sensor; poster result "crown not recoverable (flat ~12 m²)" stands | | | |

**Why these numbers**
- **10%:** UAV lidar crown width vs field-measured crowns in plantations reached relative RMSE 8.6–9.8%
  (Eucalyptus) and 10.9–12.3% (Chinese fir) (*Sustainability* 2026, "Comparison of Individual-Tree
  Extraction Algorithms for UAV LiDAR Point Clouds in Plantation Forests"). Two lidars agreeing within
  what one lidar achieves against the field is high agreement.
- **22%:** UAV crown-diameter estimation in mixed forest gave RMSE% 21.85 (coniferous) and 21.54
  (deciduous) (Grznárová et al. 2019). Beyond that, disagreement exceeds typical remote-sensing crown error.
- **CCC with McBride (2005)**: < 0.90 "poor", 0.90–0.95 "moderate", 0.95–0.99 "substantial". This is a
  published agreement scale, used because two sensors are being compared, not a sensor against truth.
- **Why across-row at Bartleson:** lemon rows grow into a near-continuous hedge, so where one tree's
  crown ends *along* the row is set by the segmentation algorithm, not by the tree (Kara's Dalponte run
  flags 6.5% of crowns as possible over-segmentation). Across-row width has real gaps on both sides and is
  measurable by both sensors. Two perpendicular widths follow Popescu et al. (2003); along-row width is
  reported as secondary.
- **Bias guard:** the Ouster crown is segmented *independently* (its own canopy raster and the same
  Dalponte parameters), not cut out with the drone polygon. Otherwise agreement would be built in.

---

## 5. Crown volume — Ouster vs drone

| Site | PASS | MARGINAL | FAIL |
|---|---|---|---|
| Bartleson, Arboretum | CCC ≥ 0.95 | 0.90–0.95 | < 0.90 |
| Biosphere 2 | Reported as-is: 3-D crown volume vs field biomass r = 0.52 for emergent trees (no second sensor) | | |

**Why:** same McBride scale as Section 4. Volume uses alpha-shape as primary and convex hull as
secondary, because convex hulls fill crown gaps and overestimate volume (Ma et al. 2025).

---

## 6. Near-ground vertical structure — does fusion add information?

| Rule | All sites with ≥ 2 sensors |
|---|---|
| Fusion WORTHWHILE in a height band | union occupancy − best single sensor > that sensor's 95% bootstrap CI half-width |
| Signal is real (negative control) | occupancy at tree positions > between-row/empty locations, non-overlapping 95% CIs |
| Repeatability (where a 9/22 walk partly overlaps a 10/13 walk) | descriptive ICC: < 0.50 poor, 0.50–0.75 moderate, 0.75–0.90 good, > 0.90 excellent |

Bands: 0–0.5, 0.5–1, 1–2, **2–4 m**, > 4 m.
**Why:** 2–4 m cover is the ladder-fuel band that separated treated from untreated forest (Kramer et
al. 2014), and vertical continuity predicted California wildfire severity better than canopy volume
(Hakkenberg et al. 2024). A gain inside sampling noise is not a gain (Bland & Altman 1986 logic). ICC
labels follow Koo & Li (2016).
**B2:** single sensor, so fusion isn't testable; its negative control already passed (85% vs 38% occupied at 8–12 m).

---

## 7. Stem diameter (DBH) — Ouster vs tape (exploratory; reliability, not biomass)

| Site | Measurement height | PASS | MARGINAL | FAIL |
|---|---|---|---|---|
| Bartleson | 10 cm above ground (Bartleson SOP) | ≤ 2 cm | 2–4 cm | > 4 cm |
| Arboretum | 1.3 m; multi-stem as √(Σd²) | ≤ 2 cm | 2–4 cm | > 4 cm |
| Biosphere 2 | Reported as-is: stem diameter not recoverable (r = −0.37, n = 8) → FAIL | | | |

**Why these numbers**
- **2 cm:** terrestrial lidar benchmark methods reach 1–2 cm DBH accuracy (Liang et al. 2018), and a
  handheld mobile scanner reached RMSE 1.11 cm (Bauwens et al. 2016).
- **4 cm:** mobile lidar on street trees reached DBH RMSE 3.77 cm (*Landscape and Ecological Engineering*
  2019). Backpack/handheld lidar ranges 2–8% (Hyyppä et al. 2020), about 2–4 cm on Bartleson's
  17–21 cm trunks.
- **Stated prediction:** the same urban-park study reported DBH RMSE 8.95 cm in a dense park, against
  3.77 cm for street trees. Multi-stem, occluded Arboretum trees are predicted to land in MARGINAL/FAIL.
  The threshold is not relaxed to accommodate that, because the change across sites is the finding.

---

## 8. Reference check (all sites, all field-referenced metrics)

If two independent sensors agree with each other (CCC) better than either agrees with the field
measurement, the field reference is flagged as limiting. The result is then reported as "sensors
agree; reference uncertain", not as a sensor failure.
**Why:** field-measured height can be less reliable than lidar, depending on stand complexity and crown
shape (Wang et al. 2019; Sibona et al. 2017); field methods carry their own error (Larjavaara &
Muller-Landau 2013).
**Pilot:** flagged at Bartleson fp 9 (Ouster–drone CCC 0.94 vs best lidar–field 0.38).

---

## 9. GEDI — no PASS/FAIL at tree level (context only)

| Site | Expectation stated in advance | Why |
|---|---|---|
| Bartleson | GEDI cannot resolve canopy height (predicted negative) | Best-case GEDI canopy height RMSE ≈ 3.6 m (strong beams at night; Liu et al. 2021) exceeds the ~3 m canopy itself |
| Arboretum | Footprint-by-footprint description only (5 V3 shots) | Too few footprints for statistics; ~10 m (1σ) V3 geolocation on a 25 m footprint over mixed species (NASA Earthdata 2025; Roy et al. 2021) |
| Biosphere 2 | Not applicable (enclosed biome) | |

---

## 10. One-page summary

| Metric | PASS | MARGINAL | FAIL | Bartleson | Arboretum | B2 |
|---|---|---|---|---|---|---|
| Ouster placement | ≤ 0.6 m | ≤ ½ crown radius | > ½ crown radius | 1.10 m ceiling | 1.68 m ceiling | n/a |
| Height (rel. RMSE) | ≤ 10% | 10–20% | > 20% | ✓ | ✓ (Option B rejected) | ✓ |
| Detection | ≥ 90% | 70–90% | < 70% | ✓ | ✓ | ✓ |
| Crown diameter, Ouster vs drone | ≤ 10% & CCC ≥ 0.95 | ≤ 22% & CCC ≥ 0.90 | worse | across-row | equiv.-area | not tested |
| Crown volume, Ouster vs drone | CCC ≥ 0.95 | 0.90–0.95 | < 0.90 | ✓ | ✓ | as-is |
| Near-ground fusion gain | > bootstrap CI | — | ≤ CI | ✓ | ✓ | n/a |
| DBH (Ouster vs tape) | ≤ 2 cm | 2–4 cm | > 4 cm | 10 cm height | 1.3 m | as-is (FAIL) |

---

## Sources and what each one supports

| Source | What it shows | Used for |
|---|---|---|
| USDA Forest Service, FSVeg CSE User Guide, Appendix L — https://www.fs.usda.gov/sites/default/files/fsveg-userguide-apdx-l-acc-standards.pdf | 10% tolerance for field-measured total height | Height PASS = 10% |
| Hyyppä, E., et al. (2020) *Remote Sensing* 12(20):3327 — https://acris.aalto.fi/ws/portalfiles/portal/52388778/remotesensing_12_03327.pdf | Backpack/handheld MLS: height RMSE 2–10%, DBH RMSE 2–8% | Height PASS is achievable; DBH MARGINAL |
| Hadas, E., et al. (2018) ISPRS Archives XLII-2:407 — https://isprs-archives.copernicus.org/articles/XLII-2/407/2018/ | UAV lidar, apple orchard: height RMSE 0.09 m, r 0.96, 92% trees separated | Orchard height; detection PASS 90% |
| Mobile LiDAR, urban park and street trees (2019) *Landscape and Ecological Engineering*, doi:10.1007/s11355-019-00379-6 — https://escholarship.org/uc/item/1kp4q41f | Height RMSE 0.36 m (street) / 0.46 m (park); DBH RMSE 3.77 cm / 8.95 cm | Height achievable in park-like settings; DBH MARGINAL 4 cm; Arboretum DBH prediction |
| Wang, Y., et al. (2019) *ISPRS J.* 147:132–145 — https://acris.aalto.fi/ws/portalfiles/portal/30191468/1_s2.0_S0924271618303046_main.pdf | Field heights sensitive to stand complexity, overestimate tall codominant trees; ALS robust | Reference check; argument for Option B (insufficient for 25%) |
| Sibona, E., et al. (2017) *Forests* 8(1):7 — https://iris.univpm.it/handle/11566/258424 | Field survey can be less accurate than lidar, especially tall conical crowns | Reference check |
| Hypsometer repeatability study, *Bulletin of the Transilvania University of Brașov, Series II* — https://webbut.unitbv.ro/index.php/Series_II/article/download/1158/1037/2048 | Repeated-measurement differences smaller for taller trees (exact figures to confirm from full text) | Evidence *against* Option B |
| Larjavaara & Muller-Landau (2013) *Methods Ecol. Evol.* 4(9):793–801 — https://doi.org/10.1111/2041-210X.12071 | Common field height methods carry substantial error | Reference check |
| Liang, X., et al. (2018) *ISPRS J.* 144:137–179 — https://doi.org/10.1016/j.isprsjprs.2018.06.021 | TLS benchmark: DBH 1–2 cm; ~75% completeness, ~90% correctness in easy stands | DBH PASS; detection thresholds |
| Bauwens, S., et al. (2016) *Forests* 7(6):127 — https://doi.org/10.3390/f7060127 | Handheld MLS DBH RMSE 1.11 cm | DBH PASS |
| Eysn, L., et al. (2015) *Forests* 6(5):1721–1747 — https://hal-sde.archives-ouvertes.fr/hal-01170682 | ALS single-tree detection ~47% in heterogeneous forest | Detection FAIL regime |
| Grznárová, A., et al. (2019) ISPRS Archives XLII-2/W13:337 — https://isprs-archives.copernicus.org/articles/XLII-2-W13/337/2019/ | UAV crown diameter RMSE% 21.85 (conifer) / 21.54 (deciduous); detection 95% / 71% | Crown MARGINAL 22%; detection 70% |
| "Comparison of Individual-Tree Extraction Algorithms for UAV LiDAR Point Clouds in Plantation Forests" (2026) *Sustainability* — https://mdpi-res.com/d_attachment/sustainability/sustainability-18-07321/article_deploy/sustainability-18-07321.pdf | UAV-lidar crown width rRMSE 8.6–12.3% (values as reported in the abstract; confirm in the results table before the poster) | Crown PASS 10% |
| Popescu, Wynne & Nelson (2003) *Can. J. Remote Sens.* 29(5):564–577 — https://objects.lib.uidaho.edu/iftnc/iftnc3475.pdf | Lidar crown diameter from two perpendicular profiles | Two-width crown method |
| McBride (2005) NIWA Report HAM2005-062 (scale summarized at https://www.medcalc.org/manual/concordance.php) | CCC agreement scale: < 0.90 poor … > 0.99 almost perfect | Crown agreement classes |
| Lin (1989) *Biometrics* 45:255–268 | Concordance correlation coefficient | Agreement statistic |
| Ma, H., et al. (2025) *Frontiers in Plant Science*, doi:10.3389/fpls.2025.1679027 | Convex hull / alpha-shape overestimate canopy volume | Volume method choice |
| Koo & Li (2016) *J. Chiropractic Med.* 15(2):155–163 — https://pmc.ncbi.nlm.nih.gov/articles/4913118 | ICC: < 0.5 poor, 0.5–0.75 moderate, 0.75–0.9 good, > 0.9 excellent | Repeatability labels |
| Bland & Altman (1986) *Lancet* 327:307–310 — https://www-users.york.ac.uk/~mb55/msc/clinimet/week3/limagree.pdf | Agreement ≠ correlation; limits of agreement; repeatability | Error-based classes; fusion-gain rule |
| Kramer, H. A., et al. (2014) *Forests* 5(6):1432–1453 — https://www.mdpi.com/1999-4907/5/6/1432 | 2–4 m lidar cover best separates ladder-fuel levels | 2–4 m band |
| Hakkenberg, C. R., et al. (2024) *Commun. Earth Environ.* — https://pmc.ncbi.nlm.nih.gov/articles/PMC11578889 | Ladder fuels / vertical continuity predict CA wildfire severity | Why near-ground structure matters |
| Eos Positioning, Arrow 100 spec — https://geo-matching.com/products/arrow-100 | 30–60 cm real-time with SBAS | Placement PASS 0.6 m |
| QuadrantSearch (ECNU) — https://pure.ecnu.edu.cn/en/publications/quadrantsearch-a-novel-method-for-registering-uav-and-backpack-li/ | Backpack-to-UAV registration via tree-position matching | Placement context |
| Liu, Cheng & Chen (2021) *Remote Sens. Environ.* 264:112571 | Best-case GEDI canopy-height RMSE ≈ 3.56 m | GEDI expectation at Bartleson |
| NASA Earthdata (2025-06-26) — https://www.earthdata.nasa.gov/news/gedi-back-online-updated-release-footprint-aboveground-biomass-density | GEDI V3 horizontal geolocation 10 m (1σ) | GEDI context |
| Roy, Kashongwe & Armston (2021) *Sci. Remote Sens.* 4:100024 — https://doaj.org/article/96ecf1add6bf4cbd8a64d458ef6c7955 | Footprint-shift Monte Carlo design (σ = 10 m) | GEDI method |
