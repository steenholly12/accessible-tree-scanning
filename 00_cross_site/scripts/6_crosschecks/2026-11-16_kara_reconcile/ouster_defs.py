"""Per-tree Ouster height under alternative top definitions (diagnostic for the Kara comparison)."""
import sys, json, csv, math, statistics as st
from pathlib import Path
import numpy as np
sys.path.insert(0, r"<REPO>\00_cross_site\scripts"); import slo_common as sc
site = sys.argv[1]; base = Path(sys.argv[2]); out = sys.argv[3]
R = sc.site_value(site, "height_radius_m")
trees = [t for t in sc.field_trees(site) if np.isfinite(t["h_field"]) and np.isfinite(t["x"])]
chm = sc.Raster(sc.site_value(site, "chm_025"))
rows = []
for d in sorted(base.glob("O*_fp*")):
    fp = str(int(d.name.split("_fp")[1]))
    P = dict(np.load(d / "ouster_normalized.npz")); reg = json.loads((d / "registration.json").read_text())
    X = P["X"] + reg["correction_east_m"]; Y = P["Y"] + reg["correction_north_m"]; H = P["H"]
    for t in [t for t in trees if t["footprint"] == fp]:
        m = (X - t["x"])**2 + (Y - t["y"])**2 <= R*R
        if m.sum() < 50: continue
        h = np.sort(H[m])
        rows.append(dict(label=t["label"], fp=fp, gt=t["h_field"], n=int(m.sum()), drone=chm.max_within(t["x"], t["y"], R),
            p995=float(np.percentile(h, 99.5)), p999=float(np.percentile(h, 99.9)), k5=float(h[-5]), k20=float(h[-20]), mx=float(h[-1])))
w = csv.DictWriter(open(out, "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def s(a, b, rr):
    e = [r[a]-r[b] for r in rr]; return "bias %+.2f RMSE %.2f" % (st.mean(e), math.sqrt(st.mean([x*x for x in e])))
print(site, "trees", len(rows), "median returns per tree", int(st.median(r["n"] for r in rows)))
for k in ["p995", "p999", "k20", "k5", "mx"]:
    print(f"  Ouster {k:5s} - drone: {s(k,'drone',rows)}   | - field: {s(k,'gt',rows)}")
print(f"  drone       - field: {s('drone','gt',rows)}")
