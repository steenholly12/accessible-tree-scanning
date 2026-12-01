"""Add the recovered Bartleson plot 12 field records to the frozen field list (s13 2026-11-10; dated addition).

WHY: plot 12's original app measurements were lost; Kara re-measured 12.1-12.11 on 2026-10-31 to 11-03 (before the
2.7 cutoff, after the 10/19 field-list freeze). Positions must be Arrow, like every other Bartleson tree, so only the
trees with a Field Maps (Arrow) position are added: Kara's gis_selected_trees_in_gedi_foot.xlsx, Field Maps labels
8.01-8.08 = trees 12.1-12.6, 12.8, 12.9. 12.7, 12.10, 12.11 have only a phone position and are left out.
Existing rows are never changed; running twice adds nothing.

USAGE: py add_plot12_records.py
"""
import csv
import math
import os  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

SRC = sc.KARA_REPO / "data" / "gis_selected_trees_in_gedi_foot.xlsx"
SHEET = "gis_selected_trees_in_gedi_foot"
GEDI_LABEL = 8                      # walk O8's GEDI circle (inventory); plot 12 lies in it


def main():
    rows = sc.read_xlsx_sheet(SRC, SHEET); c = {k: i for i, k in enumerate(rows[0])}
    g = lambda r, k: r[c[k]] if c[k] < len(r) else ""
    frozen = sc.FIELD_TREES_FROZEN_CSV if hasattr(sc, "FIELD_TREES_FROZEN_CSV") else \
        sc.SETUP_RESULTS / "field_trees_bartleson_frozen.csv"
    have = list(csv.DictReader(open(frozen, encoding="utf-8")))
    fields = list(have[0]); labels = {r["label"] for r in have}
    cx, cy = sc.gedi_centre("bartleson", label=GEDI_LABEL)
    new = []
    for r in rows[1:]:
        lab = str(g(r, "Tree_Label")).strip()
        if not lab.startswith("12.") or lab in labels:
            continue
        lat, lon = float(g(r, "esrignss_latitude")), float(g(r, "esrignss_longitude"))
        x, y = sc.ll2ca5(lat, lon)
        inside = math.hypot(x + sc.ARROW_TO_NAD83_E - cx, y + sc.ARROW_TO_NAD83_N - cy) <= 12.5
        new.append(dict(label=lab, footprint="12", h_field=float(g(r, "GT HEIGHT")), dbh_cm=100 * float(g(r, "GT Dt")),
                        h_drone_seg_20261020="nan", x_as_logged=x, y_as_logged=y,
                        position_source="Field Maps (Arrow), gis_selected_trees_in_gedi_foot.xlsx; re-measured 2026-10-31..11-03 (s13 2026-11-10)",
                        in_gedi_circle=inside))
    if not new:
        print("nothing to add"); return
    with open(frozen, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writerows(new)
    for n in new:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in n.items() if k != "position_source"})
    print(f"added {len(new)} plot 12 trees -> {frozen}")


if __name__ == "__main__":
    main()
