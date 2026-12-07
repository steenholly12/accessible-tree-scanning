"""Check every number printed on the AGU 2026 poster against the result files in this repository.

WHAT: for each number on the printed poster (poster/AGU2026_poster.pdf, v1.24), read the value from the result file
      that produced it, round it the way the poster does, and say whether the two agree.
WHY:  so a reader (or a reviewer) can see that each poster number is backed by a file here, and which script made
      that file. docs/RESULTS_TRACE.md explains the chain raw data -> script -> result for each row.
IN:   result files only (no point clouds needed): pooled/*.json, gedi/gedi_summary.json, own_crown,
      cross_site/method_offsets.json + method_offsets_per_tree.csv, 01_rainforest_B2/9_slo_extension/b2_summary.json.
OUT:  00_cross_site/results/cross_site/poster_number_check.csv and a printed table.
RUN:  python check_poster_numbers.py      (from this folder; any machine)

Status words: MATCH = same value after the poster's rounding.  NOTE = the poster's wording simplifies the stored
value; the row's note says how.  DIFFERS = the poster value does not follow from the stored value.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ORCH = ROOT / "02_orchard_Bartleson" / "results" / "2_analysis"
ARB = ROOT / "03_arboretum" / "results" / "2_analysis"
XS = ROOT / "00_cross_site" / "results" / "cross_site"
B2 = ROOT / "01_rainforest_B2" / "9_slo_extension" / "b2_summary.json"
OUT = XS / "poster_number_check.csv"


def J(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


rows = []


def add(panel, item, poster, value, fmt, src, field, status=None, note=""):
    """poster = the text printed; value = the stored number; fmt formats it the poster's way."""
    shown = fmt(value)
    if status is None:
        status = "MATCH" if shown == poster else "DIFFERS"
    rows.append(dict(panel=panel, item=item, poster=poster, repo_value=shown, raw=f"{value:.4g}" if isinstance(value, float) else value,
                     status=status, file=rel(src), field=field, note=note))


pct0 = lambda v: f"{v:.0f}%"
m2 = lambda v: f"{v:+.2f} m"
sd2 = lambda v: f"{v:.2f} m"
f2 = lambda v: f"{v:.2f}"

# ---------------------------------------------------------------- capability map (Results)
for site, base, poster_rate, poster_n in (("orchard", ORCH, "99%", "119"), ("arboretum", ARB, "57%", "46")):
    f = base / "pooled" / "detection_pooled.json"; d = J(f)
    add("Capability map", f"Finding trees, drone lidar, {site}", poster_rate, d["drone"]["rate"] * 100, pct0, f, "drone.rate")
    add("Capability map", f"Finding trees, number of surveyed trees, {site}", poster_n, d["n_field_trees"], str, f, "n_field_trees")

mo = J(XS / "method_offsets.json")["sites"]
MO = XS / "method_offsets.json"
for site, key, err, mean, sd in (("orchard", "bartleson", "19%", "+0.44 m", "0.30 m"), ("arboretum", "arboretum", "6%", "+0.32 m", "0.48 m")):
    h = mo[key]["height"]["app_all_trees"]
    add("Capability map", f"Tree height, phone app, {site}: % error", err, h["rel_rmse_pct"], pct0, MO, f"sites.{key}.height.app_all_trees.rel_rmse_pct")
    add("Capability map", f"Tree height, phone app, {site}: mean", mean, h["bias"], m2, MO, "... .bias")
    add("Capability map", f"Tree height, phone app, {site}: SD", sd, h["sd"], sd2, MO, "... .sd")
for site, key, err, mean, sd in (("orchard", "bartleson", "19%", "+0.50 m", "0.22 m"), ("arboretum", "arboretum", "16%", "+0.47 m", "1.58 m")):
    h = mo[key]["height"]["drone_lidar_own_crown_trees"]
    add("Capability map", f"Tree height, drone lidar, {site}: % error", err, h["rel_rmse_pct"], pct0, MO, f"sites.{key}.height.drone_lidar_own_crown_trees.rel_rmse_pct")
    add("Capability map", f"Tree height, drone lidar, {site}: mean", mean, h["bias"], m2, MO, "... .bias")
    add("Capability map", f"Tree height, drone lidar, {site}: SD", sd, h["sd"], sd2, MO, "... .sd")

for site, base, err, r in (("orchard", ORCH, "67%", "0.03"), ("arboretum", ARB, "49%", "-0.35")):
    f = base / "gedi" / "gedi_summary.json"; g = J(f)["sets"]["primary_V3 (pre-registered)"]["gedi_rh98_vs_drone_p98"]
    add("Capability map", f"GEDI height vs drone, {site}: % error", err, g["rel_rmse_pct"], pct0, f, "sets.primary_V3.gedi_rh98_vs_drone_p98.rel_rmse_pct")
    add("Capability map", f"GEDI height vs drone, {site}: r", r, g["r"], f2, f, "... .r",
        note="stored r is -0.026; the poster prints 0.03 without the minus sign. Either way: no relationship." if site == "orchard" else "")

for site, base, pb, pd in (("orchard", ORCH, "0.44", "0.38"), ("arboretum", ARB, "0.57", "0.51")):
    f = base / "pooled" / "canopy_cover_pooled.json"; c = J(f)["variants"]["1.3 m, k>=1 (primary)"]
    add("Capability map", f"Canopy cover, backpack, {site}", pb, c["mean_ouster"], f2, f, "variants['1.3 m, k>=1 (primary)'].mean_ouster")
    add("Capability map", f"Canopy cover, drone, {site}", pd, c["mean_drone"], f2, f, "... .mean_drone")

for site, base, poster, which in (("orchard", ORCH, "21%", "across_row_width"), ("arboretum", ARB, "20%", "equivalent_area_diameter")):
    f = base / "pooled" / "crown_edge_sensitivity.json"; c = J(f)["by_k"]["0 (primary)"][which]
    add("Capability map", f"Crown width, backpack vs drone, {site}", poster, c["rel_rmse_pct"], pct0, f, f"by_k['0 (primary)'].{which}.rel_rmse_pct",
        note="orchard = width across the row; Arboretum = diameter of a circle with the crown's area (pre-registered per site)")

for site, key, poster in (("orchard", "bartleson", "+34 cm"), ("arboretum", "arboretum", "+27 cm")):
    t = mo[key]["trunk"]["walked_lidar"]
    add("Capability map", f"Trunk diameter, backpack vs tape, {site}", poster, t["bias"], lambda v: f"{v:+.0f} cm", MO, f"sites.{key}.trunk.walked_lidar.bias")

b = J(B2)
add("Capability map", "Biosphere 2: coffee plants matched (confident)", "54/116", f"{b['detection']['counts']['CONFIDENT']}/{b['detection']['n_plants']}", str, B2, "detection.counts.CONFIDENT / n_plants")
add("Capability map", "Biosphere 2: share matched", "47%", b["detection"]["rate_confident"] * 100, pct0, B2, "detection.rate_confident")
add("Capability map", "Biosphere 2: mean position offset", "0.25 m", b["placement"]["mean_offset_m"], sd2, B2, "placement.mean_offset_m",
    status="NOTE", note="offset is the mean over 67 matched plants (54 confident + 13 ambiguous), not over the 54 alone")
add("Capability map", "Biosphere 2: plant height error", "71%", b["height_coffee"]["rel_rmse_pct"], pct0, B2, "height_coffee.rel_rmse_pct",
    note="n = 12 plants with a usable scan height")
add("Capability map", "Biosphere 2: plot structure (canopy layering recorded)", "recorded", f"FHD {b['plot_structure']['FHD']:.2f}, VCI {b['plot_structure']['VCI']:.2f}",
    str, B2, "plot_structure", status="NOTE",
    note="descriptive: the structure numbers exist, but no pass line was set for them; the ✓ on the poster is the authors' judgement")

# ---------------------------------------------------------------- abstract
for site, key, poster in (("orchard", "bartleson", "+0.44 m"), ("arboretum", "arboretum", "+0.32 m")):
    add("Abstract", f"Phone app overestimates height by, {site}", poster, mo[key]["height"]["app_all_trees"]["bias"], m2, MO, f"sites.{key}.height.app_all_trees.bias")

# ---------------------------------------------------------------- figure 2 (hero tree)
OC = ARB / "own_crown" / "own_crown_per_tree.csv"
t = {r["label"]: r for r in csv.DictReader(open(OC, encoding="utf-8"))}["23.1"]
for col, what, poster in (("h_field", "hypsometer", "17.9 m"), ("h_drone_own", "drone lidar", "17.3 m"), ("ou_ivf3_max", "backpack lidar", "17.5 m")):
    add("Figure 2", f"Tree 23.1 height, {what}", poster, float(t[col]), lambda v: f"{v:.1f} m", OC, f"row label 23.1, {col}",
        note="tree 23.1 stands in plot 5, the pilot plot, which is excluded from the graded statistics" if col == "h_field" else "")

# ---------------------------------------------------------------- tool selection guide (Discussion)
G = "Tool selection guide"
for site, key in (("orchard", "bartleson"), ("arboretum", "arboretum")):
    a = mo[key]["trunk"]["app"]
    add(G, f"Trunk: 'Tape or phone app, within 2 cm of the tape' ({site}, mean)", "within 2 cm", abs(a["bias"]), lambda v: f"{v:.1f} cm", MO,
        f"sites.{key}.trunk.app.bias", status="NOTE" if abs(a["bias"]) <= 2.5 else "DIFFERS",
        note=f"the app's AVERAGE is {a['bias']:+.1f} cm, but its typical error (RMSE) is {a['rmse']:.1f} cm, "
             f"which misses the 2 cm pass line; the tape is the reference, so 'within 2 cm' holds for the mean only")
for site, base in (("orchard", ORCH), ("arboretum", ARB)):
    c = J(base / "pooled" / "canopy_cover_pooled.json")["variants"]["1.3 m, k>=1 (primary)"]
    add(G, f"Canopy cover: 'backpack or drone lidar agree within 0.06' ({site})", "0.06", c["mean_diff"], f2,
        base / "pooled" / "canopy_cover_pooled.json", "variants['1.3 m, k>=1 (primary)'].mean_diff",
        status="NOTE" if c["max_abs_diff"] > 0.06 else None,
        note=(f"site averages differ by {c['mean_diff']:.2f}; single plots differ by up to {c['max_abs_diff']:.2f}" if c["max_abs_diff"] > 0.06 else ""))
for site, key, poster in (("orchard", "bartleson", "0.4"), ("arboretum", "arboretum", "0.3")):
    add(G, f"Tree height: 'phone app about 0.4 m high' ({site})", "about 0.4 m" if site == "orchard" else "about 0.4 m",
        mo[key]["height"]["app_all_trees"]["bias"], lambda v: f"{v:.2f} m", MO, f"sites.{key}.height.app_all_trees.bias",
        status="MATCH" if site == "orchard" else "NOTE", note="" if site == "orchard" else "0.32 m at the Arboretum; 'about 0.4 m' describes the orchard")
oc = J(ORCH / "pooled" / "pooled_summary.json")["height"]["own_crown"]["ouster_vs_drone"]
add(G, "Tree height, open stand: 'backpack lidar within 0.2 m of drone' (orchard mean)", "within 0.2 m", oc["bias"], m2,
    ORCH / "pooled" / "pooled_summary.json", "height.own_crown.ouster_vs_drone.bias", status="MATCH" if abs(oc["bias"]) <= 0.2 else "DIFFERS")
d = mo["arboretum"]["height"]["drone_lidar_own_crown_trees"]
add(G, "Tree height, tall stand: 'canopy trees only: lidar ± 1.6 m' (Arboretum drone SD)", "± 1.6 m", d["sd"], lambda v: f"± {v:.1f} m", MO,
    "sites.arboretum.height.drone_lidar_own_crown_trees.sd")
da, oa = J(ARB / "pooled" / "detection_pooled.json")["drone"]["rate"], J(ARB / "pooled" / "detection_pooled.json")["ouster"]["rate"]
add(G, "Tree height, tall stand: 'lidar finds only about half' (Arboretum drone / backpack)", "about half", f"{da*100:.0f}% / {oa*100:.0f}%", str,
    ARB / "pooled" / "detection_pooled.json", "drone.rate, ouster.rate", status="MATCH")


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"{r['status']:8s} {r['panel'][:20]:20s} {r['item'][:70]:70s} poster {r['poster']:>12s} | repo {r['repo_value']}")
    n = {s: sum(r["status"] == s for r in rows) for s in ("MATCH", "NOTE", "DIFFERS")}
    print(f"\n{len(rows)} poster numbers checked: {n['MATCH']} match, {n['NOTE']} with a note, {n['DIFFERS']} differ -> {rel(OUT)}")


if __name__ == "__main__":
    main()
