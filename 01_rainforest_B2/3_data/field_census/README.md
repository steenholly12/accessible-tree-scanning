# Field census

Hand-collected field records used as the reference truth the scan is compared
against.

| File | What it is |
|---|---|
| `Book(Sheet1).csv` | The mapped coffee census (plant identifiers and survey positions) — the 116 mapped plants the scan detection is scored against. |
| `DBH&Height 2025(Sheet1) (4).csv` | Field diameter (at breast height / 15 cm) and total height per plant — the reference truth for the stem-diameter and height results, and the inputs the Segura et al. (2006) biomass reference would need. |

These are the "reference truth" columns in the poster's operating-envelope table.
Scan-vs-field comparisons live in `../scan_analysis_results/`.
