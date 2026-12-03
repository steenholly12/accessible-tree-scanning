# Standards used for the capability map

[← back to the main page](../README.md)

Each result is graded against a pass line that was fixed **before** the results were seen
([pre-registration](../00_cross_site/docs/1_plan/PREREGISTRATION.md); full detail and sources in
[`ERROR_THRESHOLDS.md`](../00_cross_site/docs/1_plan/ERROR_THRESHOLDS.md)). Published standards were used where
they exist; otherwise standard field practice and the receiver / tree-spacing limits.

| Measurement | ✓ meets | ~ near | ✕ misses | Based on |
|---|---|---|---|---|
| Height vs hypsometer | ≤ 10% relative RMSE | 10–20% | > 20% | USDA Forest Service field tolerance (FSVeg Common Stand Exam, Appendix L) |
| Position of a backpack walk | ≤ 0.60 m | ≤ ½ crown radius | beyond | GNSS receiver specification (Eos Arrow 100); tree spacing |
| Finding trees | ≥ 90% found | 70–90% | < 70% | Hadas et al. 2018; Eysn et al. 2015 |
| Trunk diameter vs tape | ≤ 2 cm RMSE | 2–4 cm | > 4 cm | Liang et al. 2018; Bauwens et al. 2016 |
| Crown width, crown volume (backpack vs drone) | ≤ 10% and CCC ≥ 0.95 | ≤ 22% and CCC ≥ 0.90 | beyond | McBride 2005 |
| Canopy cover (backpack vs drone) | difference ≤ 0.10 | ≤ 0.20 | > 0.20 | project 10% rule |
| GEDI height vs drone | same rule as height | | | |
| Near-ground structure (backpack vs drone) | descriptive, no pass line | | | |

Rows marked **†** on the poster (canopy cover, crown width, GEDI height vs drone) compare two instruments with each other. Meeting those pass lines shows the instruments agree; it does not show that either one is accurate against an independent field measurement.

**Terms.** *Relative RMSE*: the typical error as a share of the average tree height. *CCC* (Lin's concordance
correlation coefficient): how closely two sets of numbers fall on the 1:1 line (1 = identical). A grade marked
*(uncertain)* in the [full table](../00_cross_site/results/cross_site/class_table.md) means its 95% interval
crosses a pass line.

### References
Bauwens et al. 2016, *Forests* 7:127 · Eysn et al. 2015, *Forests* 6:1721 · Hadas et al. 2018, *ISPRS Arch.*
XLII-2:407 · Liang et al. 2018, *ISPRS J.* 144:137 · Lin 1989, *Biometrics* 45:255 · McBride 2005, NIWA report
HAM2005-062 · USDA Forest Service, FSVeg Common Stand Exam, Appendix L · Eos Positioning, Arrow 100 specifications.
