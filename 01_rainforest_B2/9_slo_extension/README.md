# 9_slo_extension — B2 in the cross-site capability map

`b2_summary.json` holds the Biosphere 2 cells of the SLO-extension capability map. It is recomputed from the
fixed B2 result tables in `../3_data/` (no new capture; PREREGISTRATION 10) by
`../../00_cross_site/scripts/2_analysis/b2_summary.py`, and every number is checked against its published value
(`checks` in the JSON). The map itself is in `../../00_cross_site/results/cross_site/`.

Rerun: `cd ../../00_cross_site/scripts/2_analysis && py b2_summary.py`, then `cd ../4_deliverables && py class_table.py`.
