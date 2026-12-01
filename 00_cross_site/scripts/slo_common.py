"""Shared helpers for the SLO extension analysis (Arboretum, Bartleson, B2).

Everything here is deliberately dependency-light (numpy, tifffile, imagecodecs)
so the scripts run on a plain Windows Python install without GDAL/PDAL.

Coordinate systems used by the project
--------------------------------------
* Field points (ArcGIS Field Maps exports): WGS84 lat/lon (EPSG:4326).
* Drone (YellowScan) rasters from Kara Davis's lidR workflow:
  NAD83(2011) / California zone 5, metres (EPSG:6423).
* Ouster clips georeferenced in QGIS: WGS84 / UTM zone 10N (EPSG:32610),
  horizontal only - Z is still the local SLAM frame.

Projection maths below are the standard closed-form Transverse Mercator and
Lambert Conformal Conic (2SP) equations (Snyder 1987, USGS Prof. Paper 1395).
The projections themselves apply no datum shift. That matters for Arrow 100 positions
(SBAS, ~ITRF2020 at the current epoch), which sit ~2.1 m from the NAD83(2011) drone data at
Bartleson. bartleson_field_trees() corrects them with the OPUS-derived shift below
(PREREGISTRATION.md s13, 2026-10-20). Ouster walks are placed directly on the drone (01b),
so they need no datum shift.
Validation: ll2ca5() reproduces the gt_x / gt_y columns written by Kara's
lidR pipeline to < 1 cm (checked on tree 1.1, 2026-10-19).
"""
from __future__ import annotations

import csv
import json
import math
import os
import struct
from pathlib import Path

import numpy as np
import tifffile

# Root of the synced SharePoint library. Override with the SLO_SHAREPOINT env var.
SHAREPOINT = Path(os.environ.get(
    "SLO_SHAREPOINT",
    str(Path(__file__).resolve().parents[2] / "external_data" / "shared_library")))
KARA_REPO = SHAREPOINT / "GitHub_Repository" / "Biomass_Monitoring_Research"

# Project folders (README.md, "Folder layout"). Every script reads/writes through these.
# Shared pipeline + cross-site results live in BiosphereProj_Steen/00_cross_site; each site's results
# live in that site's own folder (reorganized 2026-10-22; previously HS_pt.2/09_SLO_EXTENSION/results/<site>).
SLO_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SLO_ROOT.parent
RESULTS = SLO_ROOT / "results"
SETUP_RESULTS = RESULTS / "0_setup"
CROSSWALK_CSV = SETUP_RESULTS / "footprint_crosswalk.csv"
SITE_RESULTS = {
    "bartleson": PROJECT_ROOT / "02_orchard_Bartleson" / "results",
    "arboretum": PROJECT_ROOT / "03_arboretum" / "results",
}
B2_DATA = PROJECT_ROOT / "01_rainforest_B2" / "3_data"          # B2 result tables (fixed, PREREGISTRATION 10)
B2_RESULTS = PROJECT_ROOT / "01_rainforest_B2" / "9_slo_extension"  # B2 cells of the capability map (b2_summary.py)
BART = SITE_RESULTS["bartleson"]
BART_GEO = BART / "1_georeferencing"            # walk placements, inventory, structure list
BART_WALKS = BART_GEO / "walks"                 # one folder per Ouster walk: O01_fp09, ...
BART_ANALYSIS = BART / "2_analysis"             # all_trees/, footprints/fpNN/, pooled/
BART_PILOTS = BART / "pilots"
OUSTER_INVENTORY_CSV = BART_GEO / "ouster_inventory.csv"
FIELD_TREES_FROZEN_CSV = SETUP_RESULTS / "field_trees_bartleson_frozen.csv"
FIELD_TREES_FROZEN_ARB_CSV = SETUP_RESULTS / "field_trees_arboretum_frozen.csv"   # 2026-10-22

# ---------------------------------------------------------------- sites
# Everything that differs between sites lives here, so the same scripts run on every site with --site.
# Values are the frozen PREREGISTRATION rules (2.2 match cap, 3 placement ceiling, 4.1 extraction radius,
# 6 crown pairing and primary width). An entry set to TBD is a decision still to be made and logged in
# PREREGISTRATION s13 BEFORE that site is run; site_value() refuses to run on it (METHODS 7.1).
TBD = None
RASTERS = SHAREPOINT / "GitHub_Repository" / "Rasters"
GEDI_DIR = SHAREPOINT / "CODE" / "GEDI_VERSION_3_OUPUTS"   # per-site subfolders since Kara reorganized it 2026-10-30 (files byte-identical to the 10/22 manifest)
_GSL = Path(os.environ.get("SLO_DRONE_DATA", Path(__file__).resolve().parents[2] / "external_data" / "drone"))
OUSTER_DATA = Path(os.environ.get("SLO_OUSTER_DATA", Path(__file__).resolve().parents[2] / "external_data" / "ouster"))
SITES = {
    "bartleson": dict(
        label="Bartleson", crs="EPSG:6423", chm_025=RASTERS / "bart_chm_0.25m_clipped.tif", chm_050=RASTERS / "bart_chm_0.5m_clipped.tif",
        dtm=RASTERS / "bart_dtm_1.0m.tif",
        # Repo copy of Kara's tree_heights.csv as of her 2026-10-21 rerun (sha a9f8a295; read live until 2026-10-22, s13).
        # 02 (segmented-drone sensitivity arm) and 00b read it; 04's port check knows the 10/20 version it was validated on.
        kara_treetops=SETUP_RESULTS / "kara_treetops_bartleson_frozen_2026-10-21.csv",
        kara_treetops_is_port=False,
        # Segmentation used by the 04 port at Bartleson (Kara's notebook settings when the port was validated,
        # PREREGISTRATION 6; her 10/21 notebook now uses ws 4.25 / hmin 1.5 / th_tree 1.5 - not adopted, frozen).
        seg=dict(smooth_k=3, ws=5.0, hmin=2.0, th_tree=2.0, th_seed=0.45, th_cr=0.55, max_cr=10.0),
        drone_las=_GSL / "Bartleson Ranch" / "2026-08-29 Bartleson 4A 4B" / "exports" / "2026-08-29-Bartleson-4A4B.las",
        drone_clips=_GSL / "Bartleson Ranch" / "2026-08-29 Bartleson 4A 4B" / "exports" / "footprint_clips",
        drone_clip_name="drone_20260829_fp{fp:02d}_r25m.las", drone_date="2026-08-29",
        ouster_raw=OUSTER_DATA / "Bartleson" / "Raw_Bartleson_Files_10_13_2026",
        gedi_selected=SHAREPOINT / "GitHub_Repository" / "selected_v3_footprints_10.gpkg",   # GEDI labels 1-10
        gedi_v2=SHAREPOINT / "GitHub_Repository" / "selected_footprints.gpkg",                 # V2 shots (fp 1-2)
        crosswalk=SETUP_RESULTS / "footprint_crosswalk.csv",
        gedi_shots=GEDI_DIR / "Bartleson" / "bart_v3_gedi_shots_clipped.csv",
        gedi_shots_all=GEDI_DIR / "Bartleson" / "full_bart_v3_gedi_shots_both_quality.csv",
        match_cap_m=4.0, height_radius_m=1.5, reg_marginal_m=1.10, crown_pair_max_m=1.10,
        median_crown_diam_m=4.37, crown_primary="across_row_width", pilot_footprints=("9",),
        field_height_source="hypsometer (Bartleson SOP)", dbh_height_m=0.10,
        arrow_to_nad83_m=(1.982, -0.803),      # G2: NAD83(2011) - ITRF2020 from the 40 Bartleson OPUS solutions
        # tree definition (00b, PREREGISTRATION s13): lemon canopy top, and field evidence per confirmed structure
        structure_canopy_top_m=4.5,
        bucket_gpkg="Ouster_GPS_coordinates.gpkg",   # 01d: Arrow bucket GCPs per walk (Kara data/, 10/13)
        ouster_hmax_m=8.0,                     # Ouster noise ceiling (01b placement + saved heights, 08); lemons <= ~5 m
        structure_confirmed={"2028": "Field record 'Wind turbine height test' (2026-09-22: '13.7 m to top of plane, "
                                     "11 m to top of tower'); author confirmed the windmill is in footprint 8 (2026-10-20)"}),
    "arboretum": dict(
        label="Arboretum", crs="EPSG:32610", chm_025=RASTERS / "arb_chm_0.25m_clipped.tif",
        chm_050=None,        # no 0.5 m file: chm_050_raster() aggregates chm_025 by cell maximum (s13, 2026-10-22)
        dtm=RASTERS / "arb_dtm1.tif",
        # No Kara Dalponte run exists here. Drone treetops/crowns are made by our 04 port with setting C below
        # (0_setup/arboretum_drone_treetops.py), in Kara's tree_heights.csv format (s13, 2026-10-22).
        kara_treetops=SITE_RESULTS["arboretum"] / "0_prep" / "drone_treetops_C.csv", kara_treetops_is_port=True,
        # Segmentation (s13, 2026-10-22, author choice "C"): Kara's current window 4.25 m and our 10 m crown cap
        # scaled by the median-crown ratio 6.73 / 4.37 = 1.54; chosen on the drone CHM alone
        # (0_setup/arboretum_segmentation_check.py), before any Arboretum Ouster result.
        seg=dict(smooth_k=3, ws=6.55, hmin=2.0, th_tree=2.0, th_seed=0.45, th_cr=0.55, max_cr=15.4),
        drone_las=SHAREPOINT / "CODE" / "25-04-23_Arboretum.las", drone_clips=_GSL / "Arboretum Project" / "footprint_clips",
        drone_clip_name="drone_20250423_fp{fp:02d}_r25m.las", drone_date="2025-04-23",
        ouster_raw=OUSTER_DATA / "Arboretum" / "Raw_Arb_Files_10_27_2026",   # the 10/27 walks (s13 2026-10-30)
        # Not applicable (s13 2026-11-09): only used to centre a walk with no field plot (Bartleson O8); every Arboretum
        # walk has one, and its centre comes from the crosswalk + gedi_shots / gedi_v2.
        gedi_selected="not applicable: every Arboretum walk has a field plot (s13 2026-11-09)",
        # V2 shots of Kara's first Arboretum GEDI run: the positions the six field plots were laid out on (plot 4's
        # 2025-04-04 shot is not in the V3 files). Used only as the V2 fallback of the crosswalk rule (2.4), as at Bartleson.
        gedi_v2=SHAREPOINT / "CODE" / "Notebook_Test1_Arb_Output_Files" / "arb_test_1_gedi_shots_clipped.geojson",
        crosswalk=SETUP_RESULTS / "footprint_crosswalk_arboretum.csv",     # build with 00_footprint_crosswalk --site
        gedi_shots=GEDI_DIR / "Arboretum" / "arb_v3_gedi_shots_clipped.csv", gedi_shots_all=GEDI_DIR / "Arboretum" / "arb_v3_gedi_shots_both_quality.csv",
        match_cap_m=5.0, height_radius_m=2.24,   # 4.1 rule, 1/3 of the 6.73 m median crown (s13 2026-10-22; 1.5 m = sensitivity)
        reg_marginal_m=1.68, crown_pair_max_m=1.68, median_crown_diam_m=6.73,
        crown_primary="equivalent_area_diameter", pilot_footprints=("5",),  # first footprint walked (author, 2026-10-20)
        field_height_source="hypsometer (Arboretum SOP)", dbh_height_m=1.30,
        # G2: the Arboretum drone products are EPSG:32610 and already share the Arrow's frame. Field -> drone treetop
        # offset measured 2026-10-20: median 0.36 E, -0.41 N (n = 47 trees >= 5 m), no ~2 m datum shift -> none applied.
        arrow_to_nad83_m=(0.0, 0.0),
        # Pole rule (s13 2026-11-09): removal needs field confirmation and none is known in plots 1-6, so nothing is
        # removed; candidates are only flagged above the 36 m Ouster ceiling. The deck, patio and sign next to the plots
        # are low and outside the circles (author): not poles, logged as known non-tree objects for near-ground results.
        structure_canopy_top_m=36.0,
        # Plot 4 dropped (author, s13 2026-11-10): the northern circle overlapping plot 6, laid out on the disregarded
        # V2 GEDI shot; five plots remain (1, 2, 3, 5, 6). Tree 28.4 ("4_6") goes with it.
        excluded_footprints=("4", "4_6"),
        bucket_gpkg=None,                      # 01d: Arboretum buckets exist in Field Maps (larger, on the path); set once exported
        # Ouster noise ceiling: 1.5 x the tallest drone CHM cell within 25 m of any plot (24.0 m, plot 2; field max
        # 23.7 m, same palm), the Bartleson 8 m / ~5 m headroom idea; set from the drone alone (s13 2026-10-30)
        ouster_hmax_m=36.0,
        # 08 overlap bands: the Bartleson doubling continued to the Ouster ceiling (s13 2026-11-09)
        overlap_bands=[(0.1, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 16.0), (16.0, 36.0)],
        structure_confirmed={}),
}
SITE_NAMES = tuple(SITES)


def add_site_arg(ap):
    ap.add_argument("--site", choices=SITE_NAMES, default="bartleson", help="site configuration (slo_common.SITES)")


def site_value(site, key):
    """A site setting; stops with a clear message if it is still TBD (decide + log in s13 first)."""
    v = SITES[site][key]
    if v is TBD:
        raise SystemExit(f"{site}: '{key}' is not decided yet. Decide it, log it in PREREGISTRATION s13, "
                         f"then set it in slo_common.SITES (METHODS 7.1 checklist).")
    return v


def sha256_file(path, chunk=1 << 20):
    """SHA-256 of a file (as in freeze_input_manifest), to tell whether an upstream input still matches a frozen one."""
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def chm_050_raster(site):
    """The site's 0.5 m drone CHM (the segmentation grid): the file if the site has one, else the 0.25 m CHM
    aggregated by cell maximum (Arboretum; s13 2026-10-22)."""
    p = SITES[site]["chm_050"]
    return Raster(p) if p else Raster(site_value(site, "chm_025")).aggregate_max(2)


def site_dirs(site):
    """Result folders for a site (README 'Folder layout'), created on use by the scripts."""
    root = SITE_RESULTS[site]
    return dict(root=root, geo=root / "1_georeferencing", walks=root / "1_georeferencing" / "walks",
                analysis=root / "2_analysis", pooled=root / "2_analysis" / "pooled", pilots=root / "pilots",
                logs=root / "logs", inventory=root / "1_georeferencing" / "ouster_inventory.csv",
                structures=root / "1_georeferencing" / "non_tree_structures.csv")


def gedi_centre(site, footprint=None, label=None):
    """GEDI shot position (site drone frame) of a field footprint (via the site crosswalk) or of a GEDI label.

    V3 shots come from the site's clipped shot table by shot number. A V2 footprint (Bartleson 1-2) is the V2
    shot nearest the footprint's tree centroid, the same rule that built the crosswalk (PREREGISTRATION 2.4).
    """
    import sqlite3
    if label is not None:
        con = sqlite3.connect(f"file:{site_value(site, 'gedi_selected')}?mode=ro", uri=True)
        lat, lon = con.execute("select lat, lon from selected_v3_footprints_10 where Label = ?", (int(label),)).fetchone()
        return tuple(float(v) for v in project(site, lat, lon))
    with open(site_value(site, "crosswalk")) as f:
        row = next(r for r in csv.DictReader(f) if r["field_footprint"] == str(footprint))
    if row["gedi_version"] == "V3":
        with open(site_value(site, "gedi_shots"), encoding="utf-8-sig") as f:
            s = next(r for r in csv.DictReader(f) if r["shot_number"] == row["gedi_shot_or_granule"])
        return tuple(float(v) for v in project(site, float(s["lat"]), float(s["lon"])))
    v2 = Path(site_value(site, "gedi_v2"))
    if v2.suffix == ".geojson":           # Arboretum V2 shots (plot 4): GeoJSON, CRS84 lon/lat
        pts = np.array([f["geometry"]["coordinates"][::-1] for f in json.loads(v2.read_text())["features"]], float)
    else:
        con = sqlite3.connect(f"file:{v2}?mode=ro", uri=True)
        pts = np.array(con.execute("select lat, lon from FindExistingLocationsOutput").fetchall(), float)
    gx, gy = project(site, pts[:, 0], pts[:, 1])
    i = int(np.argmin(np.hypot(gx - float(row["centroid_x_epsg6423"]), gy - float(row["centroid_y_epsg6423"]))))
    return float(gx[i]), float(gy[i])


def project(site, lat, lon):
    """Lat/lon -> the site's drone frame (SITES crs): EPSG:6423 (Bartleson) or EPSG:32610 (Arboretum)."""
    crs = SITES[site]["crs"]
    if crs == "EPSG:6423":
        return ll2ca5(lat, lon)
    if crs == "EPSG:32610":
        return ll2utm(lat, lon, 10)
    raise ValueError(f"no projection for {crs}")


def fp_key(fp):
    """Sort key for footprint names: numbers in numeric order, then anything else (e.g. Arboretum '4_6')."""
    fp = str(fp)
    return (0, int(fp), "") if fp.isdigit() else (1, 0, fp)


def fp_dir_name(fp):
    """Result folder name of a footprint: fp03, fp10, ... (non-numeric names kept as given, e.g. fp4_6)."""
    fp = str(fp)
    return f"fp{int(fp):02d}" if fp.isdigit() else f"fp{fp}"


def fp_of_dir(d):
    """Inverse of fp_dir_name: fp03 -> '3', fp4_6 -> '4_6'."""
    n = Path(d).name
    n = n[2:] if n.startswith("fp") else n
    return str(int(n)) if n.isdigit() else n


def drone_clip(site, footprint):
    return site_value(site, "drone_clips") / site_value(site, "drone_clip_name").format(fp=int(footprint))


# Labels in the Bartleson field layer that are tests/markers, not trees.
# Frozen in PREREGISTRATION.md section 2 - do not edit without a deviation note.
NON_TREE_LABELS = {"OUS1 F6", "Wind turbine height test", "Tall eucalyptus test"}

# ---------------------------------------------------------------- projections
_A = 6378137.0                      # WGS84 / GRS80 semi-major axis (m)
_F_WGS84 = 1 / 298.257223563
_F_GRS80 = 1 / 298.257222101


def ll2utm(lat, lon, zone: int = 10):
    """WGS84 lat/lon (deg) -> UTM easting/northing (m), northern hemisphere."""
    e2 = _F_WGS84 * (2 - _F_WGS84); ep2 = e2 / (1 - e2); k0 = 0.9996
    lat = np.radians(lat); lon = np.radians(lon); lon0 = np.radians(-183 + 6 * zone)
    N = _A / np.sqrt(1 - e2 * np.sin(lat) ** 2); T = np.tan(lat) ** 2
    C = ep2 * np.cos(lat) ** 2; A = np.cos(lat) * (lon - lon0)
    M = _A * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * lat
              - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * np.sin(2 * lat)
              + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * np.sin(4 * lat)
              - (35 * e2 ** 3 / 3072) * np.sin(6 * lat))
    x = k0 * N * (A + (1 - T + C) * A ** 3 / 6
                  + (5 - 18 * T + T ** 2 + 72 * C - 58 * ep2) * A ** 5 / 120) + 500000
    y = k0 * (M + N * np.tan(lat) * (A ** 2 / 2 + (5 - T + 9 * C + 4 * C ** 2) * A ** 4 / 24
                                     + (61 - 58 * T + T ** 2 + 600 * C - 330 * ep2) * A ** 6 / 720))
    return x, y


def utm2ll(x, y, zone: int = 10):
    """UTM easting/northing (m) -> WGS84 lat/lon (deg), northern hemisphere."""
    e2 = _F_WGS84 * (2 - _F_WGS84); ep2 = e2 / (1 - e2); k0 = 0.9996
    x = np.asarray(x, float) - 500000; M = np.asarray(y, float) / k0
    mu = M / (_A * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - np.sqrt(1 - e2)) / (1 + np.sqrt(1 - e2))
    p = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * np.sin(2 * mu)
         + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * np.sin(4 * mu)
         + (151 * e1 ** 3 / 96) * np.sin(6 * mu) + (1097 * e1 ** 4 / 512) * np.sin(8 * mu))
    N = _A / np.sqrt(1 - e2 * np.sin(p) ** 2); T = np.tan(p) ** 2; C = ep2 * np.cos(p) ** 2
    R = _A * (1 - e2) / (1 - e2 * np.sin(p) ** 2) ** 1.5; D = x / (N * k0)
    lat = p - (N * np.tan(p) / R) * (D ** 2 / 2 - (5 + 3 * T + 10 * C - 4 * C ** 2 - 9 * ep2) * D ** 4 / 24
                                     + (61 + 90 * T + 298 * C + 45 * T ** 2 - 252 * ep2 - 3 * C ** 2) * D ** 6 / 720)
    lon = (D - (1 + 2 * T + C) * D ** 3 / 6
           + (5 - 2 * C + 28 * T - 3 * C ** 2 + 8 * ep2 + 24 * T ** 2) * D ** 5 / 120) / np.cos(p)
    return np.degrees(lat), -183 + 6 * zone + np.degrees(lon)


def ll2ca5(lat, lon):
    """Lat/lon (deg) -> NAD83 California zone 5 (EPSG:6423) easting/northing (m)."""
    e = math.sqrt(_F_GRS80 * (2 - _F_GRS80))
    p1, p2, p0, l0 = np.radians([34 + 1 / 30, 35 + 28 / 60, 33.5, -118.0])
    FE, FN = 2_000_000.0, 500_000.0
    m = lambda p: np.cos(p) / np.sqrt(1 - e ** 2 * np.sin(p) ** 2)
    t = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - e * np.sin(p)) / (1 + e * np.sin(p))) ** (e / 2)
    n = (np.log(m(p1)) - np.log(m(p2))) / (np.log(t(p1)) - np.log(t(p2)))
    F = m(p1) / (n * t(p1) ** n); r0 = _A * F * t(p0) ** n
    lat = np.radians(lat); lon = np.radians(lon); r = _A * F * t(lat) ** n; th = n * (lon - l0)
    return FE + r * np.sin(th), FN + r0 - r * np.cos(th)


def utm10_to_ca5(x, y):
    """UTM 10N -> CA zone 5 via a local affine fit (max residual < 1 mm near Bartleson)."""
    gx, gy = np.meshgrid(np.linspace(724300, 725100, 5), np.linspace(3884900, 3885700, 5))
    gx, gy = gx.ravel(), gy.ravel()
    X, Y = ll2ca5(*utm2ll(gx, gy))
    A = np.c_[gx, gy, np.ones_like(gx)]
    cx = np.linalg.lstsq(A, X, rcond=None)[0]; cy = np.linalg.lstsq(A, Y, rcond=None)[0]
    x = np.asarray(x, float); y = np.asarray(y, float)
    return cx[0] * x + cx[1] * y + cx[2], cy[0] * x + cy[1] * y + cy[2]


# ---------------------------------------------------------------- file readers
def read_las_xyz(path) -> np.ndarray:
    """Read XYZ (m) from an uncompressed LAS 1.2-1.4 file (any point format)."""
    with open(path, "rb") as f:
        h = f.read(375)
    if h[:4] != b"LASF":
        raise ValueError(f"{path} is not a LAS file (LAZ must be decompressed first)")
    offset, = struct.unpack("<I", h[96:100]); reclen, = struct.unpack("<H", h[105:107])
    npts = struct.unpack("<Q", h[247:255])[0] if h[25] >= 4 else struct.unpack("<I", h[107:111])[0]
    scale = np.array(struct.unpack("<3d", h[131:155])); off = np.array(struct.unpack("<3d", h[155:179]))
    raw = np.memmap(path, dtype=np.uint8, mode="r", offset=offset, shape=(npts, reclen))
    return raw[:, :12].copy().view("<i4").reshape(-1, 3) * scale + off


class Raster:
    """Single-band north-up GeoTIFF: array + pixel geometry (no CRS reprojection)."""

    def __init__(self, path):
        with tifffile.TiffFile(path) as t:
            pg = t.pages[0]
            self.a = pg.asarray().astype(float)
            tags = {k.name: k.value for k in pg.tags.values()}
        sx, sy = tags["ModelPixelScaleTag"][:2]; tp = tags["ModelTiepointTag"]
        self.x0 = tp[3] - tp[0] * sx; self.y0 = tp[4] + tp[1] * sy; self.dx, self.dy = sx, sy
        nod = tags.get("GDAL_NODATA")
        if nod is not None:
            self.a[self.a == float(str(nod).strip("\x00"))] = np.nan
        self.geokeys = tags.get("GeoKeyDirectoryTag")

    @classmethod
    def from_array(cls, a, x0, y0, dx, dy, geokeys=None):
        r = cls.__new__(cls); r.a, r.x0, r.y0, r.dx, r.dy, r.geokeys = a, x0, y0, dx, dy, geokeys
        return r

    def aggregate_max(self, f=2):
        """Coarser grid by cell maximum (e.g. 0.25 m -> 0.5 m). For a max-of-returns CHM this equals the CHM the
        coarser grid would have given directly; trailing rows/cols that do not fill a block are dropped."""
        nr, nc = (self.a.shape[0] // f) * f, (self.a.shape[1] // f) * f
        b = np.where(np.isfinite(self.a[:nr, :nc]), self.a[:nr, :nc], -np.inf).reshape(nr // f, f, nc // f, f)
        out = b.max(axis=(1, 3)); out[np.isinf(out)] = np.nan
        return Raster.from_array(out, self.x0, self.y0, self.dx * f, self.dy * f, self.geokeys)

    def rowcol(self, x, y):
        return (self.y0 - np.asarray(y)) / self.dy, (np.asarray(x) - self.x0) / self.dx

    def max_within(self, x, y, radius):
        """Max cell value whose centre lies within `radius` m of (x, y)."""
        r, c = self.rowcol(x, y); R = int(math.ceil(radius / self.dx))
        rr, cc = np.mgrid[int(r) - R:int(r) + R + 1, int(c) - R:int(c) + R + 1]
        ok = (((rr + 0.5 - r) ** 2 + (cc + 0.5 - c) ** 2) * self.dx ** 2 <= radius ** 2)
        ok &= (rr >= 0) & (cc >= 0) & (rr < self.a.shape[0]) & (cc < self.a.shape[1])
        v = self.a[rr[ok], cc[ok]]
        return float(np.nanmax(v)) if np.isfinite(v).any() else float("nan")


# ---------------------------------------------------------------- field data
# Datum correction for Arrow 100 positions (PREREGISTRATION.md s13, 2026-10-20).
# The Arrow streams SBAS positions (~ITRF2020, current epoch) into Field Maps; the drone is NAD83(2011)
# epoch 2010. Both were projected to EPSG:6423 without a datum shift, leaving Arrow positions ~2.1 m off.
# Shift = NAD83(2011) minus ITRF2020 (epoch 2026.7) in the CA zone 5 grid, from the 40 OPUS solutions in
# GSRL SharePoint "Ground Survey Crew/*Bartleson*/opus/*.xml" (sd 2 mm across the site).
ARROW_TO_NAD83_E, ARROW_TO_NAD83_N = 1.982, -0.803
FIELD_FRAMES = ("nad83", "as_logged")


def add_field_frame_arg(ap):
    ap.add_argument("--field-frame", choices=FIELD_FRAMES, default="nad83",
                    help="nad83 = Arrow positions shifted to the drone datum (default, s13 2026-10-20); "
                         "as_logged = frozen pre-amendment positions")


def bartleson_field_trees(frame="nad83", source="frozen"):
    """Bartleson field trees. source="frozen" (default): results/0_setup/field_trees_bartleson_frozen.csv
    (0_setup/freeze_field_trees.py; 204 trees as of 2026-10-20). source="kara_live": Kara's current file below,
    which since her 2026-10-21 rerun holds only her 120 matched trees inside the GEDI circles.

    Source: outputs/Bartleson Tree Segmentation/dalponte_0.5m/ground_height_comparison.csv
    (positions already projected to EPSG:6423, heights from hypsometer, DBH at 10 cm).
    frame="nad83" applies the Arrow datum shift above; "as_logged" returns positions as frozen.
    Returns list of dicts with label, footprint, x, y, h_field, dbh_cm, h_drone_seg.
    """
    if frame not in FIELD_FRAMES:
        raise ValueError(f"frame must be one of {FIELD_FRAMES}")
    dx, dy = (ARROW_TO_NAD83_E, ARROW_TO_NAD83_N) if frame == "nad83" else (0.0, 0.0)
    if source == "frozen":       # default since 2026-10-21 (s13): the repo copy, immune to upstream reruns
        out = []
        with open(FIELD_TREES_FROZEN_CSV) as f:
            for r in csv.DictReader(f):
                if r["label"] in NON_TREE_LABELS or r["x_as_logged"] in ("", "nan"):
                    continue          # 5 trees with no recoverable position (footprints 1, 2 and pilot 9)
                out.append(dict(label=r["label"], footprint=r["footprint"], x=float(r["x_as_logged"]) + dx,
                                y=float(r["y_as_logged"]) + dy, h_field=float(r["h_field"]), dbh_cm=float(r["dbh_cm"]),
                                h_drone_seg=float(r["h_drone_seg_20261020"]), in_gedi_circle=r["in_gedi_circle"] == "True"))
        return out
    p = KARA_REPO / "outputs" / "Bartleson Tree Segmentation" / "dalponte_0.5m" / "ground_height_comparison.csv"
    out = []
    with open(p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["label"].strip() in NON_TREE_LABELS:
                continue
            num = lambda k: float(r[k]) if r[k] not in ("", "NA") else float("nan")
            out.append(dict(label=r["label"], footprint=r["label"].split(".")[0],
                            x=num("gt_x") + dx, y=num("gt_y") + dy, h_field=num("gt_height_m"),
                            dbh_cm=num("gt_dbh"), h_drone_seg=num("seg_height_m"),
                            matched=r["matched"] == "TRUE"))
    return out


def read_xlsx_sheet(path, sheet):
    """Rows (list of str) of one worksheet, standard library only (no openpyxl on the analysis PC)."""
    import xml.etree.ElementTree as ET
    import zipfile
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    with zipfile.ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rid = next(s.get(rel) for s in wb.find("m:sheets", ns) if s.get("name").strip() == sheet)
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        target = next(r.get("Target") for r in rels if r.get("Id") == rid).lstrip("/")
        target = target if target.startswith("xl/") else "xl/" + target
        shared = ([("".join(t.itertext())) for t in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
                  if "xl/sharedStrings.xml" in z.namelist() else [])
        rows = []
        for r in ET.fromstring(z.read(target)).find("m:sheetData", ns):
            vals = {}
            for c in r:
                col = "".join(ch for ch in c.get("r") if ch.isalpha())
                idx = 0
                for ch in col:
                    idx = idx * 26 + ord(ch) - 64
                v = c.find("m:v", ns); v = "" if v is None else v.text
                vals[idx - 1] = shared[int(v)] if c.get("t") == "s" else v
            rows.append([vals.get(i, "") for i in range(max(vals) + 1)] if vals else [])
    return rows


ARB_WORKBOOK = KARA_REPO / "data" / "WorkingTrees_Arboretum_Data.xlsx"


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _pos(v):
    """A field measurement; 0 (or blank) in Kara's workbook means 'not measured' -> NaN (s13 2026-10-22)."""
    x = _num(v)
    return x if np.isfinite(x) and x > 0 else float("nan")


def arboretum_field_trees(frame="nad83", source="frozen"):
    """Arboretum core tier (PREREGISTRATION 2.1, 11.1): the 81 trees in Kara's 'Biomass Calcs' sheet.

    source="frozen" (default since 2026-10-22): results/0_setup/field_trees_arboretum_frozen.csv
    (0_setup/freeze_field_trees_arboretum.py); source="kara_live": the workbook itself.
    One row per tree; label = species.tree (not plot.tree); 'Tree Num' = species.tree.stem-count, and 'GT DBH (m)'
    is already the multi-stem equivalent sqrt(sum d_i^2) (2.3; it equals field_lidar_tree_matches.csv
    equivalent_dbh_manual_m). The datum shift is SITES['arboretum']['arrow_to_nad83_m'] (0, 0; s13 2026-10-20).
    """
    if frame not in FIELD_FRAMES:
        raise ValueError(f"frame must be one of {FIELD_FRAMES}")
    dx, dy = site_value("arboretum", "arrow_to_nad83_m") if frame == "nad83" else (0.0, 0.0)
    out = []
    if source == "frozen":
        with open(FIELD_TREES_FROZEN_ARB_CSV, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                t = dict(label=r["label"], tree_num=r["tree_num"], footprint=r["footprint"], species=r["species"],
                         n_stems=int(r["n_stems"]), lat=float(r["lat"]), lon=float(r["lon"]),
                         x_as_logged=float(r["x_as_logged"]), y_as_logged=float(r["y_as_logged"]),
                         h_field=_pos(r["h_field"]), dbh_cm=_pos(r["dbh_cm"]), h_drone_seg=float("nan"), matched=False)
                t["x"], t["y"] = t["x_as_logged"] + dx, t["y_as_logged"] + dy
                out.append(t)
        return out
    rows = read_xlsx_sheet(ARB_WORKBOOK, "Biomass Calcs")
    col = {h: i for i, h in enumerate(rows[0]) if h}
    for r in rows[1:]:
        g = lambda k: r[col[k]] if col[k] < len(r) else ""
        if not g("Spec.").strip().isdigit():       # summary tables further down the sheet
            continue
        lat, lon = _num(g("Lat")), _num(g("Long"))
        x, y = project("arboretum", lat, lon) if np.isfinite(lat) and np.isfinite(lon) else (float("nan"), float("nan"))
        out.append(dict(label=f"{g('Spec.')}.{g('Tree')}", tree_num=g("Tree Num"), footprint=g("Footprint"),
                        species=g("Sci. Species Name"), n_stems=int(_num(g("Stem"))) if np.isfinite(_num(g("Stem"))) else 1,
                        lat=float(lat), lon=float(lon), x_as_logged=float(x), y_as_logged=float(y),
                        x=float(x) + dx, y=float(y) + dy, h_field=_pos(g("GT Height")), dbh_cm=100 * _pos(g("GT DBH (m)")),
                        h_drone_seg=float("nan"), matched=False))
    return out


def field_trees(site="bartleson", frame="nad83"):
    """Field trees for any site, same keys: label, footprint, x, y (site drone frame), h_field, dbh_cm, h_drone_seg."""
    ex = set(SITES[site].get("excluded_footprints", ()))          # s13 2026-11-10 (Arboretum plot 4)
    return [t for t in {"bartleson": bartleson_field_trees, "arboretum": arboretum_field_trees}[site](frame)
            if t["footprint"] not in ex]


# ---------------------------------------------------------------- non-tree structures
NON_TREE_CSV = BART_GEO / "non_tree_structures.csv"


def add_structure_arg(ap):
    ap.add_argument("--keep-structures", action="store_true",
                    help="do NOT remove confirmed non-tree structures (results/<site>/1_georeferencing/"
                         "non_tree_structures.csv); reproduces pre-2026-10-20 behaviour")


def non_tree_structures(apply=True, site="bartleson"):
    """Confirmed non-tree structures (from 00b_detect_non_tree_structures.py); [] if apply is False."""
    path = site_dirs(site)["structures"]
    if not apply or not path.exists():
        return []
    with open(path) as f:
        return [dict(id=r["detection_id"], x=float(r["axis_x"]), y=float(r["axis_y"]),
                     r=float(r["radius_m"]), hmin=float(r["min_height_m"]))
                for r in csv.DictReader(f) if r["applied"] == "True"]


def structure_points(X, Y, H, structures):
    """True for points belonging to a structure (inside its radius AND above its min height)."""
    hit = np.zeros(len(X), bool)
    for s in structures:
        hit |= ((X - s["x"]) ** 2 + (Y - s["y"]) ** 2 <= s["r"] ** 2) & (H > s["hmin"])
    return hit


def mask_raster_structures(r, structures):
    """Set raster cells inside a structure's radius and above its min height to NaN (in place)."""
    if not structures:
        return r
    yy, xx = np.mgrid[0:r.a.shape[0], 0:r.a.shape[1]]
    X = r.x0 + (xx + 0.5) * r.dx; Y = r.y0 - (yy + 0.5) * r.dy
    for s in structures:
        r0, c0 = r.rowcol(s["x"] + s["r"] * np.array([-1, 1]), s["y"] + s["r"] * np.array([1, -1]))
        sl = (slice(max(int(r0[0]) - 1, 0), int(r0[1]) + 2), slice(max(int(c0[0]) - 1, 0), int(c0[1]) + 2))
        m = ((X[sl] - s["x"]) ** 2 + (Y[sl] - s["y"]) ** 2 <= s["r"] ** 2) & (r.a[sl] > s["hmin"])
        r.a[sl][m] = np.nan
    return r


def footprint_heights(site, footprint, ouster_dir, structures, radius=None):
    """Drone and Ouster points (X, Y, height above each sensor's own ground) around a footprint, as in 05.

    Drone = clip Z - the site DTM; Ouster = ouster_normalized.npz from 01/01b (+ any registration correction).
    Structure points are dropped. If `radius` is given, only points within it of the GEDI centre are kept.
    Returns (cx, cy), (Xd, Yd, Hd), (Xo, Yo, Ho).
    """
    import json
    cx, cy = gedi_centre(site, footprint)
    xyz = read_las_xyz(drone_clip(site, footprint)); dtm = Raster(site_value(site, "dtm"))
    rr, cc = dtm.rowcol(xyz[:, 0], xyz[:, 1])
    Hd = xyz[:, 2] - dtm.a[rr.astype(int), cc.astype(int)]
    reg = json.loads((Path(ouster_dir) / "registration.json").read_text())
    P = np.load(Path(ouster_dir) / "ouster_normalized.npz")
    Xo = P["X"] + reg.get("correction_east_m", 0.0); Yo = P["Y"] + reg.get("correction_north_m", 0.0); Ho = P["H"]
    kd = ~structure_points(xyz[:, 0], xyz[:, 1], Hd, structures) & np.isfinite(Hd)
    ko = ~structure_points(Xo, Yo, Ho, structures)
    if radius is not None:
        kd &= np.hypot(xyz[:, 0] - cx, xyz[:, 1] - cy) <= radius; ko &= np.hypot(Xo - cx, Yo - cy) <= radius
    return (cx, cy), (xyz[kd, 0], xyz[kd, 1], Hd[kd]), (Xo[ko], Yo[ko], Ho[ko])


def column_index(X, Y, cx, cy, half, res):
    """Row/col of each point on a (2*half/res)^2 grid centred on (cx, cy); ok = inside the grid."""
    n = int(round(2 * half / res))
    r = ((cy + half - Y) // res).astype(int); c = ((X - (cx - half)) // res).astype(int)
    return r, c, (r >= 0) & (c >= 0) & (r < n) & (c < n), n


# ---------------------------------------------------------------- matching
def match_one_to_one(a_xy, b_xy, cap):
    """Restricted one-to-one nearest-neighbour matching (PREREGISTRATION.md 2.2).

    Pairs are taken in order of increasing distance; each point is used at most
    once and no pair farther than `cap` m is accepted (Kaartinen et al. 2012).
    Returns a list of (index_in_a, index_in_b, distance_m).
    """
    a_xy = np.asarray(a_xy, float).reshape(-1, 2); b_xy = np.asarray(b_xy, float).reshape(-1, 2)
    if not len(a_xy) or not len(b_xy):
        return []
    d = np.hypot(a_xy[:, None, 0] - b_xy[None, :, 0], a_xy[:, None, 1] - b_xy[None, :, 1])
    pairs, used_a, used_b = [], set(), set()
    for i, j in zip(*np.unravel_index(np.argsort(d, axis=None, kind="stable"), d.shape)):
        if d[i, j] > cap:
            break
        if i not in used_a and j not in used_b:
            pairs.append((int(i), int(j), float(d[i, j]))); used_a.add(i); used_b.add(j)
    return pairs


# ---------------------------------------------------------------- statistics
def agreement_stats(ref, est, rng=None, n_boot=2000, clusters=None, tost_frac=0.10):
    """Pre-registered agreement statistics of `est` against `ref` (PREREGISTRATION.md s4).

    bias, MAE, RMSE, relative RMSE (% of mean ref), Bland-Altman 95% limits of
    agreement, Lin's CCC, Pearson r, completeness, and percentile-bootstrap 95% CIs
    (resampling clusters - e.g. footprints - when `clusters` is given, because
    trees in one footprint are not independent). TOST equivalence: est is
    'equivalent' if the 90% CI of the mean difference lies within +/- tost_frac
    x mean(ref) (Lakens 2017).
    """
    ref = np.asarray(ref, float); est = np.asarray(est, float)
    ok = np.isfinite(ref) & np.isfinite(est)
    n_all = int(np.isfinite(ref).sum())
    rng = rng or np.random.default_rng(20261019)

    def core(rf, es):
        d = es - rf
        out = dict(bias=d.mean(), mae=np.abs(d).mean(), rmse=math.sqrt((d ** 2).mean()))
        out["rel_rmse_pct"] = 100 * out["rmse"] / rf.mean()
        sd = d.std(ddof=1) if len(d) > 1 else float("nan")
        out["loa_low"], out["loa_high"] = out["bias"] - 1.96 * sd, out["bias"] + 1.96 * sd
        if len(d) > 2 and rf.std() > 0 and es.std() > 0:
            out["r"] = float(np.corrcoef(rf, es)[0, 1])
            sxy = np.mean((rf - rf.mean()) * (es - es.mean()))
            out["ccc"] = 2 * sxy / (rf.var() + es.var() + (rf.mean() - es.mean()) ** 2)
        else:
            out["r"] = out["ccc"] = float("nan")
        return out

    rf, es = ref[ok], est[ok]
    res = core(rf, es); res["n"] = int(ok.sum()); res["completeness_pct"] = 100 * ok.sum() / max(n_all, 1)
    # bootstrap
    if clusters is not None:
        cl = np.asarray(clusters)[ok]; ids = np.unique(cl); idx = {c: np.where(cl == c)[0] for c in ids}
    boots = []
    for _ in range(n_boot):
        if clusters is not None:
            pick = np.concatenate([idx[c] for c in rng.choice(ids, len(ids))])
        else:
            pick = rng.integers(0, len(rf), len(rf))
        if len(pick) > 2:
            boots.append(core(rf[pick], es[pick]))
    for k in ("bias", "mae", "rmse", "rel_rmse_pct", "r", "ccc"):
        v = np.array([b[k] for b in boots], float); v = v[np.isfinite(v)]
        res[k + "_ci"] = (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) else (float("nan"),) * 2
    bias_boot = np.array([b["bias"] for b in boots])
    lo90, hi90 = np.percentile(bias_boot, [5, 95]); bound = tost_frac * rf.mean()
    res["tost_bound_m"] = bound; res["tost_equivalent"] = bool(lo90 > -bound and hi90 < bound)
    return {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in res.items()}


def classify(value, pass_max, marginal_max, ci=None):
    """Map an error statistic onto PASS / MARGINAL / FAIL (lower is better).

    PREREGISTRATION.md 4.2a: the class comes from the point estimate; if a 95% CI
    is given and it crosses a class boundary, ' (uncertain)' is appended.
    """
    if not np.isfinite(value):
        return "NOT ESTIMABLE"
    cls = lambda v: "PASS" if v <= pass_max else "MARGINAL" if v <= marginal_max else "FAIL"
    out = cls(value)
    if ci is not None and all(np.isfinite(ci)) and (cls(ci[0]) != out or cls(ci[1]) != out):
        out += " (uncertain)"
    return out
