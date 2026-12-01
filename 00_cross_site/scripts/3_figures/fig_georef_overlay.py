"""Figure - does every placed walk sit on the drone canopy? (presentation 2026-10-28; poster)

WHY: the placement numbers (01c uncertainty, 01d bucket offsets) are abstract; this shows the same thing by eye.
One panel per walk: the drone CHM (grey), the Ouster canopy outline after 01b placement (1.5 m contour, coloured),
the Arrow buckets (+, detected = ring from 01d) and the field trees (x, with the Arrow datum shift). If the
placement were off by a tree spacing, the outline would sit on the alleys, not on the crowns.

OUTPUT: results/<site>/figures/georef_overlay.png (+ one PNG per walk in georef_overlay/)
USAGE:  py fig_georef_overlay.py --site bartleson
"""
import argparse
import csv
import json
import math

import numpy as np

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

HALF_M, RES, CANOPY_M = 22.0, 0.25, 1.5
INK, INK2, SURF, OUSTER, BUCKET = "#0b0b0b", "#52514e", "#fcfcfb", "#eb6834", "#2a78d6"


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); a = ap.parse_args()
    dirs = sc.site_dirs(a.site); out = dirs["root"] / "figures"; (out / "georef_overlay").mkdir(parents=True, exist_ok=True)
    chm = sc.Raster(str(sc.site_value(a.site, "chm_025")))
    trees = sc.field_trees(a.site)
    bpath = dirs["geo"] / "bucket_check" / "bucket_offsets.csv"
    buckets = list(csv.DictReader(open(bpath))) if bpath.exists() else []
    walks = sorted(dirs["walks"].glob("O*"))
    nc = 5; nr = math.ceil(len(walks) / nc)
    big, axs = plt.subplots(nr, nc, figsize=(3.3 * nc, 3.85 * nr), facecolor=SURF, squeeze=False)
    for ax in axs.ravel():
        ax.axis("off")
    for w, ax in zip(walks, axs.ravel()):
        reg = json.loads((w / "registration.json").read_text())
        d = np.load(w / "ouster_normalized.npz"); X, Y, H = d["X"], d["Y"], d["H"]
        cx, cy = float(np.median(X)), float(np.median(Y))
        n = int(2 * HALF_M / RES); x0, y1 = cx - HALF_M, cy + HALF_M
        c = ((X - x0) / RES).astype(int); r = ((y1 - Y) / RES).astype(int); v = (c >= 0) & (c < n) & (r >= 0) & (r < n) & (H < 8)
        O = np.zeros((n, n)); np.maximum.at(O, (r[v], c[v]), H[v])
        r0, c0 = chm.rowcol(x0, y1); r0, c0 = int(round(float(r0))), int(round(float(c0)))
        D = np.full((n, n), np.nan)
        rr0, cc0 = max(r0, 0), max(c0, 0)
        sub = chm.a[rr0:r0 + n, cc0:c0 + n]; D[rr0 - r0:rr0 - r0 + sub.shape[0], cc0 - c0:cc0 - c0 + sub.shape[1]] = sub
        ext = (x0 - cx, x0 - cx + n * RES, y1 - cy - n * RES, y1 - cy)

        for target, single in ((ax, False), (None, True)):
            if single:
                f1, t = plt.subplots(figsize=(6.4, 6.4), facecolor=SURF)
            else:
                t = target
            t.imshow(D, cmap="Greys", vmin=0, vmax=5, extent=ext, interpolation="nearest")
            t.contour(np.flipud(O) if False else O, levels=[CANOPY_M], colors=OUSTER, linewidths=0.9 if not single else 1.3,
                      extent=(ext[0], ext[1], ext[3], ext[2]), origin="upper")
            tx = [(tr["x"] - cx, tr["y"] - cy) for tr in trees if abs(tr["x"] - cx) < HALF_M and abs(tr["y"] - cy) < HALF_M]
            if tx:
                t.scatter(*zip(*tx), marker="x", s=18 if not single else 34, color=INK, lw=1.1, zorder=3)
            for b in (b for b in buckets if b["walk"] == w.name):
                bx, by = float(b["arrow_E"]) - cx, float(b["arrow_N"]) - cy
                t.plot(bx, by, "+", color=BUCKET, ms=9 if not single else 13, mew=2, zorder=4)
                if b["detected"] == "True":
                    t.add_patch(plt.Circle((bx + float(b["dE_m"]), by + float(b["dN_m"])), 0.6, fill=False, color=BUCKET, lw=1.4, zorder=4))
            t.set_xlim(ext[0], ext[1]); t.set_ylim(ext[2], ext[3]); t.set_aspect("equal"); t.axis("on")
            t.set_xticks([]); t.set_yticks([])
            nb = sum(1 for b in buckets if b["walk"] == w.name and b["detected"] == "True")
            t.set_title(f"{w.name}  r = {reg['best_r']:.2f}, ±{reg['shift_uncertainty_m']:.2f} m, "
                        f"buckets {nb}/3", fontsize=8 if not single else 11, color=INK, loc="left")
            if single:
                t.plot([ext[1] - 12, ext[1] - 2], [ext[2] + 2] * 2, color=INK, lw=2); t.text(ext[1] - 7, ext[2] + 2.6, "10 m", ha="center", fontsize=9)
                f1.tight_layout(); f1.savefig(out / "georef_overlay" / f"{w.name}.png", dpi=200); plt.close(f1)
        print(w.name, "done")
    big.suptitle("Ouster walks placed on the drone canopy (grey = drone CHM 0-5 m; orange = Ouster canopy outline at 1.5 m;\n"
                 "x = field trees; blue + = Arrow bucket, ring = bucket found in the Ouster cloud). Panels 44 m wide.",
                 fontsize=10, color=INK2)
    big.tight_layout(); big.savefig(out / "georef_overlay.png", dpi=170); plt.close(big)
    print("saved", out / "georef_overlay.png")


if __name__ == "__main__":
    main()
