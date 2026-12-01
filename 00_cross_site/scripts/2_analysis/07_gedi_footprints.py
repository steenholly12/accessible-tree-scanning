"""Step 7 - GEDI: what does the satellite see over this site, compared with the drone and the walked Ouster?

WHY (PREREGISTRATION.md s9 + s13 2026-10-20): GEDI is the mission the whole "accessible ground reference" framing
serves. Its 25 m footprint and ~10 m geolocation rule out a tree-level test, so it is compared per footprint
with the lidar plot metric it targets: RH98 vs the drone CHM 98th percentile. Prediction (s9): GEDI won't resolve a
~3 m orchard canopy (best-case GEDI height RMSE ~3.6 m; Liu et al. 2021).

WHAT IT DOES
 1. Primary set (pre-registered): every field footprint's crosswalk shot. V3 shots are pooled; Bartleson field
    footprints 1-2 are V2 shots and are reported separately. GEDI RH98 vs drone CHM P98 (0.25 m cells within
    12.5 m). Agreement with the s4.3 thresholds, labelled PLOT-LEVEL.
 2. Geolocation Monte Carlo per shot: 300 shifts, sigma 10 m per axis (seed 20261019). IQR of drone P98 across
    shifts, and the share of shifts with drone P98 >= RH98 - 1 m ("geolocation could explain a high RH98").
 3. Extension: every quality V3 shot (quality_flag2 = 1, degrade_flag = 0) with >= 95% valid CHM in its circle.
 4. Extension: Ouster P98 (max height per 0.25 m cell) for footprints with a placed walk.
 5. Strata (descriptive): power vs coverage beam; night vs day (solar elevation < 0 at the shot time).
 6. Tall shots (RH98 > 2x drone P98): drone CHM max within 12.5 m and 25 m of the shot.

OUTPUT (in --out): gedi_shots.csv (one row per shot), gedi_summary.json
USAGE:  py 07_gedi_footprints.py --site bartleson --out ../../results/bartleson/2_analysis/gedi
"""
import argparse
import csv
import json
import math
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

R_FOOT = 12.5
PCT = 98
N_SHIFT, SIGMA_M, SEED = 300, 10.0, 20261019
EXPLAIN_TOL_M = 1.0
MIN_VALID = 0.95
TALL_FACTOR = 2.0
POWER_BEAMS = {"BEAM0101", "BEAM0110", "BEAM1000", "BEAM1011"}
REL_RMSE_PASS, REL_RMSE_MARGINAL = 10.0, 20.0      # PREREGISTRATION 4.3, applied at plot level (s13)


def circle_values(chm, x, y, r=R_FOOT):
    """CHM cell values whose centre lies within r of (x, y), and the share of those cells that are valid."""
    rr, cc = chm.rowcol(x, y); R = int(math.ceil(r / chm.dx)) + 1
    gr, gc = np.mgrid[int(rr) - R:int(rr) + R + 1, int(cc) - R:int(cc) + R + 1]
    inside = ((gr + 0.5 - rr) ** 2 + (gc + 0.5 - cc) ** 2) * chm.dx ** 2 <= r * r
    ok = inside & (gr >= 0) & (gc >= 0) & (gr < chm.a.shape[0]) & (gc < chm.a.shape[1])
    v = np.full(inside.sum(), np.nan); v[ok[inside]] = chm.a[gr[ok], gc[ok]]
    return v, float(np.isfinite(v).mean()) if len(v) else 0.0


def p98(v):
    v = v[np.isfinite(v)]
    return float(np.percentile(v, PCT)) if len(v) else float("nan")


def solar_elevation(when_utc, lat, lon):
    """Solar elevation (deg), NOAA low-precision formulas; good to ~0.5 deg, enough for night vs day."""
    doy = when_utc.timetuple().tm_yday; hr = when_utc.hour + when_utc.minute / 60 + when_utc.second / 3600
    g = 2 * math.pi / 365 * (doy - 1 + (hr - 12) / 24)
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                    - 0.040849 * math.sin(2 * g))
    ha = math.radians(((hr * 60 + eqt + 4 * lon) / 4) - 180)
    la = math.radians(lat)
    return math.degrees(math.asin(math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(ha)))


def shot_time(filename):
    """UTC acquisition time from a GEDI granule name, e.g. GEDI02_A_2019263093017_... -> 2019 day 263 09:30:17."""
    s = filename.split("_")[2]
    return datetime(int(s[:4]), 1, 1) + timedelta(days=int(s[4:7]) - 1, hours=int(s[7:9]), minutes=int(s[9:11]), seconds=int(s[11:13]))


def ouster_p98(walk_dir, x, y, structures):
    """P98 of the walked Ouster's max height per 0.25 m cell inside the footprint circle, and the cell coverage."""
    reg = json.loads((walk_dir / "registration.json").read_text())
    if not reg.get("usable_for_ouster_arms", True):
        return float("nan"), 0.0
    P = dict(np.load(walk_dir / "ouster_normalized.npz"))
    X = P["X"] + reg.get("correction_east_m", 0.0); Y = P["Y"] + reg.get("correction_north_m", 0.0); H = P["H"]
    k = ~sc.structure_points(X, Y, H, structures) & (np.hypot(X - x, Y - y) <= R_FOOT)
    n = int(round(2 * R_FOOT / 0.25))
    r = ((y + R_FOOT - Y[k]) // 0.25).astype(int); c = ((X[k] - (x - R_FOOT)) // 0.25).astype(int)
    G = np.full(n * n, -np.inf); np.maximum.at(G, r * n + c, H[k]); G = G.reshape(n, n)
    yc = y + R_FOOT - (np.arange(n) + 0.5) * 0.25; xc = x - R_FOOT + (np.arange(n) + 0.5) * 0.25
    XX, YY = np.meshgrid(xc, yc); inside = np.hypot(XX - x, YY - y) <= R_FOOT
    v = G[inside]; cov = float(np.isfinite(v).mean())
    return p98(np.where(np.isfinite(v), np.maximum(v, 0.0), np.nan)), cov


def agreement(ref, est, clusters=None):
    s = sc.agreement_stats(ref, est, clusters=clusters)
    s["plot_level_class"] = sc.classify(s["rel_rmse_pct"], REL_RMSE_PASS, REL_RMSE_MARGINAL, s["rel_rmse_pct_ci"])
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True); sc.add_site_arg(ap); sc.add_structure_arg(ap)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    structures = sc.non_tree_structures(not a.keep_structures, a.site)
    chm = sc.mask_raster_structures(sc.Raster(sc.site_value(a.site, "chm_025")), structures)
    dirs = sc.site_dirs(a.site); rng = np.random.default_rng(SEED)

    with open(sc.site_value(a.site, "crosswalk")) as f:
        xwalk = {r["gedi_shot_or_granule"]: r["field_footprint"] for r in csv.DictReader(f) if r["gedi_version"] == "V3"
                 and r["field_footprint"] not in set(sc.SITES[a.site].get("excluded_footprints", ()))}   # 11/10: "4_6" overwrote plot 6
    walks = {}
    for w in dirs["walks"].glob("O*_fp*"):
        walks[sc.fp_of_dir(w.name.split("_", 1)[1])] = w

    shots = []
    with open(sc.site_value(a.site, "gedi_shots_all"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            shots.append(dict(r, version="V3"))
    V2_COLS = ("filename", "beam", "date", "lat", "lon", "rh25", "rh50", "rh75", "rh98", "sensitivity", "quality_flag",
               "degrade_flag")
    v2_path = sc.SITES[a.site].get("gedi_v2"); v2_pts = []
    if v2_path and str(v2_path).lower().endswith(".geojson"):   # 2026-11-10: the Arboretum V2 shots are GeoJSON
        with open(v2_path, encoding="utf-8") as f:
            v2_pts = [tuple(ft["properties"][c] for c in V2_COLS) for ft in json.load(f)["features"]]
    elif v2_path:                                                # Bartleson: GeoPackage
        con = sqlite3.connect(f"file:{v2_path}?mode=ro", uri=True)
        v2_pts = con.execute(f"select {', '.join(V2_COLS)} from FindExistingLocationsOutput").fetchall()
    with open(sc.site_value(a.site, "crosswalk")) as f:
        ex = set(sc.SITES[a.site].get("excluded_footprints", ()))     # s13 2026-11-10
        v2fp = [r for r in csv.DictReader(f) if r["gedi_version"] == "V2" and r["field_footprint"] not in ex]
    for r in v2fp:                       # V2 footprints: the V2 shot the crosswalk chose (nearest to the tree centroid)
        x, y = sc.gedi_centre(a.site, r["field_footprint"])
        pts = v2_pts
        gx, gy = sc.project(a.site, np.array([p[3] for p in pts]), np.array([p[4] for p in pts]))
        p = pts[int(np.argmin(np.hypot(gx - x, gy - y)))]
        shots.append(dict(filename=p[0], beam=p[1], date=str(p[2])[:10], lat=p[3], lon=p[4], rh25=p[5], rh50=p[6],
                          rh75=p[7], rh98=p[8], sensitivity=p[9], quality_flag2=p[10], degrade_flag=p[11],
                          shot_number=f"V2:{r['field_footprint']}", version="V2", v2_footprint=r["field_footprint"]))

    rows = []
    for s in shots:
        lat, lon = float(s["lat"]), float(s["lon"]); x, y = (float(v) for v in sc.project(a.site, lat, lon))
        v, valid = circle_values(chm, x, y)
        fp = xwalk.get(s["shot_number"], s.get("v2_footprint", ""))
        quality = str(s["quality_flag2"]) in ("1", "1.0") and str(s["degrade_flag"]) in ("0", "0.0")
        if not fp and not (quality and valid >= MIN_VALID):
            continue                                                     # off the orchard or failed quality
        rh98 = float(s["rh98"]); dp98 = p98(v)
        sh = rng.normal(0, SIGMA_M, (N_SHIFT, 2))
        mc = np.array([p98(circle_values(chm, x + dx, y + dy)[0]) for dx, dy in sh])
        mc = mc[np.isfinite(mc)]
        try:
            when = shot_time(s["filename"]); elev = solar_elevation(when, lat, lon)
        except (ValueError, IndexError):
            when, elev = None, float("nan")
        o98, ocov = ouster_p98(walks[fp], x, y, structures) if fp in walks else (float("nan"), 0.0)
        rows.append(dict(
            shot=s["shot_number"], version=s["version"], field_footprint=fp,
            primary_set=bool(fp) and s["version"] == "V3", date=s["date"], beam=s["beam"],
            beam_type="power" if s["beam"] in POWER_BEAMS else "coverage",
            night=bool(elev < 0) if np.isfinite(elev) else "", solar_elevation_deg=round(elev, 1) if np.isfinite(elev) else "",
            sensitivity=float(s["sensitivity"]), quality=quality, x=round(x, 2), y=round(y, 2), chm_valid_share=round(valid, 3),
            rh25=float(s["rh25"]), rh50=float(s["rh50"]), rh75=float(s["rh75"]), rh98=rh98,
            drone_p98=dp98, drone_max_12_5m=float(np.nanmax(v)) if np.isfinite(v).any() else float("nan"),
            drone_max_25m=float(np.nanmax(circle_values(chm, x, y, 25.0)[0])),
            ouster_p98=o98, ouster_cell_coverage=round(ocov, 3),
            mc_n=len(mc), mc_p98_q25=float(np.percentile(mc, 25)) if len(mc) else float("nan"),
            mc_p98_q75=float(np.percentile(mc, 75)) if len(mc) else float("nan"),
            mc_share_explains_rh98=float(np.mean(mc >= rh98 - EXPLAIN_TOL_M)) if len(mc) else float("nan"),
            tall_shot=bool(rh98 > TALL_FACTOR * dp98)))
    with open(out / "gedi_shots.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    A = lambda sel: [r for r in rows if sel(r)]
    arr = lambda R, k: np.array([r[k] for r in R], float)
    summary = dict(site=a.site, settings=dict(radius_m=R_FOOT, percentile=PCT, mc_shifts=N_SHIFT, mc_sigma_per_axis_m=SIGMA_M,
                                              min_chm_valid=MIN_VALID, explain_tol_m=EXPLAIN_TOL_M, seed=SEED), sets={})
    sets = {"primary_V3 (pre-registered)": A(lambda r: r["primary_set"]),
            "all_quality_V3_on_site (extension)": A(lambda r: r["version"] == "V3" and r["quality"] and r["chm_valid_share"] >= MIN_VALID),
            "V2_field_footprints (separate)": A(lambda r: r["version"] == "V2")}
    for name, R in sets.items():
        if len(R) < 3:
            summary["sets"][name] = dict(n=len(R), shots=[r["shot"] for r in R], note="n < 3: listed only"); continue
        d = dict(n=len(R), mean_drone_p98=float(np.nanmean(arr(R, "drone_p98"))), mean_rh98=float(np.mean(arr(R, "rh98"))),
                 gedi_rh98_vs_drone_p98=agreement(arr(R, "drone_p98"), arr(R, "rh98")),
                 n_tall_shots=sum(r["tall_shot"] for r in R),
                 mc_p98_iqr_median_m=float(np.nanmedian(arr(R, "mc_p98_q75") - arr(R, "mc_p98_q25"))))
        for strat, key in (("beam_type", "beam_type"), ("night", "night")):
            d[f"by_{strat}"] = {}
            for val in sorted({str(r[key]) for r in R}):
                Rs = [r for r in R if str(r[key]) == val]
                e = arr(Rs, "rh98") - arr(Rs, "drone_p98")
                d[f"by_{strat}"][val] = dict(n=len(Rs), bias=float(np.nanmean(e)), rmse=float(np.sqrt(np.nanmean(e ** 2))))
                if len(Rs) >= 5:
                    g = agreement(arr(Rs, "drone_p98"), arr(Rs, "rh98"))
                    d[f"by_{strat}"][val].update({k: g[k] for k in ("rmse_ci", "rel_rmse_pct", "rel_rmse_pct_ci", "plot_level_class")})
        # descriptive (not a filter): shots whose RH25 sits above 1 m, i.e. the waveform's ground was missed
        d["n_rh25_above_1m"] = sum(r["rh25"] > 1.0 for r in R)
        Ro = [r for r in R if np.isfinite(r["ouster_p98"])]
        if len(Ro) >= 3:
            d["ouster_p98_vs_drone_p98"] = agreement(arr(Ro, "drone_p98"), arr(Ro, "ouster_p98"))
            d["gedi_rh98_vs_ouster_p98"] = agreement(arr(Ro, "ouster_p98"), arr(Ro, "rh98"))
        summary["sets"][name] = d
    summary["tall_shots"] = [{k: r[k] for k in ("shot", "version", "field_footprint", "rh98", "drone_p98", "drone_max_12_5m",
                                                "drone_max_25m", "mc_share_explains_rh98")} for r in rows if r["tall_shot"]]
    (out / "gedi_summary.json").write_text(json.dumps(summary, indent=2))

    print(f"{len(rows)} shots kept")
    for name, d in summary["sets"].items():
        if "gedi_rh98_vs_drone_p98" not in d:
            print(f"{name}: n = {d['n']}"); continue
        g = d["gedi_rh98_vs_drone_p98"]
        print(f"{name}: n {d['n']}  drone P98 {d['mean_drone_p98']:.2f}  RH98 {d['mean_rh98']:.2f}  bias {g['bias']:+.2f}  "
              f"RMSE {g['rmse']:.2f}  rel {g['rel_rmse_pct']:.0f}%  {g['plot_level_class']}  tall {d['n_tall_shots']}")
        if "ouster_p98_vs_drone_p98" in d:
            o = d["ouster_p98_vs_drone_p98"]
            print(f"   Ouster P98 vs drone P98: n {o['n']} bias {o['bias']:+.2f} RMSE {o['rmse']:.2f} CCC {o['ccc']:.2f}")
        for strat in ("by_beam_type", "by_night"):
            print("  ", strat, {k: (v["n"], round(v["bias"], 2), round(v["rmse"], 2)) for k, v in d[strat].items()})
    for t in summary["tall_shots"]:
        print("   tall:", t)


if __name__ == "__main__":
    main()
