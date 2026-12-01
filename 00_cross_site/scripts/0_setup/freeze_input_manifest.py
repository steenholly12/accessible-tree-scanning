"""Record a fingerprint (SHA-256, size, modified time) of every input file at freeze time.

WHY (PREREGISTRATION.md 12.1): most inputs live in a shared, editable SharePoint
library (much of it Kara Davis's working files). If a file changes after the
freeze, results could drift without anyone noticing. Re-run this script before
any confirmatory analysis and diff against the frozen manifest; any changed
input must be logged as a deviation (Section 13).

Output: results/0_setup/input_manifests/input_manifest_<date>.csv
"""
import csv
import datetime as dt
import hashlib
from pathlib import Path

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

INPUTS = [
    sc.KARA_REPO / "outputs" / "Bartleson Tree Segmentation" / "dalponte_0.5m" / "ground_height_comparison.csv",
    sc.KARA_REPO / "outputs" / "Bartleson Tree Segmentation" / "dalponte_0.5m" / "crowns.gpkg",
    sc.KARA_REPO / "outputs" / "Bartleson Tree Segmentation" / "dalponte_0.5m" / "treetops.gpkg",
    sc.KARA_REPO / "data" / "br_ground_trees.csv",
    sc.KARA_REPO / "data" / "clipped_ground_trees_br.csv",          # 11 detection denominator (2026-10-21)
    sc.KARA_REPO / "data" / "Ouster_GPS_coordinates.gpkg",          # 01d bucket survey (2026-10-21)
    sc.FIELD_TREES_FROZEN_CSV,                                      # repo copy of the field list (2026-10-21)
    sc.KARA_REPO / "data" / "BR_Ground_Trees_with_app_measurements.xlsx",
    sc.KARA_REPO / "data" / "WorkingTrees_Arboretum_Data.xlsx",
    sc.KARA_REPO / "outputs" / "Bartleson Tree Segmentation" / "dalponte_0.5m" / "tree_heights.csv",
    sc.SHAREPOINT / "GitHub_Repository" / "Rasters" / "bart_chm_0.25m_clipped.tif",
    sc.SHAREPOINT / "GitHub_Repository" / "Rasters" / "bart_chm_0.5m_clipped.tif",   # added 2026-10-20 (s13)
    sc.SHAREPOINT / "GitHub_Repository" / "Rasters" / "bart_dtm_1.0m.tif",
    sc.SHAREPOINT / "GitHub_Repository" / "Rasters" / "arb_chm_0.25m_clipped.tif",
    sc.SHAREPOINT / "GitHub_Repository" / "selected_footprints.gpkg",
    sc.SHAREPOINT / "GitHub_Repository" / "selected_v3_footprints_10.gpkg",
    sc.SHAREPOINT / "CODE" / "GEDI_VERSION_3_OUPUTS" / "Bartleson" / "bart_v3_gedi_shots_clipped.csv",
    sc.SHAREPOINT / "CODE" / "GEDI_VERSION_3_OUPUTS" / "Arboretum" / "arb_v3_gedi_shots_clipped.csv",
    sc.SHAREPOINT / "Bartleson Ranch" / "Ouster_F1_clipped_georef_pointcloud.las",
    sc.SHAREPOINT / "Arboretum Info" / "Arb Excel Workbooks" / "uav_biomass_outputs" / "field_lidar_tree_matches.csv",
    sc.SHAREPOINT / "Arboretum Info" / "Arb Excel Workbooks" / "height_comparison_within_footprints_04m.xlsx",
    # Arboretum prep (2026-10-22, s13): frozen field list, crosswalk sources, DTM, our drone treetops
    sc.FIELD_TREES_FROZEN_ARB_CSV,
    sc.SITES["bartleson"]["kara_treetops"],                         # repo copy of Kara's 10/21 treetops (2026-10-22)
    sc.SHAREPOINT / "CODE" / "Notebook_Test1_Arb_Output_Files" / "arb_test_1_gedi_shots_clipped.geojson",
    sc.SHAREPOINT / "CODE" / "GEDI_VERSION_3_OUPUTS" / "Arboretum" / "arb_v3_gedi_shots_both_quality.csv",
    sc.SHAREPOINT / "GitHub_Repository" / "Rasters" / "arb_dtm1.tif",
    sc.SITES["arboretum"]["kara_treetops"],
    sc.SETUP_RESULTS / "footprint_crosswalk_arboretum.csv",
]


def sha256(p, chunk=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def rel(p):
    """SharePoint inputs relative to the library root (as in the frozen manifests); repo copies as repo/<path>."""
    p = Path(p)
    try:
        return str(p.relative_to(sc.SHAREPOINT))
    except ValueError:
        return "repo\\" + str(p.resolve().relative_to(sc.PROJECT_ROOT))


def main():
    today = dt.date.today().isoformat()
    out = sc.SETUP_RESULTS / "input_manifests" / f"input_manifest_{today}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in INPUTS:
        if p.exists():
            st = p.stat()
            rows.append(dict(path=rel(p), bytes=st.st_size,
                             modified=dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
                             sha256=sha256(p)))
        else:
            rows.append(dict(path=rel(p), bytes="", modified="", sha256="MISSING"))
        print(rows[-1]["sha256"][:12], rows[-1]["path"])
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("wrote", out)


if __name__ == "__main__":
    main()
