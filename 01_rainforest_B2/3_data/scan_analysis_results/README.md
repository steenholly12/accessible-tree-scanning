# Scan analysis — result tables

These are the small result files produced by the whole-biome scan analysis
pipeline. They are the direct source of the scan-derived numbers on the poster.
The full pipeline (scripts, intermediate point clouds, ~11 GB) lives at
`<B2_SCAN_DATA>/coffee_se/` on the Biosphere 2 workstation; the large point
clouds live at `<B2_SCAN_DATA>/rainforest_full.copc` (~50.8 GB) and
`<B2_SCAN_DATA>/rainforest_proxy_45M.bin` (~1.08 GB). Only the small result tables
are copied here (the transfer guide and full methods document are in the
Biosphere 2 project archive, not in this repository).

## What each file is, and which result it backs

| File | Backs | Key numbers |
|---|---|---|
| `structural_complexity.json` | Plot-scale 3-D structure (poster structure figure) | foliage-height diversity 3.011, vertical complexity index 0.935, canopy rugosity 4.560 m, rumple 1.490, mean canopy height 15.56 m |
| `tree_matches_classified.csv` | Plant identification / detection (poster identification figure) | 116 mapped plants; 54 confident, 13 ambiguous, 49 not recovered; mean offset 0.25 m, max 0.36 m |
| `scan_vs_field.csv` | Scan-vs-field comparison for matched plants | positional agreement input |
| `stem_track_results.csv` | Stem diameter result (envelope: "future work") | scan foliage-extent vs field diameter at 15 cm, correlation r = −0.37, n = 8 |
| `scan_vs_field.csv` | Height result (envelope: "marginal") | scan vs field height, mean absolute error 0.885 m, r = −0.515, n = 12 |
| `step2_matched_height.csv` | Stem-diameter matching intermediate (cm) | field vs scan stem diameter at 10/130 cm; **not** the height result (corrected 2026-10-19) |
| `crown_light.csv` | Crown / light pairing input | per-plant crown-vs-light values |
| `tree_accessibility_ranking.csv` | Which plants the scan reaches best | accessibility ranking |
| `base_reference.csv`, `registration_final.npz` | Scan-to-survey registration (the south-east-origin display axes on the spatial figures) | rotation ≈ −2.1°, translation [14.296, −23.960], reflection −1.0 |
| `tree_matches.csv`, `routed_results.csv` | Pipeline intermediates feeding `tree_matches_classified.csv` | — |
| `understory.json`, `stemband.json`, `ground_norm.json` | Pipeline parameters (understory band, stem band, ground normal) | — |

The full method behind each number is in the Biosphere 2 project's methods and provenance document (project
archive, not in this repository); how these tables feed the poster is in
[`docs/RESULTS_TRACE.md`](../../../docs/RESULTS_TRACE.md#biosphere-2-box).
