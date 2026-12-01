"""Freeze the Arboretum field-tree list inside this repo, before any Arboretum Ouster result (PREREGISTRATION 12.1).

WHY: at Bartleson the field list was read live from Kara Davis's files and changed under us when she re-ran her
notebook (2026-10-21: 204 -> 120 trees; see freeze_field_trees.py). The Arboretum list comes from her workbook
data/WorkingTrees_Arboretum_Data.xlsx ('Biomass Calcs' sheet, 81 trees), which she also edits. This script copies it
into the repo once, with the workbook's SHA-256, and slo_common.arboretum_field_trees() reads the copy from now on.

COLUMNS: label (species.tree, NOT plot.tree), tree_num, footprint (Field Maps plot; '4_6' kept as recorded), species,
n_stems, lat, lon (as logged), x_as_logged, y_as_logged (EPSG:32610), h_field (hypsometer, m), dbh_cm (multi-stem
equivalent sqrt(sum d^2), PREREGISTRATION 2.3).
CHECK: every column of the frozen copy equals the live workbook read (exactly, for every tree).

OUTPUT: results/0_setup/field_trees_arboretum_frozen.csv (+ .json with the workbook SHA-256 and counts)
USAGE:  py freeze_field_trees_arboretum.py
"""
import collections
import csv
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

OUT = sc.FIELD_TREES_FROZEN_ARB_CSV
COLS = ["label", "tree_num", "footprint", "species", "n_stems", "lat", "lon", "x_as_logged", "y_as_logged", "h_field", "dbh_cm"]


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        a, b = float(a), float(b)
        return (math.isnan(a) and math.isnan(b)) or abs(a - b) < 1e-9
    return str(a) == str(b)


def main():
    live = sc.arboretum_field_trees("as_logged", source="kara_live")
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
        for t in live:
            w.writerow({k: (repr(t[k]) if isinstance(t[k], float) else t[k]) for k in COLS})
    frozen = sc.arboretum_field_trees("as_logged", source="frozen")
    bad = [(t["label"], k) for t, u in zip(live, frozen) for k in COLS if not same(t[k], u[k])]
    assert len(live) == len(frozen) and not bad, f"frozen copy differs from the workbook: {bad[:10]}"
    sha = hashlib.sha256(open(sc.ARB_WORKBOOK, "rb").read()).hexdigest()
    fin = lambda k: sum(math.isfinite(t[k]) for t in live)
    meta = dict(source=str(sc.ARB_WORKBOOK.name), sheet="Biomass Calcs", workbook_sha256=sha, n_trees=len(live),
                by_footprint=dict(sorted(collections.Counter(t["footprint"] for t in live).items(), key=lambda kv: sc.fp_key(kv[0]))),
                n_with_position=fin("x_as_logged"), n_with_height=fin("h_field"), n_with_dbh=fin("dbh_cm"),
                n_multistem=sum(t["n_stems"] > 1 for t in live), check="all columns equal the live workbook read")
    OUT.with_suffix(".json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1)); print("wrote", OUT)


if __name__ == "__main__":
    main()
