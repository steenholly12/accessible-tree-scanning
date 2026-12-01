"""Arboretum prep - choose the drone/Ouster crown segmentation settings BEFORE any Arboretum Ouster result exists.

WHY (NEXT_STEPS 2.1, PREREGISTRATION 6 + 13): the crown arm segments both sensors with the same port of Kara
Davis's lidR workflow (04_crown_agreement.py). Its settings were made for 3-4 m lemons (window 5 m, crown cap 10 m)
and are checked against Kara's Bartleson crowns. The Arboretum has 6.7 m median crowns, 20+ m redwoods and no Kara
Dalponte run, so the settings must be set by a rule and checked another way, and logged in s13 before running.

RULE TESTED: scale the size parameters by the ratio of median crown diameters (Arboretum 6.73 m / Bartleson
4.37 m = 1.54; both from ERROR_THRESHOLDS 1). The ratio parameters (th_seed, th_cr) and smoothing are unchanged.

WHAT IS LOOKED AT (drone CHM only; no Ouster data, no field trees, so no capability-map cell is touched):
  - number of treetops and crown sizes (median equivalent-area diameter vs the 6.73 m reference);
  - over-segmentation proxy (Kara's diagnostic): neighbouring treetops closer than half the median crown diameter
    whose crowns touch and whose saddle is < 1 m below the lower top;
  - slivers (< 3 m2) and crowns that hit the max_cr cap (under-segmentation sign);
  - a quicklook per setting. Field-tree detection is NOT used to pick settings: it is a capability-map cell.

INPUT: Rasters/arb_chm_0.25m_clipped.tif (SharePoint), aggregated to 0.5 m by cell maximum (the grid Kara's
Bartleson segmentation used). OUTPUT: 03_arboretum/results/0_prep/segmentation_check/{summary.json, *.png}
USAGE: py arboretum_segmentation_check.py
"""
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("crown04", HERE.parent / "2_analysis" / "04_crown_agreement.py")
C4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(C4)

REF_CROWN_D = {"bartleson": 4.37, "arboretum": 6.73}          # ERROR_THRESHOLDS 1 (median crown diameters)
SCALE = REF_CROWN_D["arboretum"] / REF_CROWN_D["bartleson"]
SETTINGS = {
    "A_bartleson_unchanged": dict(ws=5.0, hmin=2.0, th_tree=2.0, max_cr=10.0),
    "B_scaled_x1.54": dict(ws=round(5.0 * SCALE, 2), hmin=2.0, th_tree=2.0, max_cr=round(10.0 * SCALE, 1)),
    "C_kara_current_scaled": dict(ws=round(4.25 * SCALE, 2), hmin=2.0, th_tree=2.0, max_cr=round(10.0 * SCALE, 1)),
}
OVERSEG_PROM_M = 1.0      # Kara's os_min_prom
SLIVER_M2 = 3.0           # Kara's os_min_area


def aggregate_max(a, f=2):
    r, c = (a.shape[0] // f) * f, (a.shape[1] // f) * f
    b = a[:r, :c].reshape(r // f, f, c // f, f)
    with np.errstate(invalid="ignore"):
        out = np.nanmax(np.where(np.isfinite(b), b, -np.inf), axis=(1, 3))
    out[np.isinf(out)] = np.nan
    return out


def run(chm, res, s):
    C4.TH_TREE, C4.MAX_CR_M = s["th_tree"], s["max_cr"]
    sm = C4.focal_median(chm); tops = C4.lmf(sm, res, ws=s["ws"], hmin=s["hmin"]); cr = C4.dalponte2016(sm, tops, res)
    ids, area_px = np.unique(cr[cr > 0], return_counts=True); area = area_px * res * res
    diam = 2 * np.sqrt(area / math.pi)
    # crowns stopped by the cap: dalponte2016 grows a cell only if |row - seed row| < max_cr and |col - seed col| < max_cr
    # (pixels), so a capped crown has a cell exactly max_cr - 1 from its seed in rows or columns
    cap_px = math.ceil(s["max_cr"] / res); at_cap = 0
    for k in ids:
        rr, cc = np.nonzero(cr == k); r0, c0 = tops[k - 1]
        if np.abs(rr - r0).max() >= cap_px - 1 or np.abs(cc - c0).max() >= cap_px - 1:
            at_cap += 1
    # over-segmentation proxy: touching neighbour crowns, tops close, shallow saddle
    T = np.array(tops); H = sm[T[:, 0], T[:, 1]]; near = 0.5 * REF_CROWN_D["arboretum"] / res
    pairs = set()
    for a2, b2 in ((cr[:, :-1], cr[:, 1:]), (cr[:-1, :], cr[1:, :])):
        m = (a2 > 0) & (b2 > 0) & (a2 != b2)
        pairs |= {(min(x, y), max(x, y)) for x, y in zip(a2[m], b2[m])}
    suspect = 0
    for i, j in pairs:
        d = math.hypot(*(T[i - 1] - T[j - 1]))
        if d > near:
            continue
        r0, c0 = T[i - 1]; r1, c1 = T[j - 1]; n = int(max(abs(r1 - r0), abs(c1 - c0))) + 1
        line = sm[np.linspace(r0, r1, n).round().astype(int), np.linspace(c0, c1, n).round().astype(int)]
        if min(H[i - 1], H[j - 1]) - np.nanmin(line) < OVERSEG_PROM_M:
            suspect += 1
    return sm, tops, cr, dict(settings=s, n_treetops=len(tops), n_crowns=int(len(ids)),
                              crown_diam_median_m=float(np.median(diam)), crown_diam_p10_p90_m=[float(np.percentile(diam, 10)), float(np.percentile(diam, 90))],
                              treetop_height_median_m=float(np.median(H)), slivers_pct=float(100 * np.mean(area < SLIVER_M2)),
                              at_max_cr_pct=float(100 * at_cap / max(len(ids), 1)), touching_pairs=len(pairs),
                              overseg_suspect_pairs=suspect, overseg_suspect_pct_of_crowns=float(100 * suspect / max(len(ids), 1)))


def quicklook(path, sm, tops, cr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 9 * sm.shape[0] / sm.shape[1]), facecolor="#fcfcfb")
    ax.imshow(sm, cmap="Greys_r", vmin=0, vmax=np.nanpercentile(sm, 99))
    edge = np.zeros(cr.shape, bool)             # a crown cell is an edge if any 4-neighbour has another label
    edge[:, 1:] |= cr[:, 1:] != cr[:, :-1]; edge[:, :-1] |= cr[:, :-1] != cr[:, 1:]
    edge[1:, :] |= cr[1:, :] != cr[:-1, :]; edge[:-1, :] |= cr[:-1, :] != cr[1:, :]
    ax.imshow(np.ma.masked_where(~(edge & (cr > 0)), edge), cmap="autumn", alpha=0.9, interpolation="nearest")
    T = np.array(tops); ax.scatter(T[:, 1], T[:, 0], s=4, c="#2a7de1")
    ax.set_axis_off(); fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def main():
    out = sc.SITE_RESULTS["arboretum"] / "0_prep" / "segmentation_check"; out.mkdir(parents=True, exist_ok=True)
    R = sc.Raster(sc.SITES["arboretum"]["chm_025"]); chm = aggregate_max(R.a.astype(float)); res = R.dx * 2
    summ = dict(input=str(Path(sc.SITES["arboretum"]["chm_025"]).name), grid_m=res, crown_ratio=SCALE, results={})
    for name, s in SETTINGS.items():
        sm, tops, cr, d = run(chm, res, s); summ["results"][name] = d; quicklook(out / f"{name}.png", sm, tops, cr)
        print(f"{name:24s} ws {s['ws']:5.2f} max_cr {s['max_cr']:5.1f} | tops {d['n_treetops']:4d}  crown D median "
              f"{d['crown_diam_median_m']:.2f} m (p10-p90 {d['crown_diam_p10_p90_m'][0]:.1f}-{d['crown_diam_p10_p90_m'][1]:.1f})  "
              f"slivers {d['slivers_pct']:.1f}%  at cap {d['at_max_cr_pct']:.1f}%  overseg suspects {d['overseg_suspect_pct_of_crowns']:.1f}%")
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
