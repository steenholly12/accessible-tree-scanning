# Methods & Workflow Log — SLO Extension

A running, dated record of **what was actually done**, in order, and why. The rules themselves are in
`PREREGISTRATION.md`. Every change to a rule is also logged in its Section 13. This file is the
narrative behind the Methods section of the poster and paper.

---

## 1. Data sources and where they live

| Data | Sensor / origin | Location | Notes |
|---|---|---|---|
| Field trees (Bartleson) | Hypsometer height, tape DBH, iPhone Field Maps position (~10 m) | SharePoint *Tree Biomass Estimation Research* → `Biomass_Monitoring_Research/data/` and `outputs/Bartleson Tree Segmentation/dalponte_0.5m/` | Kara Davis's workbooks and lidR outputs |
| Drone lidar, 2026-08-29 (plots 4A/4B) | YellowScan Explorer | GSL `<DRONE_DATA>\Bartleson Ranch\2026-08-29 Bartleson 4A 4B\exports\2026-08-29-Bartleson-4A4B.las` (447 M points, EPSG:6423) | Only on the GSL machine |
| Drone footprint clips | Clipped from the above, 25 m radius around each field footprint | `<DRONE_DATA>\2026-08-29 Bartleson 4A 4B\exports\footprint_clips\` (`clip_drone_footprints.py`) | ~5.8 M points / ~200 MB each; full attributes kept |
| Drone CHM 0.25 m / 0.5 m | Kara's lidR CSF/TIN workflow | SharePoint `GitHub_Repository/Rasters/bart_chm_*_clipped.tif` | |
| Ouster OS0 backpack walks, 2026-10-13 | Ouster OS0 (no GNSS); SLAM via ouster-cli | GSL `<OUSTER_DATA>\Bartleson\Raw_Bartleson_Files_10_13_2026\` (`.pcap` + SLAM `.las`) | Inventory: `02_orchard_Bartleson/results/1_georeferencing/ouster_inventory.csv` |
| GEDI footprints | GEDI L2A V3 (labels 1–10) / V2 (field footprints 1–2) | SharePoint `GitHub_Repository/selected_v3_footprints_10.gpkg` | Crosswalk: `results/0_setup/footprint_crosswalk.csv` |
| Drone GCPs | Trimble + OPUS | GSRL SharePoint `Ground Survey Crew/…/opus/` | Not yet used |

---

## 2. Workflow steps (in the order they were run)

### 2.1 Footprint crosswalk — 2026-10-19 (`00_footprint_crosswalk.py`)
Field footprints were matched to GEDI shots **by coordinates, not names**. Ouster walk `On` = GEDI label
*n*. The walk-to-field-footprint map is in `02_orchard_Bartleson/results/1_georeferencing/ouster_inventory.csv`.

### 2.2 Input freeze — 2026-10-19 (`freeze_input_manifest.py`)
Every input file was fingerprinted (SHA-256) at the freeze. The script is re-run and diffed before each
analysis session. On 2026-10-20 nothing had changed.

### 2.3 Placing the Ouster walks on the map — manual first, then automated, then cross-checked

The Ouster OS0 has no GNSS. Each walk's SLAM cloud sits in its own local frame, with an arbitrary origin
and heading, tilted with the backpack mount. It has to be placed on the map before any comparison with
the drone or field data.

**Step A — manual georeferencing of one walk (O1 = field footprint 9), 2026-10-13, Kara Davis.**
1. Leveled the cloud (`5a_ouster_las_to_chm.ipynb`): RANSAC dominant plane = ground, rotated to horizontal
   about the median point.
2. Georeferenced in QGIS from Arrow 100 bucket GCPs (horizontal only; Z stays in the local frame).
   Recovered from the files on 2026-10-20 by least squares: a **rigid 2D transform** (rotation −62.04°,
   scale exactly 1, shift), fitted to within 0.5 mm. Output: `Georeferenced_Footprints_LAS/O1_georef_…las`.

**Step B — measured the manual result against the drone, 2026-10-19 (`01_ouster_drone_registration.py`).**
The manual placement was **2.0 m ± 0.35 m off** the drone CHM (FAIL against the 0.6 m Arrow 100 class).
A shift-only correction (1.75 m E, 1.0 m S) brought the Ouster within 0.13 m of the drone for tree height.

**Step C — automated placement of the same walk, 2026-10-20 (`01b_register_slam_to_drone.py`).**
The raw SLAM cloud is leveled with a port of Kara's RANSAC step. The script then searches **heading
(0–360°, 2° then 0.1°) and shift (± 15 m)** for the placement where Ouster canopy heights best match
the drone CHM (Pearson r over the cells the Ouster saw, by FFT). The only prior is the field-footprint
centre, the same information every walk has. Because the orchard is a repeating grid, the script also
checks that the best placement clearly beats every other candidate (> 2 m or > 10° away).

**Step D — compared automated with manual before going further, 2026-10-20 (`pilot_compare_O1_registration.py`).**
The pass criteria were set before running:

| Check | Result | Criterion | Met |
|---|---|---|---|
| Heading vs Kara's manual | 295.0° vs 295.1° | ≤ 1° | ✓ |
| Position vs manual + step-B correction | 0.18 m RMS (max 0.20 m) over the footprint | ≤ 0.6 m | ✓ |
| Unambiguous (no wrong-tree fit) | margin 0.19 r | ≥ 0.05 | ✓ |
| Canopy r vs drone | 0.370 vs 0.375 | ≥ manual + correction | ✗ by 0.005 |

The one miss was judged an explainable margin (author, 2026-10-20). Each method was tuned on a different
score: the step-B correction on canopy-only r, the automated method on r over all observed cells. The
0.005 gap is inside the 0.02 band used to define registration uncertainty, and the two placements differ
by less than one 0.25 m cell. The same result was obtained from the raw file (heading 295.1°), which
confirms the leveling port too: the raw frame was tilted 47°. The comparison also confirmed
independently that the manual placement had the right rotation and was only shifted (2.14 m).

**Decision (author, 2026-10-20): place the remaining walks automatically (Step C).** Logged in
PREREGISTRATION Section 13. Consequence: a bucket-GCP registration result exists for O1 only.

**Step E — automated placement of the remaining walks, 2026-10-20.** See Section 3.

### 2.4 Drone point clouds for each footprint — 2026-10-20 (`clip_drone_footprints.py`)
The 15 GB drone cloud was streamed once and clipped to a 25 m radius around each field-footprint centre
(the 12.5 m footprint plus 12.5 m, so edge crowns stay whole). The original header, CRS and point
attributes were kept.

### 2.5 Tree height — 2026-10-19 (`02_height_vs_field.py`, `03_height_error_diagnostics.py`)
Pilot on field footprint 9 plus drone vs field for all 204 trees. Results are in PREREGISTRATION Section 14.

### 2.6 Crown width — 2026-10-20 (`04_crown_agreement.py`)
Both sensors are segmented with one numpy port of Kara's lidR workflow (0.5 m CHM, 3×3 median,
`lmf` ws 5 m, Dalponte 2016). The port reproduced Kara's drone crowns exactly on footprint 9 (16/16
treetops, identical areas). Footprint 9 alone gives 5 crown pairs, so the result needs the other walks.

---

## 3. Ouster walk placement results (Step E)

All ten 2026-10-13 walks were placed from their raw SLAM `.las` with `01b --level`, on 2026-10-20. O1
(placed by hand, then cross-checked) is listed for comparison. O8 has no field footprint, so its search was
centred on its GEDI shot (label 8) instead.

| Walk | Field footprint | Raw tilt (°) | Heading (°) | Walk centre → footprint centre (m) | Best r | Margin over next solution | Shift uncert. (m) | Heading uncert. (°) | Usable |
|---|---|---|---|---|---|---|---|---|---|
| O1 | 9 | 47.1 | 295.1 | 2.2 | 0.85 | 0.19 | 0.35 | 0.8 | ✓ |
| O2 | 10 | 48.9 | 132.2 | 4.0 | 0.85 | 0.16 | 0.35 | 0.9 | ✓ |
| O3 | 8 | 51.7 | 193.2 | 2.6 | 0.77 | 0.22 | 0.35 | 1.0 | ✓ |
| O4 | 7 | 44.0 | 341.6 | 1.0 | 0.83 | 0.20 | 0.25 | 0.9 | ✓ |
| O5 | 6 | 49.8 | 328.8 | 4.5 | 0.86 | 0.19 | 0.25 | 0.9 | ✓ |
| O6 | 5 | 46.4 | 311.0 | 4.4 | 0.82 | 0.18 | 0.25 | 0.9 | ✓ |
| O7 | 11 | 38.3 | 238.1 | 6.7 | 0.79 | 0.21 | ≤ 0.25* | 0.8 | ✓ |
| O8 | — (GEDI label 8) | 47.8 | 279.3 | 0.9 (to GEDI shot) | 0.82 | 0.18 | ≤ 0.25* | 0.8 | ✓ |
| O9 | 3 | 45.6 | 252.5 | 0.7 | 0.81 | 0.16 | 0.35 | 0.8 | ✓ |
| O10 | 4 | 47.0 | 295.3 | 1.5 | 0.82 | 0.11 | 0.25 | 0.8 | ✓ |

\* Only the peak cell was within 0.02 r, so the uncertainty is below the 0.25 m grid resolution.

Usability rule: r ≥ 0.30, shift uncertainty ≤ 1.0 m, margin ≥ 0.05 r. **All ten walks pass.** O10 has the
smallest margin (0.11), so it is the walk to check first by eye. The raw SLAM frames were consistently
tilted 38–52° (the backpack mount angle), and the leveling step corrected them. Outputs are in
`02_orchard_Bartleson/results/1_georeferencing/walks/Onn_fpNN/` (O8: `O08_gedi8/`) (`registration.json`, `heading_scan.csv`,
`ouster_normalized.npz`).

**Field footprints without an Ouster walk:** 1 and 2. They are GEDI V2 shots, and the walks followed the V3 labels.

---

## 4. Footprint 8 and the windmill (2026-10-20)

Lemon tree 8.3 caused about half of the squared error in the all-tree drone height result. The object
next to it was first described as "a 13.6 m non-orchard tree". It is the **windmill**: a 2.8 m² footprint
(about 1.8 × 2.2 m), 0.9–3.2 m from 8.3's phone-logged position. Its height matches the field note on the
"Wind turbine height test" record ("13.7 m to top of plane, 11 m to top of tower"), and the author
confirmed the windmill is in footprint 8. The windmill's own field record lies 17 m from the structure,
which fits the phone being logged where the observer stood to sight the hypsometer. Tree 8.3 stays in the
primary analysis (rule 2.1). The windmill explains the outlier but is not a post-hoc reason to drop it.

---

## 5. Near-ground structure, footprint 9 test (2026-10-20, `05_near_ground_structure.py`)

Drone heights come from Kara's 1 m DTM (class-2 ground points sit at −0.02 m on it) and Ouster heights
from its own ground filter. Results on footprint 9 (test run only):
- The Ouster is the better single sensor in every band, and fusion is not worthwhile in any pre-registered band.
- In the 0–0.5 m band ground returns fill every column for both sensors. In the added 0.1–0.5 m
  sensitivity band the Ouster sees 90% of columns against the drone's 51%, a gain of 0.05 against a CI
  half-width of 0.03.
- **The negative control failed in every band with field (phone) positions** (for example 1–2 m: 0.45 at trees vs
  0.26 at random points, with overlapping CIs). With drone-segmented treetops as positions it separates
  clearly (1–2 m: 0.90 vs 0.26; 2–4 m: 0.83 vs 0.16). Field trees sit a median 2.1 m from the nearest drone
  treetop. The failure is caused by position error, not by the sensors, which is the same root cause as the
  height FAIL. (Superseded by Section 6: the position error turned out to be a datum offset.)

---

## 6. Arrow positions: a datum offset, not GNSS error (2026-10-20)

**Starting assumption, which was wrong:** Field Maps records every Bartleson tree as "iPhone 16e" with 10 m
accuracy, so the positions were read as phone GNSS. **The author corrected this:** the Arrow 100 is
connected to the iPhone over Bluetooth and feeds its location services, so Field Maps labels Arrow positions as the phone.

**Evidence that the error is a frame offset:**
1. All 11 footprints, logged on six different days (8/18–10/4), were off from the drone treetops by the
   same vector, +1.70 m E, −0.90 m N. With that vector removed, the scatter was only 0.35–0.6 m.
2. Kara's O1 georeferencing from Arrow bucket GCPs was off by the same vector (+1.75 E, −1.0 N).
3. The 40 Bartleson OPUS solutions (GSRL `Ground Survey Crew`) give every point in both NAD83(2011)
   epoch 2010 and ITRF2020 epoch 2026.7. At Bartleson the difference is **+1.982 m E, −0.803 m N** in the
   CA zone 5 grid, with a 2 mm sd across the site. The Arrow's SBAS output is ≈ ITRF at the current epoch,
   the drone is NAD83(2011), and no datum shift had been applied when converting lat/lon to the grid.

**Fix:** that geodetic shift is applied to every Arrow position (`slo_common.ARROW_TO_NAD83_*`). It is a
published frame difference, not fitted to our data. Frozen results stay reproducible with
`--field-frame as_logged`. The amendment is logged in PREREGISTRATION Section 13.

**Effect:**

| | As logged | NAD83-corrected |
|---|---|---|
| Median field position → nearest drone treetop | 2.12 m | **0.98 m** |
| Trees within the 1.10 m "correct tree" ceiling | 9% | **59%** |
| Leftover mean shift | +1.70 E, −0.90 N | −0.25 E, −0.08 N |
| Drone height vs field, all 204 trees (max CHM, 1.5 m) | RMSE 0.69 m, 23.5%: FAIL (uncertain) | **RMSE 0.54 m, 18.3%: MARGINAL** |
| Negative control, footprint 9 (1–2 m band, trees vs random) | 0.45 vs 0.44: FAIL | **0.89 vs 0.30: PASS** (every canopy band, every sensor) |

What is left (~1 m median) is scatter, not offset: drone treetops are not directly over trunks, and the Arrow is
held beside the tree. Corrected drone heights are precise but biased: +0.49 m bias, SD 0.21 m, NMAD 0.22.
Most of the remaining error is therefore a consistent lidar-above-hypsometer offset, the same +0.3 m seen in
the footprint 9 pilot for both lidars. That points at the hypsometer reference (PREREGISTRATION 4.5).
Radius sensitivity reversed: the smallest radius is now best (0.5 m: RMSE 0.40 m vs 1.5 m: 0.54 m). The frozen
1.5 m radius was sized for ~2 m position error, and it is kept as primary.

**The windmill, again:** with corrected positions it no longer affects tree 8.3's max-CHM height. But the drone
segmentation detects the windmill as a "treetop" (13.1 m), and re-matching (4 m cap) now pairs it with lemon 8.2.
That one pair is 77% of the squared error of the segmented arm (RMSE 0.83 m; 0.40 m without it). Kept in the
primary analysis; reported as a diagnostic.

Outputs: `02_orchard_Bartleson/results/2_analysis/datum_comparison_2026-10-20/{as_logged,nad83}/`.

---

## 7. GEOREFERENCING WORKFLOW — the exact scripts, in order (reuse for the Arboretum)

Every dataset ends up in **one frame: NAD83(2011) / California zone 5 (EPSG:6423), metres**, which is the
drone's frame. The drone is the anchor because it is the only dataset tied to surveyed control (PPK +
OPUS GCPs). Everything else is moved onto it.

**Where the scripts and outputs are:** all georeferencing scripts are in `scripts/1_georeferencing/` (G2 is in
`scripts/slo_common.py`). Their outputs are in `02_orchard_Bartleson/results/1_georeferencing/`: one folder per walk under
`walks/` (e.g. `O02_fp10`), plus `ouster_inventory.csv` and `non_tree_structures.csv`.

| # | Data | Starting frame | How it is moved onto the drone | Script | Check that it worked |
|---|---|---|---|---|---|
| G1 | Drone lidar | NAD83(2011) CA5 (from GSL processing) | Nothing to do (anchor). Clipped to 25 m per footprint | `clip_drone_footprints.py` | `clip_log.csv`: every point ≤ 25 m from the centre; ground (class 2) sits on Kara's DTM within ~2 cm |
| G2 | Field trees (Arrow 100 via Field Maps) | ITRF2020 at survey epoch (SBAS), projected without a datum shift | Constant shift NAD83 − ITRF from the site's OPUS solutions: Bartleson **+1.982 E, −0.803 N** | `slo_common.ARROW_TO_NAD83_*` (applied in `bartleson_field_trees`) | No leftover mean shift vs drone treetops (Bartleson −0.25 E, −0.08 N); median distance ≈ 1 m |
| G3 | Ouster backpack walks (SLAM, no GNSS) | Local, arbitrary heading, tilted 38–52° | (a) RANSAC leveling (Kara's method, ported); (b) heading + shift search scored against the drone CHM | `01b_register_slam_to_drone.py --level` | r ≥ 0.30, shift uncertainty ≤ 1 m, margin ≥ 0.05 over any other solution; check the low-margin walks by eye (`04` quicklook.png) |
| G4 | Non-tree structures | (in the drone data) | Flagged by the tree definition (Section 8), removed only once confirmed | `00b_detect_non_tree_structures.py` | `02_orchard_Bartleson/results/1_georeferencing/non_tree_structures.csv`: every row has evidence |

**How G3 was validated before use (Bartleson):** the one hand-georeferenced walk (O1) was placed again
automatically and compared against criteria fixed in advance (Section 2.3, Steps A–D): heading within
0.1°, 0.18 m from the manual result once that was corrected. Only then were the other nine walks run.

**Run order for a site:** `run_site.py --site <name>` performs G1 → G4 → G3 → G5 → analysis. To redo a site from
scratch: `py run_site.py --site bartleson --clip --register --redo`. **Every path and site rule is in
`slo_common.SITES`**. For the Arboretum, each row below marked "do this" is a setting there that is still `TBD`, and
the scripts stop with a message naming any TBD setting they need.

### 7.1 Checklist for the Arboretum (what changes, what doesn't)
| Item | Bartleson | Arboretum — do this |
|---|---|---|
| Drone anchor | `2026-08-29-Bartleson-4A4B.las` on E: | `CODE/25-04-23_Arboretum.las` (SharePoint; set in SITES). **Flown 2025-04-23, ~18 months before the walks**: growth and leaf state will weaken the canopy match in G3, so check the margins carefully |
| Datum shift (G2) | From the Bartleson OPUS files (`SITES arrow_to_nad83_m`) | **None needed (checked 2026-10-20).** Positions are Arrow; the Arboretum drone products are EPSG:32610 in the Arrow's frame; median field-to-treetop offset 0.36 E, −0.41 N (n = 47), no ~2 m shift. Scripts project per site (`slo_common.project`) |
| Search prior (G3) | Field-footprint centre, ± 15 m | Same. If margins are low (< 0.05), add bucket GCPs as a soft constraint (planned extension of 01b) |
| Leveling (G3) | `--level` (raw tilt 38–52°) | Same |
| Placement ceiling | 1.10 m | **1.68 m** (already in SITES; half the Arboretum median crown radius) |
| Tree definition (G4) | Orchard: tall = > 2 × tallest lemon | **Does not transfer as is.** The Arboretum's real trees are tall and varied, so test (1) must be rewritten (e.g. known structures only). Log it in Section 13 before running |
| Field data (G2) | `ground_height_comparison.csv` | `slo_common.arboretum_field_trees()`: Kara's *Biomass Calcs* sheet, 81 trees (one row per tree; DBH already multi-stem equivalent). Reconcile 66 vs the pre-registered 65 trees with height + DBH |
| Height extraction radius | 1.5 m (≈ ⅓ of 4.37 m crowns) | **TBD** (author, 2026-10-20): 1.5 m or 2.24 m; decide after data collection, before Ouster heights are computed |
| Drone segmentation (04, segmented arm) | Kara's Bartleson Dalponte output + parameters | **TBD**: none exists. Segment with the 04 port; choose tall-tree parameters (lmf window, max crown) and log them. Kara's lmf treetops `outputs/tree_heights_04m.csv` (UTM) as a check |
| Pilot footprint | 9 (named before looking) | **5** (first walked, 2026-10-06; decided 2026-10-20) |
| Crown primary | across-row width | equivalent-area diameter (already in SITES) |
| Field Maps setup | Arrow streamed through iPhone location services | **Record the receiver and datum per point** (Eos Tools Pro datum setting), so G2 can be checked rather than inferred |

---

## 8. What counts as a tree (Bartleson) — 2026-10-20

The orchard's frost-protection **wind machines** are seen by the drone as ~13 m "trees". They distort heights
(the search circle picks them up) and crown matching (one was matched as lemon 8.2's treetop). Rule
(PREREGISTRATION Section 13; `00b_detect_non_tree_structures.py`):

**A detection is a NON-TREE STRUCTURE only if all three hold; everything else is a tree:**
1. **Taller than the orchard:** drone top > 2 × the tallest field-measured lemon (3.90 m → 7.8 m). At or below
   orchard height everything is treated as a tree, because lidar shape cannot tell a low structure from a lemon crown.
2. **Pole profile:** between 5 m and 70% of its top height, 90% of drone returns lie within **1.0 m** of its
   vertical axis. A real tree that tall carries foliage metres wide there; a tower or pole is < 0.5 m.
3. **Confirmed by evidence:** a field record, photo, or the author's site knowledge, written into the script with its source.

**What is removed:** only drone/Ouster points and CHM cells **above 4.5 m** (above every lemon) within the
structure's radius. The lemon canopy beneath stays. **No field tree is ever removed.**

| Detection | Location | Top | Pole spread | Evidence | Removed |
|---|---|---|---|---|---|
| 2028 | footprint 8 (near 8.2/8.3) | 13.45 m | 0.42 m | Field record "Wind turbine height test" + author | ✓ |
| 546 | footprint 5 clip (~17 m from centre) | 13.42 m | 0.44 m | none yet: same height and profile as 2028, probably a second wind machine | ✗ pending |

**Positive control (real tall trees):** see Section 9.

---

## 9. Testing the pole test on every tall object at Bartleson (2026-10-20)

The same profile was measured on **all 41 drone detections > 7.8 m** across the whole flight, using small circles
pulled from the full 15 GB cloud (`scratchpad` check; numbers below). Most are the eucalyptus/windbreak trees
along the orchard edges.

| Group | n | 90% spread, 5 m to 70% of top |
|---|---|---|
| Real tall trees | 36 | **2.32 – 4.85 m** (median ≈ 3.3 m) |
| Pole profile | 3 | **0.39 – 0.44 m** — 2028 (footprint 8, confirmed windmill), 546 (footprint 5 clip), 2441 (outside every clip) |
| Not measurable | 1 | 3014: no returns in the slice (at the edge of the data) |

The 1.0 m threshold sits in an empty gap (0.44 → 2.32 m), so **no real tree comes close to being flagged**.
The three poles share the same top height (12.75–13.45 m) and are spread across the orchard, which fits a set of
frost-protection wind machines. Only 2028 is confirmed. 546 needs the author's confirmation. 2441 is outside every
footprint, so it cannot affect any result.

---

## 10. First full Bartleson run — pooled results (2026-10-20, `run_bartleson.py`)

Settings: corrected field frame, confirmed structure 2028 removed, all ten walks placed by 01b. Confirmatory pool
= footprints 3, 4, 5, 6, 7, 8, 10, 11 (footprint 9 is the pilot). CIs resample footprints. Log:
`02_orchard_Bartleson/results/logs/run_bartleson_2026-10-20.log`; numbers: `02_orchard_Bartleson/results/2_analysis/pooled/pooled_summary.json`. O8 (GEDI
label 8) is placed but has no drone clip yet, so it is not in 04/05.

**Height vs hypsometer (n = 147 trees inside the Ouster walks)**

| Arm | Bias (m) | RMSE (m) | Rel. RMSE (95% CI) | Class |
|---|---|---|---|---|
| Drone, max CHM 1.5 m | +0.48 | 0.52 | 17.9% (16.0–20.1) | MARGINAL (uncertain) |
| Drone, segmented treetop | +0.33 | 0.39 | 13.2% (11.5–14.8) | MARGINAL |
| Ouster | +0.42 | 0.49 | 16.7% (13.9–19.0) | MARGINAL |
| Fused (max of both) | +0.51 | 0.55 | 18.9% (16.6–21.1) | MARGINAL (uncertain) |

- **The two lidars agree with each other far better than with the hypsometer:** Ouster vs drone RMSE 0.13 m,
  bias −0.06 m, CCC 0.95. The pre-registered reference check (4.5) is **flagged**: the hypsometer is the limiting
  reference. Every lidar arm reads +0.3 to +0.5 m above it, consistently.
- **Fusion is not worthwhile for height** (fused RMSE 0.55 vs best single 0.49), as predicted in 4.4.
- Including the pilot footprint 9 changes nothing (all arms within 0.1 percentage points).

**Crown width, Ouster vs drone (n = 116 crown pairs)**

| Metric | Bias (m) | RMSE (m) | Rel. RMSE (95% CI) | CCC (95% CI) | Class |
|---|---|---|---|---|---|
| Across-row width (primary) | +0.59 | 0.90 | 21.2% (16.9–25.6) | 0.56 (0.32–0.64) | FAIL (uncertain): rel. MARGINAL, CCC FAIL |
| Along-row width | +0.82 | 1.35 | 31.2% | 0.30 | FAIL |
| Equivalent-area diameter | +0.58 | 0.77 | 18.1% | 0.60 | FAIL (uncertain) |

- **The Ouster sees wider crowns than the drone** (+0.6 m across the row, +0.8 m along it). From below it sees lower,
  outer branches, and neighbouring crowns run together along the row.
- **CCC is structurally limited here:** the true crown-to-crown spread is small (drone SD 0.77 m), so even a
  modest systematic offset gives a low CCC. Relative RMSE alone would be MARGINAL. Report both; the rule requires both.

**Near-ground structure (mean occupancy across 8 footprints)**

| Band | Drone | Ouster | Both | Gain | Best-sensor CI half-width | Fusion worthwhile |
|---|---|---|---|---|---|---|
| 0–0.5 m | 0.97 | 1.00 | 1.00 | 0.000 | 0.000 | No (ground fills it) |
| 0.5–1 m | 0.34 | 0.42 | 0.46 | 0.032 | 0.036 | No |
| 1–2 m | 0.42 | 0.43 | 0.46 | 0.026 | 0.037 | No |
| 2–4 m | 0.31 | 0.39 | 0.40 | 0.010 | 0.035 | No |
| > 4 m | 0.00 | 0.02 | 0.02 | 0.000 | 0.010 | No |
| 0.1–0.5 m *(sensitivity)* | 0.56 | 0.91 | 0.95 | 0.041 | 0.011 | **Yes (7/8 footprints)** |

- **The Ouster alone captures nearly all near-ground structure**; adding the drone does not exceed sampling noise in
  any pre-registered band. Just above the ground (0.1–0.5 m) the drone sees 56% of columns and the Ouster 91%: the
  "drone shadowed under crowns" effect. It only shows once ground returns are excluded.
- **Negative control: PASS in 8/8 footprints**, every canopy band, every sensor (1–2 m: trees ≈ 0.91–0.94 vs random ≈ 0.21–0.24).
- *Correction 2026-10-20 (Section 11), to the 0.1–0.5 m reading above:* the voxel overlap shows a **sampling-density** effect, not shadowing.
  Within 0.5 m the drone has a return next to 96% of the Ouster's 0.1–0.5 m structure, and under crowns it misses only 0.1%.

---

## 11. Sensor overlap: what does each sensor see that the other misses? (2026-10-20, `08_sensor_overlap.py`; exploratory)

**Why this analysis.** The fusion question behind the whole study (and the AGU abstract's "where must an accessible
scan be fused?") is practical: *if a program can afford only one sensor, what does it miss, and where?* 05 answered
"does the union beat the best sensor by more than sampling noise?" (no). It doesn't say where the sensors differ, and
column occupancy hides the vertical layers. Rules were fixed before running (PREREGISTRATION Section 13, "7a"):
0.25 m voxels, 0.1–8 m, 0.5 m / 0.25 m tolerance (from the worst walk-placement uncertainty), and a noise floor of Ouster
voxels above the drone canopy. A unique contribution counts only if it is beyond the noise and ≥ 10%.

**Inputs.** 8 confirmatory footprints (pilot 9 run, not pooled). The walks cover 100% of every footprint circle.
Domain points per footprint: drone 0.44–0.69 M, Ouster 1.9–3.2 M (4–6× denser). Noise floor = **1.0% of Ouster voxels**
(95% CI 0.8–1.1%). The mirror check (drone voxels above the drone's own CHM) is 0.000% in every footprint.
Log: `02_orchard_Bartleson/results/logs/overlap_2026-10-20.log`. Numbers: `pooled_summary.json` → `overlap`.

**Result (pooled, primary tolerance; share of the combined structure in each layer that a single sensor misses)**

| Band | Missed by a drone-only survey | Missed by an Ouster-only survey | Strict voxel overlap (Jaccard) | Density-matched: drone-only misses |
|---|---|---|---|---|
| 0.1–0.5 m | 4.4% (2.2–6.9) | 0.0% | 0.45 | 3.5% |
| 0.5–1 m | 1.6% (1.4–1.9) | 0.3% | 0.59 | 0.7% |
| 1–2 m | 0.3% (0.2–0.4) | 0.1% | 0.76 | 0.1% |
| 2–4 m | 7.1% (5.1–9.8) | 0.0% | 0.63 | 2.3% |
| > 4 m (no lemon canopy; 0.4% of all voxels) | 96% | 0.1% | 0.03 | 90% |

Under crowns (drone CHM ≥ 1 m) the drone-only miss is ≤ 0.1% from 0.1 to 2 m, and 4.0% at 2–4 m. Above 4 m and in
open columns, the shares are large, but the voxel counts are tiny: e.g., open 2–4 m holds 2,268 Ouster voxels out of
about 313,000 in total.

**Where the "missed" voxels are** (`08b_overlap_distance_diagnostic.py`, post hoc;
`pooled/overlap_distance_diagnostic.csv`). Ouster voxels with no drone voxel within d:

| Band | d = 0.5 m | 1.0 m | 2.0 m | 3.0 m |
|---|---|---|---|---|
| 0.1–0.5 m | 2,047 | 129 | 0 | 0 |
| 0.5–1 m | 586 | 79 | 3 | 0 |
| 1–2 m | 249 | 60 | 4 | 2 |
| 2–4 m | 4,195 | 1,675 | 594 | 346 |
| > 4 m | 791 | 654 | 567 | 537 |

**What it shows**
1. **The two lidars see the same orchard.** Below 2 m, everything the drone "misses" lies within 1 m of something it
   did see. It is the same structure sampled more sparsely, not hidden structure. Both predictions in s13 failed. The drone is
   *not* shadowed under these crowns (≤ 0.1% missed), and the walked Ouster does *not* miss crown tops (0.0% at 2–4 m).
   *Why:* Bartleson crowns are short (2–4 m), open-grown and gapped. The drone's dense multi-return pulses reach the
   ground under them, and a scanner carried down the alley is within a few metres of every crown top.
2. **The only real difference is a crown-edge fringe at 2–4 m.** It sits 0.5–1.5 m outside the drone's crowns, and
   density matching shrinks it by two-thirds (7.1% → 2.3%). This is the same thing the crown-width test measured: the
   Ouster's crowns are +0.6 m wider. It is either real outer twigs that the side-looking scanner samples more densely,
   or edge smear (mixed-pixel returns, wind, local SLAM drift). This analysis can't separate the two (NEXT_STEPS).
3. **Above 4 m, the Ouster-only voxels behave like noise.** Most are > 3 m from any drone return, above a canopy whose
   tallest lemon is 3.9 m. They match the 1% noise floor.
4. **Methods lesson: grain must exceed registration uncertainty.** With zero tolerance, 17–47% of voxels "differ"
   between sensors in every band. Almost all of that disappears within 0.5 m, the walk-placement uncertainty. A fusion
   gain reported at a grain finer than the registration error measures the registration, not new information.

**What it means for the larger question.** At the simple end of the structure gradient, the sensor choice is about
**cost, coverage and placement, not visibility**. Either lidar captures the canopy, and they agree on height to 0.13 m.
The drone covers hectares and places itself (GNSS). The backpack sees as much, but it needed the drone CHM to be placed
(01b), and its bucket-GCP placement was 2.1 m off (O1). So its weak link is position, not sight.
*Correction 2026-10-20 (Section 12):* the 2.1 m bucket-GCP offset was the Arrow datum, not the GCP method. With the
OPUS shift applied, the bucket placement of O1 lands 0.16 m from the automated one (PASS). **The backpack doesn't need
a drone to be placed, only datum-consistent GCPs.** Occlusion is what
would make fusion pay, and it should rise with canopy height and closure. That is the test the Arboretum (tall,
multi-layer) makes, and B2 (closed rainforest, where single-view photogrammetry lost the sub-canopy) is the extreme.
Bartleson is therefore the baseline: "fusion adds ~0 here" is the reference point the Arboretum's gain is measured against.

---

## 12. Second Bartleson pass: registration, reference error, crowns, GEDI, stems, crown base (2026-10-20)

All rules were logged in PREREGISTRATION Section 13 before running. Code: one site configuration (`slo_common.SITES`),
`py run_site.py --site bartleson`. Log: `02_orchard_Bartleson/results/logs/run_site_2026-10-20_full.log`. The refactor
reproduced every earlier result value (`run_site_2026-10-20_refactor.log`). Confirmatory pool = 8 footprints.

### 12.1 Registration: how well can a GNSS-free backpack be placed? (`01c_registration_table.py`)
| Method | Walks | Placement error | Class (PASS ≤ 0.60 m) |
|---|---|---|---|
| Automated, against the drone CHM (01b) | 10/10 | uncertainty 0.17–0.42 m (shift + 1° heading at 12.5 m) | PASS, all |
| Bucket GCPs (Kara, O1), as georeferenced | 1 | 2.14 m from 01b | FAIL |
| Bucket GCPs + Arrow datum shift (OPUS) | 1 | **0.16 m** from 01b | PASS |

**Meaning.** The bucket-GCP "failure" was the datum (ITRF2020 buckets on a NAD83 drone), not the method. Once the
datum is consistent, a backpack walk can be placed with cheap GCPs and no drone. This moves the backpack into its
own row of the cost table. Caveat: n = 1 for the GCP method; the Arboretum walks should be GCP-placed too, as a second test.

### 12.2 How much of the height "MARGINAL" belongs to the hypsometer? (pool_results: `reference_uncertainty`)
Three-cornered hat on 147 trees: hypsometer random error **0.21 m (95% CI 0.17–0.23; 7% of mean height)**, Ouster
0.12 m, drone ≈ 0.01 m. As stated in advance, the lidars share the field position and the extraction circle, so their
errors correlate. The hypsometer figure is an upper bound and the lidar figures are lower bounds; the drone's ≈ 0 is that artefact.

| Lidar | Bias vs hypsometer | Error if the bias is the hypsometer's | Error if the bias is the lidar's |
|---|---|---|---|
| Drone (max CHM) | +0.48 m | 0.01 m (0.3%) → PASS | 0.48 m (16.5%) → MARGINAL |
| Ouster | +0.42 m | 0.12 m (4.1%) → PASS | 0.44 m (15.1%) → MARGINAL |

**Meaning.** Every lidar height error is either ~PASS or MARGINAL, depending only on who owns a +0.4–0.5 m offset.
Random scatter is small for every instrument. **The open question is one systematic offset**, which a ~2 h pole
check on 15–20 trees would settle. Until then the margin of error carried into the capability map is this bracket.

### 12.3 Crown width: the disagreement is sparse edge returns (`04b_crown_edge_sensitivity.py`)
| Ouster cells kept if returns above 1 m ≥ | Pairs | Across-row bias | Rel. RMS | CCC | Class |
|---|---|---|---|---|---|
| 1 (primary) | 116 | +0.59 m | 21.2% | 0.56 | FAIL (uncertain) |
| 2 | 119 | +0.19 m | 11.1% | 0.81 | FAIL (uncertain) |
| 5 | 125 | +0.04 m | 8.3% | 0.88 | FAIL (uncertain) |
| 10 | 127 | +0.02 m | 7.7% | 0.89 | FAIL (uncertain) |

The 08 fringe voxels (2–4 m, no drone voxel within 0.5 m) hold a **median of 1 Ouster return** (86% hold ≤ 2),
against 74 in voxels both sensors see. **Meaning.** The two sensors agree on the crown. The Ouster's extra width is a
halo of single returns at crown edges (mixed-pixel/edge returns, wind, or very sparse twigs). With a 5-return rule the
bias vanishes and relative error is PASS-level. CCC stays just under 0.90 because lemon crowns vary little (drone SD
0.77 m). The primary class stays FAIL (uncertain), as pre-registered. The Arboretum crown rule should carry a
minimum-return threshold; decide k and log it before that run.

### 12.4 GEDI over a 3.4 m orchard (`07_gedi_footprints.py`)
| Set | n | RH98 − drone P98 | RMSE | Plot-level class |
|---|---|---|---|---|
| Pre-registered (field-footprint V3 shots) | 9 | +1.10 m | 2.33 m (69%) | FAIL (uncertain) |
| All quality V3 shots on the orchard | 31 | +0.57 m | 1.35 m (40%) | FAIL (uncertain) |
| – power beams | 16 | +0.24 m | 0.49 m (14%; CI 9–19%) | **MARGINAL (uncertain)** |
| – coverage beams | 15 | +0.92 m | 1.87 m (57%) | FAIL (uncertain) |
| V2 shots on field footprints 1–2 | 2 | +15.6, +16.7 m | — | listed only |

- **Correction (audit 2026-11-16, F1): the power-beam MARGINAL class is not evidence that GEDI measures this canopy.** Across the 16 power-beam shots RH98 (3.65 ± 0.31 m) has r = 0.03 with drone P98 (3.42 ± 0.30 m); predicting one constant for every shot gives RMSE 0.38 m, better than 0.49 m. All 31 quality shots: r = −0.07. Shots date from 2019–2022; the drone flew in 2026. Report it as "no relationship with drone height", not as "power beams come close". Details: `3_tasks/session_notes/2026-11-16_independent_audit.md`.
- **Geolocation is not the problem here.** A ±10 m shift changes the drone P98 by only ~0.12 m (median IQR); the orchard is uniform.
- **Three shots are ground-finding failures.** V3 footprint 3 (RH98 10.1 m) and the two 2024 V2 shots (18.9, 20.5 m) have
  RH25 of 3.4–4.8 m, above the canopy top, so the waveform's ground was placed several metres too low. No shift of the
  footprint explains them (0/300), and all three passed the quality flags. **A quality-flagged GEDI shot over short,
  open vegetation can still be off by 7–17 m.** Described, not filtered (no rule was set in advance).
- Night vs day is confounded with beam type (every coverage-beam shot was at night), so it isn't interpreted.
- The walked Ouster's plot P98 reads +0.42 m above the drone's (n = 9), though tree heights agree to −0.06 m. The P98
  of cell maxima picks up the Ouster's edge halo and above-canopy noise (12.3; noise floor in Section 11).

**Meaning.** The prediction holds for GEDI as pre-registered: it can't resolve this canopy (FAIL). There is a usable
nuance for agroforestry users. Power-beam shots with a sane waveform track plot canopy height to ~0.5 m. Coverage beams
and missed-ground waveforms don't. A capability-map cell for GEDI therefore needs the beam type next to it.

### 12.5 Stem diameter at 10 cm (`06_stem_dbh.py`; exploratory)
115/148 stems passed the gates (78%, completeness MARGINAL), but they read **+36 cm too wide (RMSE 39 cm) → FAIL**.
Pilot diagnosis (footprint 9): only 5–20% of the slice points lie within 15 cm of the densest cell at 0.1, 0.3 and
0.5 m. The lemons' skirt foliage hangs to the ground, so the slice is mostly leaves, and the circle fit takes a
foliage ring. **Meaning.** Like B2 (where the limit was the single viewpoint), the stem is unrecoverable here, but the
limit is occlusion by the tree's own skirt, not the sensor. The Arboretum, at 1.3 m on clear boles, is the real test.
No rule was changed after seeing this.

### 12.6 Crown base height, the ladder metric (`09_crown_base_height.py`; exploratory)
All 116 crowns, in both sensors and at every threshold (5/10/20%), sit at the 0.5 m floor: the lemons are skirted to
the ground. **Meaning.** The metric is untestable at Bartleson (no variance; CCC undefined), and that itself describes
an orchard managed without a crown lift. The code is ready for the Arboretum, where crown bases are high and the
walked lidar should matter most.

## 13. Verification pass (2026-10-21): are the placements and heights accurate?

Purpose: before the 10/28 presentation, check the two links that every Ouster number hangs on with evidence that
doesn't come from the method itself. Rules logged in PREREGISTRATION 13 (2026-10-21).

### 13.1 Bucket check of every walk (`01d_bucket_gcp_check.py`; `02_orchard_Bartleson/results/1_georeferencing/bucket_check/`)
Kara pushed the Arrow bucket survey for all ten walks (30 points). Each bucket was looked for in the placed cloud.

| | Result |
|---|---|
| Buckets found (unambiguous) | **13 / 30, in 5 walks** (O1 3, O3 2, O5 3, O7 2, O9 3). Every one is a clear 0.4 m ring on open ground (`bucket_zooms.png`) |
| Offset, cloud − Arrow (with the OPUS datum shift) | median **0.28 m**, RMS **0.36 m**, max 0.66 m; 12 / 13 ≤ 0.60 m → **PASS** |
| Shared direction across walks | mean vector (−0.10 E, +0.08 N) m: **no systematic bias**, so the OPUS shift is confirmed independently |
| Per walk (mean vector) | O1 0.10, O5 0.27, O7 0.15, O9 0.15 m (PASS); **O3 0.62 m (MARGINAL)**, both buckets in the same direction (scatter 0.05 m) |
| Sensitivity of the post hoc rule | looser: 14 found, median 0.30, max 0.80 m; stricter: 7 found, median 0.33, max 0.66 m. Conclusion unchanged |
| Not found | all 15 buckets of the **even walks (O2, O4, O6, O8, O10)**, and O3B, O7B. A 6 m search finds nothing bucket-shaped either, so the buckets are not in those clouds (a misplaced walk would still show its bucket somewhere). Open question for Holly/Kara |

**Meaning.** For the five walks we can test, the automated placement agrees with independent GNSS ground control
within the Arrow's own spec. O3 is the one weak walk, and 01b already flagged it (lowest canopy r 0.77, highest
uncertainty 0.42 m). Its 0.62 m sits just past PASS, well inside the crown (MARGINAL ≤ 1.10 m). The bucket-GCP result
moves from n = 1 walk to n = 5. Figure: `bucket_offsets.png`; all walks over the drone CHM:
`02_orchard_Bartleson/results/figures/georef_overlay.png` (`scripts/3_figures/fig_georef_overlay.py`).

**A flaw this found:** 01b reports a shift uncertainty of 0.00 m for O7 and O8 (only one 0.25 m search cell lies within
0.02 r of the peak). The honest floor is the search step, so 01c should report at least 0.25 m there. Not yet changed.

### 13.2 lidR cross-check of the Ouster ground (`1_georeferencing/lidr_crosscheck/`; `results/.../lidr_crosscheck/O01/`)
Same leveled O1 file, 20 m circle; Kara's lidR route (CSF + TIN) against our numpy ground.

| | ours − lidR |
|---|---|
| Ground (cells within 19 m) | median −0.08 m (IQR −0.13 to −0.04): our ground is slightly lower |
| Treetops (n = 41 lidR `lmf` tops, 3.8–8 m) | **bias +0.08 m, RMSD 0.11 m**, max 0.29 m (same for `p2r(0)` and `p2r(0.2)`) |
| Canopy cells vs `p2r(0)` / `p2r(0.2)` | median +0.06 / −0.03 m; `p2r(0.2)` widens crowns (mean −0.27 m on edge cells) |

**Meaning.** Our port reads Ouster tree heights 0.08 m higher than lidR would. That is about a fifth of the
+0.3–0.5 m offset against the hypsometer, and the drone (Kara's lidR CHM) shows the same offset, so the height
result is not an artifact of the Python port. It points again at the hypsometer reference (pole check). If the
Ouster arm were rerun with lidR's ground, its bias would drop by ~0.08 m; that should not change its class (MARGINAL), but it has not been rerun.

### 13.3 Bucket check, tier 2 (2026-10-21, after the author's notes)
The author confirmed a bucket stood at every walk, often next to a tree. Under a lemon skirt the tier-1 rule can't see
it, and the skirt hides part of it, so it reads short. Tier 2 (PREREGISTRATION 13) adds 8 compact objects, each
checked by eye (`bucket_tier2_zooms.png`).
**Tiers 1 + 2: 21 / 30 buckets in 9 / 10 walks, median 0.29 m, RMS 0.42 m (PASS), max 0.80 m; mean vector
(−0.09 E, +0.14 N).** O10's three are indistinguishable from the skirts. Every walk but O10 now has an independent check,
and none shows a misplacement.

## 14. Second verification round: near-ground correction, canopy cover, detection, capability map (2026-10-21)

### 14.1 The near-ground result was mostly ground noise (`05b_understory_density.py`)
While inspecting the buckets, the ground showed as a 0.10–0.12 m thick layer in every walk. On bare open columns
(nothing above 0.6 m), 05's rule (≥ 1 return in 0.1–0.5 m) scores the Ouster 88–94% "occupied" and the drone 33–52%.
The 2026-10-20 sensitivity result (Ouster 0.91 vs drone 0.56) was therefore mostly noise × point density.
**Rerun at a 0.3 m floor (bare ground ≤ 7% for both, 8/8):**

| Band | Occupancy drone / Ouster | NRD drone / Ouster | Fusion worthwhile | Neg. control | NRD rank agreement |
|---|---|---|---|---|---|
| 0.3–0.5 m | 0.21 / 0.32 | 0.024 / 0.137 | 3/8 (gain 0.05) | 8/8 both | ρ 0.69 |
| 0.5–1 m | 0.34 / 0.42 | 0.11 / 0.37 | 0/8 | 8/8 both | ρ 0.98 |
| 1–2 m | 0.42 / 0.43 | 0.32 / 0.46 | 0/8 | 8/8 both | ρ 0.90 |

**Meaning.** The direction holds: from the side the Ouster sees more of the low skirts than the drone sees from above,
and it is vegetation (negative control). But the size shrinks from "+35 points" to "+11 points", and combining
sensors is worthwhile in only 3 of 8 footprints. In an open orchard the drone alone gets most of the structure; the
Arboretum, with real understory under tall crowns, is where the backpack should matter. **For every site: set a
near-ground floor above each sensor's measured ground noise, and compare shares of returns, not "any return".**

### 14.2 Canopy cover (`10_canopy_cover.py`)
Cover > 1.3 m: drone 0.41, Ouster 0.46; **PASS 8/8** (mean |diff| 0.05). With the k = 5 edge rule the gap is 0.02;
at 2 m it is 0.09 (6 PASS, 2 MARGINAL). **Meaning.** Either sensor gives stand cover. The Ouster's small excess is
the same single-return edge halo as in the crown widths (12.3), now seen in a second metric.

### 14.3 Detection rate (`11_detection_rate.py`)
Scored against **all 111 surveyed trees** in the 8 footprints (Kara's `clipped_ground_trees_br.csv`), not the
height file. The height file holds only trees with a hypsometer height and would have dropped 6 trees in footprint 11.
**Drone 99% (110/111), Ouster 98% (109/111): PASS.** Both miss 8.15; the Ouster also misses one in footprint 11.
**Meaning.** In a gridded orchard, finding trees is solved for both lidars. The test only becomes informative at
the Arboretum.

### 14.4 Capability map, first draft (`scripts/4_deliverables/class_table.py` → `results/cross_site/`)
Bartleson and B2 columns are filled; the Arboretum column is pending. Every cell is read from a result file.
Figures for 10/28: `02_orchard_Bartleson/results/figures/` (`fig_height_trees`, `fig_gedi_triplet`, `fig_cover_understory`,
`georef_overlay`) + `bucket_check/bucket_offsets.png` + `results/cross_site/capability_map.png`.
Note: the B2 height cell is FAIL under the shared thresholds (PREREGISTRATION 10: rel RMSE 71%, n = 12). The 2026-08 B2
summary called it "marginal" under the poster's own rule.

### 14.5 Upstream input change, frozen field list, full rerun (2026-10-21 evening)
Kara reran her Bartleson segmentation on 10/21. Her comparison file went from 204 trees to her 120 matched trees, and her treetops are now capped at 7 m (on purpose). Our pipeline read both live. The field list is now frozen in the repo (`0_setup/freeze_field_trees.py`; PREREGISTRATION 13), and the structure list is kept as decided. The full pipeline was rerun on the frozen list.
**Every confirmatory number is unchanged.** Only the segmented-drone sensitivity arm (CCC 0.61 → 0.64) and DBH (bias +36.4 → +36.2 cm) moved, and neither changed class.
**Lesson for the Arboretum:** never read a collaborator's analysis output live. Freeze a copy in `results/0_setup/` first.
The margin-of-error calculator scaffold is in `scripts/4_deliverables/margin_calculator.py` → `results/cross_site/margin_calculator.{csv,md}` (Bartleson bins; most descriptor bins read "insufficient data" until the Arboretum adds tall and closed-canopy trees).

### 14.6 Crown follow-up: width and volume (author: "do whatever you can to make crowns work")
**Width.** The pre-registered primary stays FAIL (k = 0: relative RMSE 21.2%, CCC 0.56). With the edge rule (k = 5),
relative RMSE is **8.3%, inside PASS**, and CCC is 0.88 (k = 10: 7.7%, 0.89). Only CCC keeps it below MARGINAL (0.90). In a uniform
orchard the between-tree spread is small (drone SD 0.77 m), and CCC rewards spread. **Meaning:** once the halo is removed,
the two sensors agree on crown width to within ~8%; the orchard is too uniform for CCC to confirm it. The Arboretum,
with varied crowns, is the real test (k = 5 already fixed for it).

**Volume (`12_crown_volume.py`, alpha 0.5 m on 0.1 m voxels, inside the drone crown, ≥ 0.5 m).** Ouster 28.1 vs drone
22.3 m³ per crown; CCC 0.78 → **FAIL** (alpha 1.0 m: 0.79; hull: 0.61). Occupied voxels: the Ouster has ~2× the drone in
every layer, 3× at 0.5–1 m. A return-count rule removes *drone* volume, so the drone is the sparse sensor inside the crown.
**Built from both sensors, the Ouster sees 96% (IQR 94–98%) of the combined crown, the drone 77% (73–80%); combining
adds 4% over the Ouster.** **Meaning:** crown volume is not interchangeable between the sensors. The walked lidar
nearly captures the whole crown alone, and the drone misses about a quarter (the interior and underside). That makes
volume, unlike height or cover, the metric that justifies a walked scanner, or fusion if a drone is already flown.

### 14.7 Why do both lidars read ~0.4 m above the hypsometer? (2026-10-21; diagnostic, no rule changed)
Author's view: the hypsometer probably under-reads, and the Ouster is likely the most accurate (ground to the highest
point it sees). Tested with existing data (199 trees, drone CHM):
1. **The offset depends on how "top" is extracted.** Drone max within r of the stem: r 0.25 m → +0.16; 0.5 → +0.31;
   0.75 → +0.39; 1.0 → +0.44; 1.5 (the rule) → +0.49; 2.24 → +0.55 m. The max of a rough canopy surface grows with the
   area searched: thin upright shoots and the crown's off-centre high points count. The one-to-one segmented treetop
   gives +0.33.
2. **No growth with height** (slope −0.10 m per m, r −0.17; Ouster −0.04): an additive offset, not a proportional sighting error.
3. **No rounding in field heights** (decimals spread evenly).
4. **It changes by survey day:** +0.42 (8/21, 10/4) vs +0.54 to +0.57 m (8/18, 8/20, 9/1), n ≈ 30–43 per day (SE ≈ 0.03).
   The drone is one flight, so a ~0.15 m day-to-day shift comes from the field side, or from the different blocks
   measured each day (the two can't be separated with these data).
5. Already known: the two lidars agree to 0.13 m, from independent grounds and platforms, and the three-cornered hat gives
   the hypsometer the largest random error (0.21 m vs Ouster 0.12 m).
**Take.** The two lidars measure the same "highest point" consistently; that part is solid. The +0.4 m has two parts:
(a) ~0.15–0.3 m is about definition and extraction, highest twig within a circle vs the crown top a person sights, and it
shrinks as the search circle shrinks; (b) the remaining ~0.15–0.3 m, plus its day-to-day drift, most likely comes from how
the hypsometer was used: on rounded, skirted lemons the true apex and the stem base are both hard to sight. Neither part
says the lidar is wrong; the lidar measures a slightly different, better-defined quantity. A **pole check** settles it:
on ~15 lemons, measure to the main crown top AND to the highest shoot. Instrument details are needed too: model, how
the base was sighted, and the reference height setting.

### 14.8 Hours log (`results/cross_site/hours_log.csv`)
Ouster: walk recording 6.8–10.2 min (pcap, median 7.6), plot cycle 10–20 min with buckets → ~0.3–0.7 person-h per footprint
(2 people assumed). Conventional (hypsometer + tape + app, 2 people): 1–1.5 h → 2–3 person-h per footprint. Campaign:
~12 sessions of ~4 h × 2 people since 8/15 (~96 person-h, including rework after GEDI V3 moved footprints). Drone and
processing hours are still TBD. **Meaning:** per footprint, the walked scanner takes 3–9× less field time than conventional
measurement, and it delivers height (MARGINAL vs the hypsometer, PASS vs the drone), cover and the most complete crown volume.

### 14.9 Field protocol answers (author, 2026-10-21)
- **Heights and DBH:** one observer throughout (Kara Davis: hypsometer + DBH tape); Holly recorded in the Working Trees app.
  The +0.42 vs +0.55 m day-to-day difference in the offset (14.7) is therefore not an observer change. It is either the
  orchard block measured that day, or conditions on the day.
- **Arrow positions:** taken by both, as close to the trunk as possible.
- **Ouster walks:** two people (Holly and Kara), which confirms the hours-log assumption.
- **Hypsometer model, base-sighting method and reference height:** unknown for now; to be answered next session.


## 15. PC session 2026-10-22 (laptop/PC work only; no point clouds)

### 15.1 B2 cells of the capability map, computed from the B2 tables (`2_analysis/b2_summary.py`)
Until now the B2 cells in `class_table.py` were typed in by hand. They are now recomputed from the B2 result tables
(`01_rainforest_B2/3_data/`) with `slo_common.agreement_stats`, written to `01_rainforest_B2/9_slo_extension/b2_summary.json`,
and checked against the published values. `class_table.py` stops if any check fails. **12/12 checks match**: detection
54/13/49 of 116; placement mean 0.25 m, max 0.36 m, n = 67; coffee height n = 12, MAE 0.885 m, relative RMSE 71%;
stem r = −0.37, n = 8; emergent-tree crown volume vs field biomass r = 0.52, n = 15.

Two cells were corrected to the frozen rules (ERROR_THRESHOLDS 10), with no number changed:
- **Placement:** was PASS; the rule says n/a for B2, reported as-is → **As-is**.
- **Crown width:** was FAIL; the rule says not tested (no second sensor), poster result stands → **Not recoverable**.
Added: **Crown volume, Described** (r = 0.52 with field biomass, emergent trees, as-is per ERROR_THRESHOLDS 5).
Added, exploratory (post-poster, not a pre-registered cell): height of the canopy-exposed large trees, relative RMSE 35%,
bias −0.3 m, n = 25 → FAIL under the shared thresholds. In the class table only; the map cell keeps the coffee result.
**Meaning:** at the closed-canopy end, a single photogrammetric scan places plants well but fails every sizing metric.
Height improves for trees that reach the canopy skin (71% → 35%) but stays FAIL.

### 15.2 Arboretum crown segmentation settings (drone CHM only; `0_setup/arboretum_segmentation_check.py`)
Kara's notebooks 7 (Dalponte) and 8 (watershed) are tuned for Bartleson only (window 4.25 m, height cap 7 m to drop wind
machines, crown cap 10 m), and no Arboretum segmentation exists. Three settings were run on the 2025 drone CHM
(0.25 m → 0.5 m by cell maximum), scaling size parameters by the median-crown ratio 6.73 / 4.37 = 1.54:

| Setting | Window | Crown cap | Treetops | Crown diameter median (p10–p90) | Stopped by cap | Suspected split pairs |
|---|---|---|---|---|---|---|
| A Bartleson unchanged | 5.00 m | 10.0 m | 274 | 7.3 m (3.0–10.9) | 15.0% | 4.0% |
| B our 5 m window × 1.54 | 7.70 m | 15.4 m | 158 | 9.4 m (3.6–13.1) | 4.4% | 0% |
| **C Kara's 4.25 m × 1.54 (chosen)** | **6.55 m** | **15.4 m** | **195** | **8.6 m (3.2–12.4)** | **2.6%** | **0%** |

A visibly cuts the largest crowns into 2–5 pieces; C keeps them whole and still separates the smaller trees. The author
chose C (PREREGISTRATION s13, 2026-10-22). `0_setup/arboretum_drone_treetops.py` writes the drone treetops/crowns in
Kara's format (`03_arboretum/results/0_prep/drone_treetops_C.csv`: 195 treetops, 2.0–23.8 m), used by 02, 00b and 04.
**Checks:** the treetop file reproduces setting C of the check exactly (195, 8.57 m) through the shared code path; the
refactored 04 gives identical treetops, crowns and smoothing at Bartleson in three 60 m windows (old vs new code).
**Not checked yet:** how these crowns match field trees (that is the drone detection cell, computed in the real run).

### 15.3 Footprint numbering and the Arboretum crosswalk (`0_setup/00_footprint_crosswalk.py --site arboretum`)
**Rule (author, 2026-10-22):** footprints are named by the **Field Maps plot number** (tree 9.2 = plot 9, tree 2).
**Bartleson:** 12 plots were measured. GEDI later judged the 2024 (V2) flight unusable, so 10 are used: the 10 V3 shots
(blue circles; two rows of four and one of two). Ouster walks are numbered by GEDI label, which is also Kara's figure
order (`fp_rename`):

| Walk | O1 | O2 | O3 | O4 | O5 | O6 | O7 | O8 | O9 | O10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Field Maps plot | 9 | 10 | 8 | 7 | 6 | 5 | 11 | 12 | 3 | 4 |

Plots 1–2 (V2 shots) were not walked; their 32 trees enter only the all-trees drone vs hypsometer height arm (not GEDI,
not the 147-tree pooled footprint result). **Plot 12 (O8) was measured, but its trees are not in the Field Maps export:**
of the 204 positioned trees, none lies within the O8 circle (nearest 7.c at 26.8 m) and none is labelled 12.x. O8 stays
sensor-only until those records are recovered. Use Field Maps numbers on shared figures (Kara's figures renumber
plot 9 as "Footprint 1", etc.).

**Arboretum (provisional).** Workbook labels are species.tree (e.g. 28.4), not plot.tree; the plot comes from the
"Footprint" column. Six plots with field data (7 and 8 lost). The plots line up with Kara's first (V2) GEDI run
(`CODE/Notebook_Test1_Arb_Output_Files/arb_test_1_gedi_shots_clipped.geojson`): every plot's trees centre on one shot
(1.7–6.9 m). The V3 files move five of those shots by 1.3–5.0 m and lack plot 4's 2025-04-04 shot, so the crosswalk rule
(2.4: V3 first, V2 fallback beyond 12.5 m) gives V3 for plots 1, 2, 3, 5, 6 and V2 for plot 4. Field Maps plot 5 is the
west plot (RH98 14.93 m) and plot 6 the east one next to plot 4 (9.85 m); the Arboretum poster labels these two the other
way round. One tree (28.4) has Footprint "4_6": in every file on hand the plot 4 and 6 circles overlap (centres 18–19 m
apart). **Pending:** the current footprint layer from Kara's Arboretum QGIS project (not on SharePoint), which may remove
the overlap; then the crosswalk is rebuilt from it. The Bartleson crosswalk is frozen (10/19) and not rebuilt: a rebuild
gives identical shot matches but counts 5 fewer trees in plots 1, 2, 9 (trees with no recoverable position, dropped from
the frozen field list on 10/21).

### 15.4 Arboretum inputs frozen (`0_setup/freeze_field_trees_arboretum.py`, `freeze_input_manifest.py`)
The 81-tree Arboretum list (Kara's workbook, 'Biomass Calcs') is copied to `results/0_setup/field_trees_arboretum_frozen.csv`
and every script reads the copy (`arboretum_field_trees(source="frozen")`). **Check:** all columns equal the live workbook
read for all 81 trees. Counts: plots 1–6 = 19, 9, 6, 24, 10, 12, plus one "4_6" tree; 81 with position, height and DBH;
23 multi-stem. Workbook SHA-256 2f6a496c… is the same as in the 10/21 manifest. **Manifest 2026-10-22:** all 18 inputs of
the 10/21 manifest unchanged; 9 inputs added (Arboretum frozen list, V2/V3 shot files, DTM, drone treetops, crosswalk,
and three already-used Bartleson inputs that had not been fingerprinted yet). Fixed: the manifest script crashed on
repo-held inputs (added to its list after the last run), which are now recorded as `repo\<path>`. Rebuilding the
Arboretum crosswalk from the frozen list gives a byte-identical file.

### 15.5 Remaining Arboretum decisions (logged in PREREGISTRATION s13, 2026-10-22)
- **Height radius 2.24 m** (⅓ of the median crown, same rule as Bartleson's 1.5 m); 1.5 m as sensitivity (`02 --radius`).
- **Zeros are missing values.** Kara's workbook uses 0 for "not measured": 3 heights (11.1, 16.4, 38.3) and 15 DBH
  (Arbutus ×3, Chilopsis ×3, Laurus ×2, one redwood, others). `slo_common._pos` reads them as missing; the frozen copy keeps
  the raw zeros. **78 trees enter the height arm; 66 have height + DBH** (reconciles "66 vs 65"; Bartleson has no zeros).
- **Structure rule:** known structures only (pole profile + author confirmation). Open: does a windmill lie inside an
  Arboretum plot? `run_site --site arboretum` stops at 00b until the list is set.
- Still open: the Arboretum pilot plot (Field Maps 5 vs 6; settled when the 10/06 walk is placed on the GSL machine) and
  the current Arboretum footprint layer (15.3).

### 15.6 Presentation figures from result tables (`3_figures/fig_key_bartleson_extra.py`)
In `02_orchard_Bartleson/results/figures/`: `fig_crown_edge_rule.png` (width error and CCC vs k, with the frozen class
bands), `fig_overlap_profile.png` (pre-registered bands, pooled with CIs: drone-only misses ≤ 7.1%, Ouster-only ≤ 0.3%,
both below the 10% materiality line), `fig_height_bracket.png` (drone 0.3–16.5%, Ouster 4.1–15.1% of mean height:
PASS if the offset is the hypsometer's, MARGINAL if it is the lidar's). The capability map (`results/cross_site/`) now has
the B2 column (15.1). **Check:** every plotted number equals METHODS 11, 12.3/14.6 and 14.7. A first draft of the overlap
figure used fine 0.25 m bands to 5 m and showed a 90% "miss" above 4 m; those bands hold almost no drone voxels and the
Ouster voxels there are above-canopy returns, so the figure uses the pre-registered bands, as METHODS 11 does. Palette
validated (dataviz validator: all checks pass; GEDI green's low contrast is covered by direct labels).

### 15.7 Cost-vs-accuracy table, scaffold (`4_deliverables/cost_table.py`) and processing-time logging
`results/cross_site/cost_table.{csv,md}` joins the hours log with the capability classes, one row per sensor (combination);
missing inputs show as TBD with what is needed. Filled: field person-hours per footprint for conventional (2–3) and Ouster
(0.33–0.67), and the classes. **Still needed:** B2 Matterport field and processing hours (author), drone flight and
processing hours (Aakash/Marc), the equipment tier for Matterport and the hypsometer kit (not in the pre-registered tier
list). **Processing time:** `run_site.py` now times every step and writes `results/<site>/logs/timings_<date>.csv`, even
when a step fails (tested on the PC: written after a failing step). The first timed run is on the GSL machine.
Regression on the PC: rerunning 02 (all trees, drone vs field) reproduces the committed result (differences ≤ 1e-15).

### 15.8 End-of-day error review (2026-10-22)
**Found and fixed (no confirmatory number changed):**
1. **Crown port check "failed" since 10/21 18:12** in all 9 Bartleson footprints, so every crown summary carried "do not
   report". Cause: Kara's upstream rerun replaced the reference file; our port and settings never changed, and they
   matched her 10/20 crowns exactly (git history: 100%, 0.0 m² up to a209200). Fixed in 04; the warnings clear at the next
   04 run (needs the walk point files, so GSL machine).
2. **GEDI cell note stale** (typed in): now read from `gedi_summary.json`.
3. **B2 cells contradicted the frozen rules** (placement, crown width): fixed (15.1).
4. **Arboretum workbook zeros** would have entered as 0 m trees and 0 cm stems: read as missing (15.5).
5. **Manifest script crash** on repo-held inputs: fixed (15.4).
6. **Overlap figure artefact** (fine bands above the canopy): figure uses the pre-registered bands (15.6).
7. **Kara's live treetops** still read by 02 (sensitivity arm) and 00b: frozen in the repo (identical content).

**Open risks to watch:**
- Arboretum pilot plot: Field Maps 5 (west) vs the poster's "5" (Field Maps 6, east). Settle when the 10/06 walk is placed.
- Arboretum footprints: current layer not on SharePoint; plots 4 and 6 overlap in every file on hand (tree 28.4 "4_6").
- Arboretum GEDI positions: V3 moves shots 1.3–5.0 m from V2, and plot 4's shot exists only in V2. The GEDI arm (07) must
  state which position it uses per shot.
- Arboretum drone flown 2025-04-23, ~18 months before the walks: growth and buckeye leaf state bias drone vs Ouster and
  drone vs field; record leaf state per tree (PREREGISTRATION 11.1).
- Bartleson plot 12 (O8) field records missing; O8 stays sensor-only.
- Height offset ownership: hypsometer model, base sighting and reference height still unknown; pole check not scheduled.
- Our Bartleson port uses Kara's 10/20 settings (window 5 m); her current figures use 4.25 m. Shared crown figures must say
  which segmentation they show.
