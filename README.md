<p align="center"><img src="graphics/banner.png" alt="An Accessible Ground-Reference Envelope for Ecosystem Remote Sensing" width="100%"></p>

**You scanned the QR code on our AGU 2026 poster. Welcome.** This page holds everything that did not fit on the
poster: the full results, the standards we graded against, every script, the data tables, and the extra graphics
that tell the rest of the story. The poster itself: **[poster/AGU2026_poster.pdf](poster/AGU2026_poster.pdf)**.

**Holly Steen¹ · Kara Davis² · Ash Black¹ · Aakash Ahamed²**
¹ Biosphere 2, University of Arizona  ² California Polytechnic State University, San Luis Obispo

---

## The question in one sentence

Satellites such as NASA's **GEDI** map forest height worldwide, but they need trustworthy measurements on the
ground. **Which affordable tools (a phone app, a walked backpack lidar, a drone lidar, a 3-D camera) actually
measure trees well enough to serve as that ground reference, and where do they fail?**

We tested them in three very different places:

| Site | What it is like | Trees |
|---|---|---|
| **Lemon orchard** (Bartleson Ranch, San Luis Obispo) | open rows, uniform ~3 m trees | 119–161 measured trees |
| **Arboretum** (Cal Poly Leaning Pine Arboretum) | dense, mixed, trees up to ~24 m | 46 measured trees, 6 plots |
| **Biosphere 2 rainforest** (Arizona) | closed, layered canopy, small coffee plants | 116 mapped coffee plants (separate study) |

## The tools we compared

| Tool | What it is | Rough cost |
|---|---|---|
| **Ground methods** | hypsometer (laser height) + DBH tape: the reference everything is graded against | low; 2–3 person-hours per plot |
| **Phone app** | Working Trees app on an iPhone with lidar | phone + free app |
| **3-D camera** | Matterport scanner (Biosphere 2 only) | ~$6k + ~$100 per export |
| **Walked lidar** | Ouster OS0-128 on a backpack, 20–40 min per plot | about $10k |
| **Drone lidar** | YellowScan Explorer on an Inspired Flight IF1200 | about $215k |
| **GEDI** | NASA satellite lidar, 25 m footprints | free data |

---

## Key results

The poster shows the seven most important rows. **✓** = meets the field standard, **~** = near it,
**✗** = misses it ([what the standards are](docs/STANDARDS.md)).

| Measurement (tool) | Lemon orchard | Arboretum |
|---|---|---|
| **Finding trees** (drone lidar) | ✓ 99% of 119 | ✗ 57% of 46 |
| **Tree height** (phone app) | ~ +0.44 ± 0.30 m | ✓ +0.32 ± 0.48 m |
| **Tree height** (drone lidar) | ~ +0.50 ± 0.22 m | ~ +0.47 ± 1.58 m |
| **Tree height** (GEDI satellite) | ✗ r = 0.03 with drone | ✗ r = −0.35 with drone |
| **Canopy cover** (backpack vs drone) | ✓ 0.44 vs 0.38 | ✓ 0.57 vs 0.51 |
| **Crown width** (backpack vs drone) | ✗ 21% apart | ✗ 20% apart |
| **Trunk diameter** (backpack lidar) | ✗ +34 cm | ✗ +27 cm |

Heights are tool minus hypsometer, mean ± standard deviation, for trees with their own crown.

**The full map, with every result at every site (including Biosphere 2):**

<p align="center"><img src="graphics/capability_map_full.png" alt="Full capability map" width="85%"></p>

The same table as text: [`00_cross_site/results/cross_site/class_table.md`](00_cross_site/results/cross_site/class_table.md).

---

## How the data were processed

<p align="center"><img src="graphics/pipeline.png" alt="Processing pipeline in seven steps" width="90%"></p>

Every step, every script, in plain words: **[docs/PIPELINE.md](docs/PIPELINE.md)**.

**Languages and software**

| Used for | Language / software |
|---|---|
| All analysis, statistics and figures | **Python 3** with numpy, scipy, matplotlib, tifffile, imagecodecs |
| Poster file | Python with python-pptx; Microsoft PowerPoint |
| Drone ground and canopy-height rasters, tree segmentation | **R** with lidR and terra (Kara Davis's workflow) |
| Turning a backpack walk into a 3-D point cloud (SLAM) | ouster-cli (Ouster's command-line tool) |
| Tree positions and plot maps in the field | ArcGIS Field Maps (iPhone), QGIS |
| Phone tree measurements | Working Trees app |
| Ground checkpoints | Eos Arrow 100 GNSS receiver |
| GEDI satellite data | NASA GEDI Level 2A (version 3), processed in Python |

---

## Additional graphics

Graphics that are key to the story but did not fit on the poster.

### 1. Lidar finds nearly every orchard tree, but only half of the Arboretum's
<img src="graphics/trees_found.png" alt="Share of surveyed trees each lidar found" width="70%">

In open orchard rows every tree stands alone, so both lidars find 98–99% of them. In the Arboretum, small and
clumped trees hide under bigger neighbours: the drone finds 57% and the backpack 48%. **Detection, not
measurement, is the first limit in dense stands.**

### 2. Why some trees "disappear" from above
<img src="graphics/why_some_trees_hide.png" alt="Search circle vs own-crown rule" width="85%">

A drone sees the top of the canopy. Tree 24.1 is 4 m tall, but the highest point above it belongs to a 16.8 m
neighbour, so a simple search circle reports 15 m. Our "own crown" rule only gives a tree a height when it owns
its crown, and otherwise reports it as *not visible from above*.

### 3. Above vs below the canopy
<img src="graphics/above_vs_below_canopy.png" alt="Side views of the drone and walked lidar" width="90%">

The same 2 m-wide strip seen by the drone (from above, green) and the walked backpack (from below, cream). The
drone captures crown tops; the backpack fills in trunks and understory.

### 4. Height error by tool
<img src="graphics/height_error_by_tool.png" alt="Relative height error by tool and site" width="75%">

Relative height error against the hypsometer, with 95% intervals. Everything left of the 10% line meets the field
standard; right of 20% misses it. Note the wide Arboretum intervals: those rest on 19 trees in 4 plots.

### 5. Satellite height vs drone height
<img src="graphics/gedi_vs_drone.png" alt="GEDI RH98 against drone lidar height" width="85%">

GEDI was built for tall forest. In a 3 m orchard its height barely relates to the drone's (r = 0.03), and in the
mixed Arboretum its ~4–5 m position uncertainty means a shot may not sit over the trees it is compared with.

### 6. Why backpack heights run high
<img src="graphics/why_backpack_heights_run_high.png" alt="Stray walked-lidar returns above the canopy" width="85%">

A few stray backpack-lidar points float metres above the real canopy (circled). Taking the single highest point
inflates height; the scripts filter isolated points before measuring.

### 7. Placing each backpack walk on the drone map
<img src="graphics/orchard_walks_on_drone_map.png" alt="All orchard walks placed on the drone canopy" width="90%">

The backpack has no GPS, so each walk is slid and rotated onto the drone canopy until the shapes match (orange
outlines over grey canopy). Plastic buckets surveyed with GNSS (blue +) check the placement independently:
median error 0.28 m.

### 8. Biosphere 2: finding coffee plants in a 3-D scan
<img src="graphics/b2_finding_coffee_plants.png" alt="Coffee plants found in the Matterport scan" width="85%">

In the rainforest, the 3-D camera placed 54 of 116 coffee plants within a quarter-metre of their surveyed spot,
but could not size them (height off by 71%): the stems are hidden by foliage.

### 9. One tree, two lidars
<img src="graphics/hero_tree_slice.png" alt="A 2 m slice through a Canary Island pine" width="45%">

Tree 23.1, a Canary Island pine in the Arboretum: drone points (green) trace the crown, walked-lidar points
(cream) trace the trunk and lower branches. Hypsometer 17.9 m, drone 17.3 m, backpack 17.5 m.

---

## Data and numbers

| Folder | What is in it |
|---|---|
| [`00_cross_site/results/0_setup/`](00_cross_site/results/0_setup/) | **field measurements** for each site (frozen copies: tree positions, hypsometer heights, DBH) |
| [`02_orchard_Bartleson/results/`](02_orchard_Bartleson/results/) | orchard results: walk placements, per-plot and pooled numbers |
| [`03_arboretum/results/`](03_arboretum/results/) | Arboretum results, same layout |
| [`01_rainforest_B2/`](01_rainforest_B2/) | Biosphere 2 scan results and analysis scripts |
| [`00_cross_site/results/cross_site/`](00_cross_site/results/cross_site/) | capability map, cost table, height offsets per tree, cross-checks |
| [`00_cross_site/docs/`](00_cross_site/docs/) | pre-registration (every rule fixed before results), thresholds, dated methods log |

What each file means, and what is not here yet: **[docs/DATA.md](docs/DATA.md)**. Point clouds are tens of GB and
will be added as release files once all data owners agree.

## Run it yourself

```bash
python -m pip install -r 00_cross_site/requirements.txt
cd 00_cross_site/scripts/5_public_repo
python make_repo_graphics.py          # rebuilds every graphic on this page from the result tables
```

Re-running the full analysis needs the point clouds; see [docs/PIPELINE.md](docs/PIPELINE.md#re-running-the-analysis).

---

## Citation and credits

> Steen, H., Davis, K., Black, A., & Ahamed, A. (2026). *An Accessible Ground-Reference Envelope for Ecosystem
> Remote Sensing: What Accessible Scanning Technology Can and Cannot Measure in Rainforest, Orchard, and Arboretum
> Settings.* AGU Fall Meeting 2026. Code and data: https://github.com/steenholly12/accessible-tree-scanning

**AI assistance.** Analysis and figure scripts were written with assistance from Claude Code (Anthropic). All
data, field measurements, decisions and interpretations are the authors' own; every rule and threshold was fixed
in the [pre-registration](00_cross_site/docs/1_plan/PREREGISTRATION.md) before results were seen.

**Acknowledgments.** Tau Schimmels, Jeff Larsen, Justin Beslity, Joost Van Haren and Jason Deleeuw; the Biosphere 2
Rainforest staff and sensor network; the Research Experiences for Undergraduates program, University of Arizona;
the Cal Poly Geospatial Systems Research Lab, Dr. Marc Horney and Michael Alexander (drone flights and data); the
Cal Poly Leaning Pine Arboretum and Tiffany Faulstich; Bartleson Ranch; the Working Trees app team; Jamie O'Kane
(NRES); Lauren Young (CAFES grants); the Savanna Institute, the Agricultural Research Institute and the
McIntire-Stennis Cooperative Forestry Research Program.
