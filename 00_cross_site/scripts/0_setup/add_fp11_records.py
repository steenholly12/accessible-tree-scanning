"""Add Kara's additional Bartleson footprint 11 trees to the frozen field list (s13 2026-11-16; dated addition).

WHY: the frozen list (10/19-10/21) has 10 footprint 11 trees (11.1-11.10). Kara's Field Maps layer
(gis_selected_trees_in_gedi_foot.xlsx, labels 7.01-7.14) holds 14 footprint 11 trees with Arrow positions; five are
not in our list: 11.0, 11.12, 11.13, 11.14, 11.15 (Arrow fix 2026-10-13, hypsometer/tape 2026-11-03, before the
2.7 cutoff). The 9 shared trees match our positions to <= 4 mm and our heights exactly, so the source is the same
survey. Same rules as add_plot12_records.py: Arrow positions only, existing rows never changed, running twice adds
nothing. 11.10 stays (it is in the frozen list from Kara's 10/21 file; it is no longer in her current workbook).
11.12 is a two-stem tree: the workbook GT Dt (0.178 m) is used, as Kara does.

USAGE: py add_fp11_records.py
"""
import csv
import math
import os  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

SRC = sc.KARA_REPO / "data" / "gis_selected_trees_in_gedi_foot.xlsx"
SHEET = "gis_selected_trees_in_gedi_foot"
FOOTPRINT = 11


def main():
    rows = sc.read_xlsx_sheet(SRC, SHEET); c = {k: i for i, k in enumerate(rows[0])}
    g = lambda r, k: r[c[k]] if c[k] < len(r) else ""
    frozen = sc.SETUP_RESULTS / "field_trees_bartleson_frozen.csv"
    have = list(csv.DictReader(open(frozen, encoding="utf-8")))
    fields = list(have[0]); labels = {r["label"] for r in have}
    cx, cy = sc.gedi_centre("bartleson", footprint=FOOTPRINT)
    new = []
    for r in rows[1:]:
        lab = str(g(r, "Tree_Label")).strip()
        if not lab.startswith(f"{FOOTPRINT}.") or lab in labels:
            continue
        lat, lon = float(g(r, "esrignss_latitude")), float(g(r, "esrignss_longitude"))
        x, y = sc.ll2ca5(lat, lon)
        inside = math.hypot(x + sc.ARROW_TO_NAD83_E - cx, y + sc.ARROW_TO_NAD83_N - cy) <= 12.5
        new.append(dict(label=lab, footprint=str(FOOTPRINT), h_field=float(g(r, "GT HEIGHT")),
                        dbh_cm=100 * float(g(r, "GT Dt")), h_drone_seg_20261020="nan", x_as_logged=x, y_as_logged=y,
                        position_source="Field Maps (Arrow), gis_selected_trees_in_gedi_foot.xlsx; measured 2026-11-03 (s13 2026-11-16)",
                        in_gedi_circle=inside))
    if not new:
        print("nothing to add"); return
    with open(frozen, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writerows(new)
    for n in new:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in n.items() if k != "position_source"})
    print(f"added {len(new)} footprint {FOOTPRINT} trees -> {frozen}")


if __name__ == "__main__":
    main()
