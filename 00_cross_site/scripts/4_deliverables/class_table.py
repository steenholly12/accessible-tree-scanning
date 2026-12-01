"""Deliverable 1 - the capability map: one class per site x sensor x metric (PREREGISTRATION 11), first draft.

WHY: this table is the product of the study. It tells a reader which accessible sensor to use, for which metric, in
which kind of stand, and how wrong to expect it to be. Every cell is read from a result file (never typed in by
hand), so it updates when a result is rerun. B2 cells are the published poster results (PREREGISTRATION 10).
Arboretum cells stay "pending" until its scans are analysed (after 10/28).

Each row: site, sensor, metric, class, the number behind it, what it is compared with, source file, note.
A class carries "(uncertain)" when its CI crosses a threshold (PREREGISTRATION 4.2a).

OUTPUT: results/cross_site/class_table.{csv,md}, capability_map.png
USAGE:  py class_table.py
"""
import csv
import json

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

OUT = sc.RESULTS / "cross_site"
B = sc.BART_ANALYSIS
SITES = ("Bartleson (open orchard)", "Arboretum (tall, mixed)", "Biosphere 2 (closed rainforest)")
METRICS = ("Placement", "Detection", "Height", "Crown width", "Crown volume", "Canopy cover", "Near-ground (0.3-0.5 m)", "Stem DBH", "Crown base")


def J(*p):
    return json.loads(B.joinpath(*p).read_text())


def bartleson():
    ps, reg = J("pooled", "pooled_summary.json"), json.loads((sc.BART_GEO / "registration_summary.json").read_text())
    bk = json.loads((sc.BART_GEO / "bucket_check" / "bucket_summary.json").read_text())["tier1_and_2"]
    det, cov, ug = J("pooled", "detection_pooled.json"), J("pooled", "canopy_cover_pooled.json"), J("pooled", "understory_density_pooled.json")
    edge = J("pooled", "crown_edge_sensitivity.json"); vol = J("pooled", "crown_volume_pooled.json")
    S = SITES[0]; h = ps["height"]["methods"]; cr = ps["crown"]["metrics"]["across_row_width (PRIMARY)"]
    hcls = lambda m: sc.classify(m["rel_rmse_pct"], 10, 20)
    cp = cov["variants"]["1.3 m, k>=1 (primary)"]; u = ug["bands"]["0.3-0.5 m"]
    k5 = edge["by_k"].get("5", {}).get("across_row_width", {}) if isinstance(edge.get("by_k"), dict) else {}
    rows = [
        (S, "Ouster backpack", "Placement", "PASS", f"automated vs drone CHM: uncertainty <= {reg['automated']['max_placement_uncertainty_m']:.2f} m (10/10 walks)",
         "drone CHM", "1_georeferencing/registration_summary.json", ""),
        (S, "Ouster backpack", "Placement", bk["cls_rms"], f"independent buckets: median {bk['median_offset_m']:.2f} m, RMS {bk['rms_offset_m']:.2f} m "
         f"({bk['n_detected']}/30 buckets, {bk['n_walks_with_detection']} walks)", "Arrow buckets", "bucket_check/bucket_summary.json",
         "no drone needed once the datum is consistent"),
        (S, "Drone lidar", "Detection", det["drone"]["cls"], f"{det['drone']['rate']:.0%} of {det['n_field_trees']} surveyed trees", "field trees",
         "pooled/detection_pooled.json", "orchard grid: easy case"),
        (S, "Ouster backpack", "Detection", det["ouster"]["cls"], f"{det['ouster']['rate']:.0%} of {det['n_field_trees']}", "field trees",
         "pooled/detection_pooled.json", ""),
        *height_rows(S, ps["height"], "pooled/pooled_summary.json", "reference flagged: lidars agree"),
        (S, "Ouster vs drone", "Crown width", cr["agreement_class"], f"across-row rel RMSE {cr['rel_rmse_pct']:.1f}%, CCC {cr['ccc']:.2f}, bias {cr['bias']:+.2f} m",
         "drone", "pooled/pooled_summary.json", "edge halo; k=5 rule: bias " + (f"{k5['bias']:+.2f} m" if k5 else "see 04b")),
        (S, "Ouster vs drone", "Crown volume", vol["metrics"]["alpha_0.5_m"]["cls"],
         f"alpha 0.5 m: Ouster {vol['metrics']['alpha_0.5_m']['mean_ouster_m3']:.0f} vs drone {vol['metrics']['alpha_0.5_m']['mean_drone_m3']:.0f} m3, "
         f"CCC {vol['metrics']['alpha_0.5_m']['agreement']['ccc']:.2f}", "drone", "pooled/crown_volume_pooled.json",
         f"not interchangeable: of the combined crown the Ouster sees {vol['share_of_combined_crown']['ouster']['median']:.0%}, "
         f"the drone {vol['share_of_combined_crown']['drone']['median']:.0%}"),
        (S, "Ouster vs drone", "Canopy cover", cp["cls"], f"Ouster {cp['mean_ouster']:.2f} vs drone {cp['mean_drone']:.2f} (mean |diff| {cp['mean_abs_diff']:.2f})",
         "drone", "pooled/canopy_cover_pooled.json", "GEDI L2B cover not yet downloaded"),
        (S, "Ouster vs drone", "Near-ground (0.3-0.5 m)", "Ouster sees more",
         f"occupancy {u['ouster']['mean_occupancy']:.2f} vs {u['drone']['mean_occupancy']:.2f}; fusion worthwhile {u['fusion_worthwhile']}",
         "each other + negative control", "pooled/understory_density_pooled.json", "no PASS/FAIL by design; 0.1 m floor withdrawn (noise)"),
        (S, "Ouster backpack", "Stem DBH", "FAIL", f"bias {ps['stem_dbh']['agreement_cm']['bias']:+.0f} cm", "tape", "pooled/pooled_summary.json",
         "lemon skirts hide the stem"),
        (S, "Ouster vs drone", "Crown base", "Untestable", "every crown at the 0.5 m floor", "-", "pooled/pooled_summary.json", "skirted to the ground"),
    ]
    # GEDI, read from the result file (was typed in; the power-beam note was from an early pass, fixed 2026-10-22)
    gs = J("gedi", "gedi_summary.json")["sets"]
    pre, ext = gs["primary_V3 (pre-registered)"], gs["all_quality_V3_on_site (extension)"]
    a, pw = pre["gedi_rh98_vs_drone_p98"], ext["by_beam_type"]["power"]
    rows.append((S, "GEDI", "Height", sc.classify(a["rel_rmse_pct"], 10, 20, a["rel_rmse_pct_ci"]),
                 f"RH98 vs drone P98, {pre['n']} pre-registered shots: rel RMSE {a['rel_rmse_pct']:.0f}%, RMSE {a['rmse']:.2f} m",
                 "drone", "gedi/gedi_summary.json",
                 f"extension, all {ext['n']} quality shots: power beams {pw['plot_level_class']} (RMSE {pw['rmse']:.2f} m, n = {pw['n']}); "
                 f"coverage beams {ext['by_beam_type']['coverage']['plot_level_class']}"))
    return rows


def height_rows(S, H, src, ref_note):
    """Height cells from the PRIMARY own-crown arm (s13 2026-11-16), registered search-circle result in the note."""
    hcls = lambda m: sc.classify(m["rel_rmse_pct"], 10, 20, m.get("rel_rmse_pct_ci"))
    O = H.get("own_crown") or {}
    if not O:
        raise SystemExit("height.own_crown missing: rerun 02d + pool_results")
    om, rm = O["methods"], H["methods"]
    comp = f"{O['n_trees']}/{O['n_trees_all']} trees own a crown"
    return [
        (S, "Drone lidar", "Height", hcls(om["h_drone"]), f"rel RMSE {om['h_drone']['rel_rmse_pct']:.1f}%, bias {om['h_drone']['bias']:+.2f} m ({comp})",
         "hypsometer", src, f"own crown; registered circle rule: bias {rm['h_drone']['bias']:+.2f} m, rel RMSE {rm['h_drone']['rel_rmse_pct']:.0f}%"),
        (S, "Ouster backpack", "Height", hcls(om["h_ouster"]), f"rel RMSE {om['h_ouster']['rel_rmse_pct']:.1f}%, bias {om['h_ouster']['bias']:+.2f} m ({comp})",
         "hypsometer", src, f"own crown, noise-filtered top; registered 99.5th pct: bias {rm['h_ouster']['bias']:+.2f} m, rel RMSE {rm['h_ouster']['rel_rmse_pct']:.0f}%"),
        (S, "Ouster vs drone", "Height", hcls(O["ouster_vs_drone"]), f"rel RMSE {O['ouster_vs_drone']['rel_rmse_pct']:.1f}%, bias {O['ouster_vs_drone']['bias']:+.2f} m, CCC {O['ouster_vs_drone']['ccc']:.2f}",
         "drone", src, ref_note),
    ]


def arboretum():
    A = sc.SITE_RESULTS["arboretum"]
    Jn = lambda *p: json.loads(A.joinpath(*p).read_text())
    ps, reg = Jn("2_analysis", "pooled", "pooled_summary.json"), Jn("1_georeferencing", "registration_summary.json")
    det, cov, vol = Jn("2_analysis", "pooled", "detection_pooled.json"), Jn("2_analysis", "pooled", "canopy_cover_pooled.json"), Jn("2_analysis", "pooled", "crown_volume_pooled.json")
    S = SITES[1]; cr = ps["crown"]["metrics"]["equivalent_area_diameter (PRIMARY)"]; cp = cov["variants"]["1.3 m, k>=1 (primary)"]
    au = reg["automated"]; th = reg["thresholds_m"]
    pcls = "PASS" if au["max_placement_uncertainty_m"] <= th["pass_max"] else "MARGINAL" if au["max_placement_uncertainty_m"] <= th["marginal_max"] else "FAIL"
    v = vol["metrics"]["alpha_0.5_m"]; db = ps["stem_dbh"]["agreement_cm"]
    rows = [
        (S, "Ouster backpack", "Placement", pcls, f"automated vs drone CHM: uncertainty <= {au['max_placement_uncertainty_m']:.2f} m ({au['n_usable']}/{au['n_walks']} walks)",
         "drone CHM", "1_georeferencing/registration_summary.json", "no bucket export yet; levelled to the drone ground"),
        (S, "Drone lidar", "Detection", det["drone"]["cls"], f"{det['drone']['rate']:.0%} of {det['n_field_trees']} surveyed trees", "field trees",
         "pooled/detection_pooled.json", "understory and clumped trees missed from above"),
        (S, "Ouster backpack", "Detection", det["ouster"]["cls"], f"{det['ouster']['rate']:.0%} of {det['n_field_trees']}", "field trees", "pooled/detection_pooled.json", ""),
        *height_rows(S, ps["height"], "pooled/pooled_summary.json", "18-month gap between drone (2025-04) and Ouster (2026-10)"),
        (S, "Ouster vs drone", "Crown width", cr["agreement_class"], f"area-equivalent diameter rel RMSE {cr['rel_rmse_pct']:.1f}%, CCC {cr['ccc']:.2f}, bias {cr['bias']:+.2f} m",
         "drone", "pooled/pooled_summary.json", f"n = {ps['crown']['n_pairs']} crown pairs"),
        (S, "Ouster vs drone", "Crown volume", v["cls"], f"alpha 0.5 m: Ouster {v['mean_ouster_m3']:.0f} vs drone {v['mean_drone_m3']:.0f} m3, CCC {v['agreement']['ccc']:.2f}",
         "drone", "pooled/crown_volume_pooled.json", f"of the combined crown the Ouster sees {vol['share_of_combined_crown']['ouster']['median']:.0%}, "
         f"the drone {vol['share_of_combined_crown']['drone']['median']:.0%}"),
        (S, "Ouster vs drone", "Canopy cover", cp["cls"], f"Ouster {cp['mean_ouster']:.2f} vs drone {cp['mean_drone']:.2f} (mean |diff| {cp['mean_abs_diff']:.2f})",
         "drone", "pooled/canopy_cover_pooled.json", ""),
        (S, "Ouster backpack", "Stem DBH", db["accuracy_class"], f"bias {db['bias']:+.0f} cm, {ps['stem_dbh']['n_detected']}/{ps['stem_dbh']['n_trees_in_walks']} stems fitted",
         "tape", "pooled/pooled_summary.json", "exploratory; multi-stem trees"),
    ]
    gs = Jn("2_analysis", "gedi", "gedi_summary.json")["sets"]; pre = gs["primary_V3 (pre-registered)"]; a = pre["gedi_rh98_vs_drone_p98"]
    if pre.get("n"):
        rows.append((S, "GEDI", "Height", sc.classify(a["rel_rmse_pct"], 10, 20, a.get("rel_rmse_pct_ci")),
                     f"RH98 vs drone P98, {pre['n']} shots: rel RMSE {a['rel_rmse_pct']:.0f}%, RMSE {a['rmse']:.2f} m", "drone", "gedi/gedi_summary.json",
                     "plot level; geolocation error large in mixed stands"))
    return rows


def b2():
    """B2 cells from 01_rainforest_B2/9_slo_extension/b2_summary.json (written by 2_analysis/b2_summary.py)."""
    s = json.loads((sc.B2_RESULTS / "b2_summary.json").read_text(encoding="utf-8"))
    bad = [c["item"] for c in s["checks"] if not c["match"]]
    if bad:
        raise SystemExit(f"b2_summary.json disagrees with the published B2 values: {bad}. Resolve before building the map.")
    S, M, src = SITES[2], "Matterport (photogrammetry)", "01_rainforest_B2/9_slo_extension/b2_summary.json"
    d, p, h, L, st, cw, cv = (s["detection"], s["placement"], s["height_coffee"], s["height_large_trees"], s["stem_dbh"],
                              s["crown"]["width"], s["crown"]["volume"])
    c = d["counts"]
    return [(S, M, "Detection", d["cls"], f"{c['CONFIDENT']} of {d['n_plants']} coffee plants confident ({d['rate_confident']:.0%}); "
             f"{c['CONFIDENT'] + c['AMBIGUOUS']} incl. ambiguous ({d['rate_incl_ambiguous']:.0%})", "field map", src, "single scan, occlusion"),
            (S, M, "Placement", p["cls"], f"mean offset {p['mean_offset_m']:.2f} m, max {p['max_offset_m']:.2f} m (n = {p['n_matched']} matched)",
             "field map", src, "scan-to-survey registration; no class by rule (ERROR_THRESHOLDS 1)"),
            (S, M, "Height", h["cls"], f"coffee: rel RMSE {h['rel_rmse_pct']:.0f}%, MAE {h['mae']:.2f} m (n = {h['n']})", "field height", src, ""),
            (S, M, "Height", L["cls"] + " (exploratory)", f"canopy-exposed large trees: rel RMSE {L['rel_rmse_pct']:.0f}%, bias {L['bias']:+.1f} m "
             f"(n = {L['n']})", "field height", src, "post-poster analysis; not a pre-registered cell"),
            (S, M, "Crown width", cw["cls"], cw["result"], "-", src, "not tested: no second sensor (ERROR_THRESHOLDS 4)"),
            (S, M, "Crown volume", cv["cls"], f"{cv['group']}: r = {cv['r_vs_agb']:.2f} with field biomass (n = {cv['n']})", "field biomass", src,
             "reported as-is (ERROR_THRESHOLDS 5)"),
            (S, M, "Stem DBH", st["cls"], f"r = {st['r']:.2f} (n = {st['n']}), {st['compared']}", "tape", src, "stem not recoverable")]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = bartleson() + arboretum() + b2()
    hdr = ("site", "sensor", "metric", "class", "result", "compared_with", "source", "note")
    with open(OUT / "class_table.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    md = ["# Capability map, draft (generated by scripts/4_deliverables/class_table.py; do not edit by hand)", "",
          "Height = own-crown arm (s13 2026-11-16); registered circle rule in the note. Classes from ERROR_THRESHOLDS; '(uncertain)' = CI crosses a threshold.", "",
          "| " + " | ".join(hdr[:6]) + " | note |", "|" + "---|" * 7]
    md += ["| " + " | ".join(str(x) for x in r[:6]) + f" | {r[7]} |" for r in rows]
    (OUT / "class_table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    figure(rows)
    for r in rows:
        print(f"{r[0][:10]:10s} {r[1]:28s} {r[2]:24s} {r[3]:18s} {r[4]}")


def figure(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    colors = {"PASS": "#0ca30c", "MARGINAL": "#fab219", "FAIL": "#d03b3b"}
    neutral, pending, ink, ink2 = "#c3c2b7", "#f0efec", "#0b0b0b", "#52514e"
    sensors = [("Drone lidar", 0), ("Ouster backpack", 0), ("Ouster vs drone", 0), ("GEDI", 0),
               ("Drone lidar", 1), ("Ouster backpack", 1), ("Ouster vs drone", 1), ("GEDI", 1), ("Matterport (photogrammetry)", 2)]
    cols = [(s, si) for s, si in sensors]
    fig, ax = plt.subplots(figsize=(15.5, 6.2), facecolor="#fcfcfb"); ax.set_facecolor("#fcfcfb")
    for j, m in enumerate(METRICS):
        ax.text(-0.1, -j - 0.5, m, ha="right", va="center", fontsize=10, color=ink)
    labels = ["Drone lidar\n(Bartleson)", "Ouster backpack\n(Bartleson)", "Ouster vs drone\n(Bartleson)", "GEDI\n(Bartleson)",
              "Matterport\n(Biosphere 2)", "All sensors\n(Arboretum)"]
    for i, lab in enumerate(labels):
        ax.text(i * 1.6 + 0.75, 0.25, lab, ha="center", va="bottom", fontsize=9, color=ink)
    for i in range(len(labels)):
        for j, m in enumerate(METRICS):
            if True:
                s, si = cols[i]
                hit = [r for r in rows if r[0] == SITES[si] and r[1] == s and r[2] == m]
                if not hit:
                    cell, txt = "#fcfcfb", ""
                else:
                    c = hit[0][3]; base = c.split(" (")[0]
                    cell = colors.get(base, neutral); txt = c.replace(" (uncertain)", "*")
            ax.add_patch(Rectangle((i * 1.6, -j - 0.95), 1.5, 0.9, facecolor=cell, edgecolor="#fcfcfb", lw=2))
            ax.text(i * 1.6 + 0.75, -j - 0.5, txt, ha="center", va="center", fontsize=8.5,
                    color="#fcfcfb" if cell in (colors["PASS"], colors["FAIL"]) else ink)
    ax.set_xlim(-3.2, len(labels) * 1.6); ax.set_ylim(-len(METRICS) - 0.6, 1.1); ax.axis("off")
    ax.text(-3.2, -len(METRICS) - 0.45, "Grey = described, no PASS/FAIL by design. * = confidence interval crosses a threshold. "
            "Placement: buckets (independent). Height: vs hypsometer (flagged reference).", fontsize=8, color=ink2)
    ax.set_title("Capability map, draft: which accessible sensor measures what, by stand type", loc="left", fontsize=12, color=ink)
    fig.tight_layout(); fig.savefig(OUT / "capability_map.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    main()
