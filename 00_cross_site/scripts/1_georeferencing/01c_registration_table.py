"""Step G5 - Registration as a result: how well can a GNSS-free backpack walk be placed? (PREREGISTRATION 3; NEXT_STEPS 2.3)

WHY: every Ouster number depends on where the walk sits, and the Ouster has no GNSS. Two placement methods exist:
(a) Arrow-surveyed bucket GCPs in QGIS (Kara, walk O1 only), and (b) automated rigid registration to the drone CHM
(01b, all walks). Whether (a) is good enough decides whether the backpack needs a drone at all, which drives
its cost in the cost-vs-accuracy table (PREREGISTRATION 11).

WHAT IT DOES
 1. One row per 01b walk: canopy r, heading and shift uncertainty, margin over the next distinct solution, usable.
 2. Bucket-GCP placement of O1 vs 01b (pilot compare_to_kara.json): as georeferenced, and after the Arrow
    ITRF2020 -> NAD83(2011) shift (slo_common.ARROW_TO_NAD83_*), since the buckets were surveyed with the Arrow.
 3. Classes against the s3 thresholds: PASS <= 0.60 m (Arrow 100 spec), MARGINAL <= the site ceiling.

OUTPUT: results/<site>/1_georeferencing/registration_table.csv, registration_summary.json
USAGE:  py 01c_registration_table.py --site bartleson
"""
import argparse
import csv
import json
import math

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

REG_PASS_M = 0.60
SEARCH_STEP_M = 0.25            # 01b shift grid: an uncertainty below one step is not resolvable
EDGE_M = 12.5                     # footprint radius: lever arm for the heading uncertainty
BUCKET_COMPARE = ("pilots", "2026-10-20", "O1_rigid_from_kara_leveled", "compare_to_kara.json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); a = ap.parse_args()
    dirs = sc.site_dirs(a.site); marginal = sc.site_value(a.site, "reg_marginal_m")
    rows = []
    for w in sorted(dirs["walks"].glob("O*")):
        r = json.loads((w / "registration.json").read_text())
        heading_m = EDGE_M * math.tan(math.radians(r["heading_uncertainty_deg"]))
        shift_unc = max(r["shift_uncertainty_m"], SEARCH_STEP_M)   # floor = the 01b search step (s13 2026-10-21)
        combined = math.hypot(shift_unc, heading_m)
        rows.append(dict(walk=w.name, method="01b automated (drone CHM)", canopy_r=round(r["best_r"], 3),
                         heading_deg=r["heading_deg"], heading_uncertainty_deg=round(r["heading_uncertainty_deg"], 2),
                         shift_uncertainty_m=round(shift_unc, 2), heading_at_12_5m_m=round(heading_m, 2),
                         placement_uncertainty_m=round(combined, 2), r_margin=round(r["r_margin"], 3),
                         ambiguous=r["ambiguous"], usable=r["usable_for_ouster_arms"],
                         offset_vs_01b_m="", cls=sc.classify(combined, REG_PASS_M, marginal)))

    summary = dict(site=a.site, thresholds_m=dict(pass_max=REG_PASS_M, marginal_max=marginal),
                   automated=dict(n_walks=len(rows), n_usable=sum(r["usable"] for r in rows),
                                  max_placement_uncertainty_m=max(r["placement_uncertainty_m"] for r in rows),
                                  min_r_margin=min(r["r_margin"] for r in rows)))
    bc = dirs["root"].joinpath(*BUCKET_COMPARE)
    if bc.exists():
        k = json.loads(bc.read_text())["vs_rigid_01b"]["kara_as_georef"]
        e, n = k["mean_shift_east_m"], k["mean_shift_north_m"]
        e2, n2 = e + sc.ARROW_TO_NAD83_E, n + sc.ARROW_TO_NAD83_N
        for label, off, de, dn in (("bucket GCPs, as georeferenced (ITRF2020 buckets on a NAD83 drone)", k["rms_m"], e, n),
                                   ("bucket GCPs + Arrow datum shift (OPUS)", math.hypot(e2, n2), e2, n2)):
            rows.append(dict(walk="O01_fp09", method=label, canopy_r="", heading_deg="",
                             heading_uncertainty_deg=round(k["heading_diff_deg"], 2), shift_uncertainty_m="", heading_at_12_5m_m="",
                             placement_uncertainty_m="", r_margin="", ambiguous="", usable="",
                             offset_vs_01b_m=round(off, 2), cls=sc.classify(off, REG_PASS_M, marginal)))
            summary.setdefault("bucket_gcp_O1", {})[label] = dict(offset_vs_01b_m=off, east_m=de, north_m=dn,
                                                                    cls=sc.classify(off, REG_PASS_M, marginal))
    with open(dirs["geo"] / "registration_table.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (dirs["geo"] / "registration_summary.json").write_text(json.dumps(summary, indent=2))
    for r in rows:
        print(f"{r['walk']:10s} {r['method'][:60]:60s} unc {r['placement_uncertainty_m']!s:5s} off {r['offset_vs_01b_m']!s:5s} {r['cls']}")


if __name__ == "__main__":
    main()
