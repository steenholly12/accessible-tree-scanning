"""Step G6 - Independent check of every walk placement: find the surveyed buckets in the placed Ouster cloud.

WHY: 01b places each walk by matching its canopy to the drone CHM, and 01c reports how sharply that match peaks.
Neither is an independent check: both use the drone. The Arrow-surveyed buckets are. On 2026-10-21 Kara added the
bucket survey for all ten 2026-10-13 walks (B, C, E per walk; `data/Ouster_GPS_coordinates.gpkg`); before that only
O1 had buckets. If 01b is right, each bucket seen in the placed cloud should sit on its Arrow position, within the
Arrow spec (0.30-0.60 m) plus the 01b uncertainty (0.17-0.42 m), and with no shared direction across walks.
This is the "is the georeferencing accurate?" figure, and it extends the bucket-GCP result (n = 1 walk) to n = 5+.

WHAT IT DOES
 1. Projects each bucket (WGS84 lat/lon as logged) to EPSG:6423 and applies the Arrow ITRF2020 -> NAD83(2011)
    shift (slo_common.ARROW_TO_NAD83_*), exactly as the field trees are treated.
 2. In the walk's ouster_normalized.npz (01b placement, height above Ouster ground), searches +/- SEARCH_M around
    that position for a bucket: a 0.20 m disk of returns 0.15-0.55 m above ground, with an empty ring around it
    (0.32-0.60 m) and nothing above 0.7 m on top. Score = disk density - 2 x ring density - 2 x overhead density.
 3. Accepts a detection only if it is unambiguous (rules fixed in PREREGISTRATION 13, 2026-10-21, after a look
    at O1 - post hoc, so the sensitivity block reports looser and stricter rules too):
      score >= MIN_SCORE, runner-up peak (> 0.6 m away) <= MAX_RATIO of the best, bucket top 0.35-0.60 m
      (a 5-gal bucket is 0.37 m tall; the ground surface adds noise), and not within EDGE_M of the search edge.
 4. Offset = detected position - Arrow position. Reports per bucket, per walk (mean vector = placement error
    shared by that walk's buckets; scatter = Arrow noise + any heading error), and pooled, with classes against
    PREREGISTRATION 3 (PASS <= 0.60 m, MARGINAL <= 1.10 m).
 5. Tier 2 (PREREGISTRATION 13, 2026-10-21, author): buckets next to trees are hidden by the lemon skirt and read
    short, so a not-tier-1 peak counts as tier 2 if its top is 0.20-0.60 m, score >= 2.2 and offset <= 1.2 m, each
    checked by eye (bucket_tier2_zooms.png: top + side view). Tiers are reported separately and pooled.
 6. Figure: offset vectors (one dot per bucket, coloured by walk; tier 2 hollow) + zoom panels.

OUTPUT: results/<site>/1_georeferencing/bucket_check/{bucket_offsets.csv, bucket_summary.json, *.png}
USAGE:  py 01d_bucket_gcp_check.py --site bartleson
"""
import argparse
import csv
import json
import math
import sqlite3

import numpy as np
from numpy.fft import irfft2, rfft2

import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ holds slo_common
import slo_common as sc  # noqa: E402

GPKG = sc.KARA_REPO / "data" / "Ouster_GPS_coordinates.gpkg"
SEARCH_M, RES = 2.5, 0.05
DISK_R, RING = 0.20, (0.32, 0.60)
LOW_BAND, HIGH_BAND = (0.15, 0.55), (0.7, 3.0)
MIN_SCORE, MAX_RATIO, TOP_RANGE, EDGE_M = 4.0, 0.35, (0.35, 0.60), 0.3
SENSITIVITY = {"looser (score >= 3, ratio <= 0.5)": (3.0, 0.5), "stricter (score >= 6, ratio <= 0.25)": (6.0, 0.25)}
REG_PASS_M = 0.60
T2_SCORE, T2_TOP, T2_MAX_OFF = 2.2, (0.20, 0.60), 1.2


def read_buckets():
    """Bucket label -> (lat, lon) and the accuracy fields Field Maps recorded (PREREGISTRATION 3 step 6)."""
    c = sqlite3.connect(f"file:{GPKG}?mode=ro", uri=True)
    q = ("select Tree_Label, esrignss_latitude, esrignss_longitude, esrignss_receiver, esrignss_h_rms, "
         "esrignss_fixtype, esrignss_numsats, esrignss_fixdatetime from Ouster_GPS_coordinates")
    return {r[0].strip(): dict(lat=r[1], lon=r[2], receiver=r[3], h_rms=r[4], fixtype=r[5], numsats=r[6], time=r[7])
            for r in c.execute(q)}


def _conv(a, k):
    s = (a.shape[0] + k.shape[0] - 1, a.shape[1] + k.shape[1] - 1)
    o = irfft2(rfft2(a, s) * rfft2(k, s), s); c0 = k.shape[0] // 2
    return o[c0:c0 + a.shape[0], c0:c0 + a.shape[1]]


def detect(x, y, h):
    """Bucket search in coordinates relative to the Arrow position. Returns (dx, dy, score, ratio, top, n)."""
    half = SEARCH_M + 1.0; nb = int(2 * half / RES)
    ix = ((x + half) / RES).astype(int).clip(0, nb - 1); iy = ((y + half) / RES).astype(int).clip(0, nb - 1)
    lo = (h > LOW_BAND[0]) & (h < LOW_BAND[1]); hi = (h > HIGH_BAND[0]) & (h < HIGH_BAND[1])
    L = np.zeros((nb, nb)); Hh = np.zeros((nb, nb))
    np.add.at(L, (iy[lo], ix[lo]), 1); np.add.at(Hh, (iy[hi], ix[hi]), 1)
    k = np.arange(-12, 13) * RES; rr = np.hypot(*np.meshgrid(k, k))
    disk = (rr <= DISK_R).astype(float); ring = ((rr > RING[0]) & (rr <= RING[1])).astype(float)
    score = _conv(L, disk) / disk.sum() - 2 * _conv(L, ring) / ring.sum() - 2 * _conv(Hh, disk) / disk.sum()
    inner = int(1.0 / RES); S = score[inner:-inner, inner:-inner]
    i, j = np.unravel_index(np.argmax(S), S.shape)
    cx = (np.arange(S.shape[1]) + inner + 0.5) * RES - half; cy = (np.arange(S.shape[0]) + inner + 0.5) * RES - half
    bx, by = cx[j], cy[i]
    far = np.hypot(*np.meshgrid(cx - bx, cy - by)) > 0.6
    ratio = S[far].max() / S.max() if S.max() > 0 else math.nan
    q = np.hypot(x - bx, y - by) < DISK_R
    top = float(np.percentile(h[q], 95)) if q.sum() > 5 else math.nan
    return float(bx), float(by), float(S.max()), float(ratio), top, int(q.sum())


def accepted(r, min_score=MIN_SCORE, max_ratio=MAX_RATIO):
    return (r["score"] >= min_score and r["ratio"] <= max_ratio and TOP_RANGE[0] <= r["top_m"] <= TOP_RANGE[1]
            and max(abs(r["dE_m"]), abs(r["dN_m"])) <= SEARCH_M - EDGE_M)


def tier2(r):
    return (not r["detected"] and r["score"] != "" and r["score"] >= T2_SCORE
            and T2_TOP[0] <= r["top_m"] <= T2_TOP[1] and r["offset_m"] <= T2_MAX_OFF)


def summarize(rows, marginal, key="detected"):
    det = [r for r in rows if r[key]]
    d = np.array([r["offset_m"] for r in det])
    walks = {}
    for w in sorted({r["walk"] for r in det}):
        v = np.array([(r["dE_m"], r["dN_m"]) for r in det if r["walk"] == w]); m = v.mean(0)
        walks[w] = dict(n=len(v), mean_dE_m=round(m[0], 3), mean_dN_m=round(m[1], 3),
                        mean_offset_m=round(float(np.hypot(*m)), 3),
                        scatter_m=round(float(np.sqrt(((v - m) ** 2).sum(1).mean())), 3) if len(v) > 1 else None,
                        cls=sc.classify(float(np.hypot(*m)), REG_PASS_M, marginal))
    allv = np.array([(r["dE_m"], r["dN_m"]) for r in det])
    return dict(n_buckets=len(rows), n_detected=len(det), n_walks_with_detection=len(walks),
                median_offset_m=round(float(np.median(d)), 3), rms_offset_m=round(float(np.sqrt((d ** 2).mean())), 3),
                max_offset_m=round(float(d.max()), 3), share_le_pass=round(float((d <= REG_PASS_M).mean()), 3),
                pooled_mean_vector_m=[round(float(x), 3) for x in allv.mean(0)],
                cls_rms=sc.classify(float(np.sqrt((d ** 2).mean())), REG_PASS_M, marginal), per_walk=walks)


def figures(rows, clouds, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, grid = "#0b0b0b", "#52514e", "#e4e3df"
    series = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
    det = [r for r in rows if r["detected"]]; t2 = [r for r in rows if r["tier2"]]
    walks = sorted({r["walk"] for r in det + t2}); col = {w: series[i % len(series)] for i, w in enumerate(walks)}
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": ink2, "axes.labelcolor": ink, "xtick.color": ink2,
                         "ytick.color": ink2, "axes.spines.top": False, "axes.spines.right": False})

    # 1. offset vectors
    fig, ax = plt.subplots(figsize=(5.6, 5.2), facecolor="#fcfcfb"); ax.set_facecolor("#fcfcfb")
    for rad, lab in ((REG_PASS_M, "0.60 m PASS (Arrow spec)"), (1.10, "1.10 m MARGINAL")):
        ax.add_patch(plt.Circle((0, 0), rad, fill=False, ls="--", lw=1, color=ink2))
        ax.text(rad * 0.71 + 0.03, -rad * 0.71 - 0.03, lab, fontsize=8, color=ink2, va="top")
    ax.axhline(0, color=grid, lw=1, zorder=0); ax.axvline(0, color=grid, lw=1, zorder=0)
    for w in walks:
        v = [(r["dE_m"], r["dN_m"]) for r in det if r["walk"] == w]
        v2 = [(r["dE_m"], r["dN_m"]) for r in t2 if r["walk"] == w]
        if v:
            ax.scatter(*zip(*v), s=46, color=col[w], edgecolor="#fcfcfb", lw=1.5, zorder=3)
        if v2:
            ax.scatter(*zip(*v2), s=46, facecolor="none", edgecolor=col[w], lw=1.8, zorder=3)
        ax.scatter([], [], s=46, color=col[w], label=f"{w[:3]} ({len(v)} + {len(v2)})")
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal")
    ax.set_xlabel("East offset, cloud - Arrow (m)"); ax.set_ylabel("North offset, cloud - Arrow (m)")
    d = np.array([r["offset_m"] for r in det + t2])
    ax.set_title(f"Buckets found in the placed Ouster walks\n{len(det)} clean (filled) + {len(t2)} partly hidden (hollow), "
                 f"{len(walks)} walks:\nmedian {np.median(d):.2f} m, max {d.max():.2f} m", fontsize=10, color=ink, loc="left")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(out / "bucket_offsets.png", dpi=200); plt.close(fig)

    # 2. zoom panel per detected bucket (top view, colour = height above ground)
    n = len(det); nc = 5; nr = math.ceil(n / nc)
    fig, axs = plt.subplots(nr, nc, figsize=(2.3 * nc, 2.4 * nr), facecolor="#fcfcfb", squeeze=False)
    for a in axs.ravel():
        a.axis("off")
    for a, r in zip(axs.ravel(), det):
        x, y, h = clouds[r["bucket"]]
        k = (np.abs(x) < 1.2) & (np.abs(y) < 1.2) & (h < 1.0)
        a.scatter(x[k][::3], y[k][::3], c=h[k][::3], s=0.3, cmap="viridis", vmin=0, vmax=1.0, rasterized=True)
        a.plot(0, 0, "+", color="#e34948", ms=12, mew=2)
        a.add_patch(plt.Circle((r["dE_m"], r["dN_m"]), DISK_R, fill=False, color="#fcfcfb", lw=1.5))
        a.set_xlim(-1.2, 1.2); a.set_ylim(-1.2, 1.2); a.set_aspect("equal"); a.axis("on")
        a.set_xticks([]); a.set_yticks([])
        a.set_title(f"{r['bucket']}  {r['offset_m']:.2f} m", fontsize=9, color=ink)
    fig.suptitle("Detected buckets: points < 1 m above ground (colour = height 0-1 m), 2.4 m window. "
                 "Red + = Arrow position; white ring = detection", fontsize=9, color=ink2)
    fig.tight_layout(); fig.savefig(out / "bucket_zooms.png", dpi=170); plt.close(fig)

    # 3. tier-2 check panels: top view + side view through the detection
    fig, axs = plt.subplots(2, max(len(t2), 1), figsize=(2.4 * max(len(t2), 1), 4.6), facecolor="#fcfcfb", squeeze=False)
    for i, r in enumerate(t2):
        x, y, h = clouds[r["bucket"]]; bx, by = r["dE_m"], r["dN_m"]
        k = (np.abs(x - bx) < 1.2) & (np.abs(y - by) < 1.2) & (h > 0.12) & (h < 1.0)
        a = axs[0, i]; a.scatter(x[k], y[k], c=h[k], s=0.6, cmap="viridis", vmin=0.1, vmax=0.6, rasterized=True)
        a.plot(0, 0, "+", color="#e34948", ms=11, mew=2); a.add_patch(plt.Circle((bx, by), DISK_R, fill=False, color="#6250d6", lw=1.5))
        a.set_xlim(bx - 1.2, bx + 1.2); a.set_ylim(by - 1.2, by + 1.2); a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
        a.set_title(f"{r['bucket']}  {r['offset_m']:.2f} m", fontsize=9, color=ink)
        b = axs[1, i]; k2 = (np.abs(y - by) < 0.25) & (np.abs(x - bx) < 1.2) & (h < 1.2)
        b.scatter(x[k2] - bx, h[k2], s=0.6, c=ink, rasterized=True); b.axhline(0.37, color=ink2, ls=":", lw=1)
        b.set_xlim(-1.2, 1.2); b.set_ylim(-0.05, 1.0); b.tick_params(labelsize=7)
        b.set_title("side view; dotted = 0.37 m bucket", fontsize=7, color=ink2)
    fig.suptitle("Tier 2: partly hidden buckets (purple ring = detection, red + = Arrow)", fontsize=9, color=ink2)
    fig.tight_layout(); fig.savefig(out / "bucket_tier2_zooms.png", dpi=170); plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sc.add_site_arg(ap); ap.add_argument("--no-figures", action="store_true"); a = ap.parse_args()
    dirs = sc.site_dirs(a.site); marginal = sc.site_value(a.site, "reg_marginal_m")
    global GPKG
    name = sc.SITES[a.site].get("bucket_gpkg")
    if not name:   # 2026-11-10: e.g. the Arboretum has no buckets; the placement rests on 01b (canopy) + 01e (ground)
        print(f"{a.site}: no bucket GCPs for this site (SITES bucket_gpkg = None); bucket check skipped.")
        return
    GPKG = sc.KARA_REPO / "data" / name
    out = dirs["geo"] / "bucket_check"; out.mkdir(parents=True, exist_ok=True)
    buckets = read_buckets(); rows, clouds = [], {}
    for w in sorted(dirs["walks"].glob("O*")):
        prefix = "O%d" % int(w.name[1:3])
        mine = sorted(k for k in buckets if k[:-1] == prefix)
        if not mine:
            continue
        d = np.load(w / "ouster_normalized.npz"); X, Y, H = d["X"], d["Y"], d["H"]
        for k in mine:
            b = buckets[k]
            e, n = sc.project(a.site, b["lat"], b["lon"])
            if a.site == "bartleson":
                e += sc.ARROW_TO_NAD83_E; n += sc.ARROW_TO_NAD83_N
            m = (np.abs(X - e) < SEARCH_M + 1) & (np.abs(Y - n) < SEARCH_M + 1)
            row = dict(walk=w.name, bucket=k, arrow_E=round(e, 3), arrow_N=round(n, 3), n_cloud_pts=int(m.sum()),
                       receiver_as_logged=b["receiver"], h_rms_as_logged=b["h_rms"], time=b["time"])
            if m.sum() < 100:
                row.update(dE_m="", dN_m="", offset_m="", score="", ratio="", top_m="", detected=False, tier2=False, note="no cloud")
                rows.append(row); continue
            x, y, h = X[m] - e, Y[m] - n, H[m]
            dx, dy, s, ratio, top, npts = detect(x, y, h)
            row.update(dE_m=round(dx, 3), dN_m=round(dy, 3), offset_m=round(math.hypot(dx, dy), 3), score=round(s, 2),
                       ratio=round(ratio, 3), top_m=round(top, 3), n_disk=npts)
            row["detected"] = accepted(row); row["tier2"] = tier2(row)
            row["note"] = "tier 1" if row["detected"] else ("tier 2 (partly hidden)" if row["tier2"] else "not found")
            rows.append(row); clouds[k] = (x, y, h)
        print(f"{w.name}: " + ", ".join(f"{r['bucket']} {('%.2f m' % r['offset_m']) + ('' if r['detected'] else '(t2)') if (r['detected'] or r['tier2']) else '-'}"
                                        for r in rows if r["walk"] == w.name))

    summary = dict(site=a.site, source=str(GPKG.name),
                   rules=dict(search_m=SEARCH_M, min_score=MIN_SCORE, max_ratio=MAX_RATIO, top_range_m=TOP_RANGE,
                              edge_m=EDGE_M, arrow_shift_applied=a.site == "bartleson"),
                   thresholds_m=dict(pass_max=REG_PASS_M, marginal_max=marginal), **summarize(rows, marginal))
    for r in rows:
        r["tier1_or_2"] = bool(r["detected"] or r["tier2"])
    summary["tier2"] = {k: v for k, v in summarize(rows, marginal, "tier2").items() if k != "per_walk"}
    summary["tier1_and_2"] = summarize(rows, marginal, "tier1_or_2")
    summary["sensitivity"] = {}
    for lab, (ms, mr) in SENSITIVITY.items():
        alt = [dict(r, detected=accepted(r, ms, mr)) if r["score"] != "" else r for r in rows]
        s2 = summarize(alt, marginal)
        summary["sensitivity"][lab] = {k: s2[k] for k in ("n_detected", "median_offset_m", "rms_offset_m", "max_offset_m")}
    summary["accuracy_fields_note"] = ("Every bucket is logged as receiver 'iPhone 16e', h_rms 10 m: the Field Maps "
                                       "placeholder for the Arrow (same as the tree points), so the true Arrow accuracy "
                                       "per point is not in the export (PREREGISTRATION 3 step 6 still open).")
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "bucket_offsets.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=keys); wr.writeheader(); wr.writerows(rows)
    (out / "bucket_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("per_walk",)}, indent=1))
    print("tier 1 + 2:", {k: v for k, v in summary["tier1_and_2"].items() if k != "per_walk"})
    for w, v in summary["tier1_and_2"]["per_walk"].items():
        print(f"  {w}: n {v['n']}  mean ({v['mean_dE_m']:+.2f}, {v['mean_dN_m']:+.2f}) = {v['mean_offset_m']:.2f} m  "
              f"scatter {v['scatter_m']}  {v['cls']}")
    if not a.no_figures:
        figures(rows, clouds, out)


if __name__ == "__main__":
    main()
