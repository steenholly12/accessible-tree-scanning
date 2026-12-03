"""Poster pictures, print versions. 2026-11-16.

TWO STEPS, so the look can be changed on any machine:
  py poster_figures_print.py export   GSL ONLY (walk .npz on D:-derived results, drone clips on E:): writes the exact
                                      points each picture uses to poster_figures/pack/*.npz (+ *.json), committed.
  py poster_figures_print.py          ANY MACHINE: draws the pictures from the pack. Change colours, point sizes,
                                      fonts and labels in STYLE below and rerun. (Choosing a different tree or
                                      strip changes the points and needs `export` on the GSL machine.)

WHY: the 44 x 44 in poster needs (1) a hero picture of a real tree, (2) the side views sharp at print size, and
(3) a real top view for the "own crown" panel instead of the cartoon (NEXT_STEPS item 11). Pictures only: no number
here feeds a result. Heights quoted on the pictures come from the committed result files
(own_crown/own_crown_per_tree.csv, all_trees/height_per_tree.csv) and are re-checked against the rasters at export.

  hero_slice_glow.png / hero_slice_print.png  tree 23.1 (Arboretum plot 5): a 2 m slice through the trunk, drone +
                    walked lidar. glow = bright points for the poster's green background, print = for a light card.
  side_views_print.png   orchard (plot 10) vs Arboretum (strip through tree 5.6, plot 2), drone above / walked below
  own_crown_topview.png  tree 24.1 (field 4.0 m, plot 5): search circle picks tree 23.2's 15 m crown; own-crown rule
                    reports 24.1 as "not visible from above"
Walked-lidar points get the walk's registration correction, as in 02d (registration.json correction_east/north_m).
"""
import csv
import json
import math
import os  # noqa: E402
import sys  # noqa: E402
from pathlib import Path

import numpy as np

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402

# ============================================================== STYLE: edit here, then rerun (any machine)
STYLE = dict(
    font=["Times New Roman"],
    # one palette for the whole poster (v4, 2026-11-16: the author's Pinterest board = near-black to forest green,
    # lime accent, cream; NOT amber/teal). Everything is drawn for the dark poster background.
    # drone = lime, walked lidar = cream: they differ strongly in saturation, so they stay apart for colour-blind readers
    ink="#EEF1EA", ink2="#A7B0A2", grid="#2C3A2F", paper="#0E1510", neutral="#6F7A6C",
    drone="#A9D18E", ouster="#EDE3C4",              # "print" colours (now also on dark)
    drone_glow="#B8DC9C", ouster_glow="#F2EAD0",    # glow colours (hero tree)
    search="#EEF1EA", owncrown="#EEF1EA",           # top-view title colours
    chm_cmap=["#16211A", "#2F4A30", "#5F8240", "#A9D18E"], crown_line="#6F7A6C",
    hero_ouster_size=0.3, hero_drone_size=0.9, hero_alpha=0.55,
    side_size=0.3, side_alpha=0.6,
    side_figsize=(8.6, 4.6), top_figsize=(7.4, 3.9),   # smaller canvas = larger labels on the printed poster
    dpi=360, hero_dpi=600,                           # hero prints ~17 in tall: 600 dpi -> ~190 dpi on the poster
)
# ==========================================================================================================

HERE = Path(__file__).resolve()
OUT = HERE.parents[2] / "results" / "cross_site" / "poster_figures"
PACK = OUT / "pack"
RNG = np.random.default_rng(20261116)
SITE = "arboretum"
HERO = dict(label="23.1", fp="5")
TOPV = dict(label="24.1", fp="5", half=9.0)
SIDE = {"bartleson": "10", "arboretum": "2"}
SIDE_TREE = {"arboretum": "5.6"}                     # Arboretum strip centred on tree 5.6 (15.0 m field, own crown)
FOOT_R, HALF_THICK = 12.5, 1.0
F16 = np.float16                                     # 1 cm or better at these ranges; halves the pack


# ============================================================== export (GSL only)
def _gsl():
    sys.path.insert(0, str(HERE.parents[1]))         # scripts/ holds slo_common
    import slo_common as sc  # noqa: E402
    import run_site as rs  # noqa: E402
    return sc, rs


def _thin(idx, n):
    return idx if len(idx) <= n else np.sort(RNG.choice(idx, n, replace=False))


def export():
    sc, rs = _gsl()
    PACK.mkdir(parents=True, exist_ok=True)

    def walk_dir(site, fp):
        return next(sc.site_dirs(site)["walks"] / n for n, f, _, _, has, _ in rs.walks(site) if has and f == fp)

    def ouster(site, fp):
        d = walk_dir(site, fp); P = np.load(d / "ouster_normalized.npz"); reg = json.loads((d / "registration.json").read_text())
        return P["X"] + reg.get("correction_east_m", 0.0), P["Y"] + reg.get("correction_north_m", 0.0), P["H"]

    def drone(site, fp):
        xyz = sc.read_las_xyz(sc.drone_clip(site, fp)); dtm = sc.Raster(sc.site_value(site, "dtm"))
        r, c = dtm.rowcol(xyz[:, 0], xyz[:, 1]); r = np.clip(r.astype(int), 0, dtm.a.shape[0] - 1)
        c = np.clip(c.astype(int), 0, dtm.a.shape[1] - 1)
        return xyz[:, 0], xyz[:, 1], xyz[:, 2] - dtm.a[r, c]

    def own_rows(site):
        return list(csv.DictReader(open(sc.site_dirs(site)["analysis"] / "own_crown" / "own_crown_per_tree.csv")))

    def crown_grid(site, fp):
        L = np.load(sc.site_dirs(site)["analysis"] / "footprints" / sc.fp_dir_name(fp) / "crown_labels.npz")
        return L["crowns_drone"], float(L["wx0"]), float(L["wy0"]), float(L["res"])

    def in_mask(X, Y, G, x0, y0, res, m):
        ci = ((X - x0) // res).astype(np.int64); ri = ((y0 - Y) // res).astype(np.int64)
        ok = (ri >= 0) & (ci >= 0) & (ri < G.shape[0]) & (ci < G.shape[1])
        o = np.zeros(len(X), bool); o[ok] = m[ri[ok], ci[ok]]
        return o

    # ---- hero slice
    row = next(r for r in own_rows(SITE) if r["label"] == HERO["label"]); assert row["status"] == "own crown", row
    cid = int(row["crown_id"]); G, x0, y0, res = crown_grid(SITE, HERO["fp"])
    tree = next(t for t in sc.field_trees(SITE) if t["label"] == HERO["label"])
    OX, OY, OH = ouster(SITE, HERO["fp"]); DX, DY, DH = drone(SITE, HERO["fp"])
    so = np.flatnonzero(in_mask(OX, OY, G, x0, y0, res, G == cid) & (OH > -0.3) & (OH < 40))
    sd = np.flatnonzero(in_mask(DX, DY, G, x0, y0, res, G == cid) & (DH > -0.3) & (DH < 40))
    hz = float(max(OH[so].max(), DH[sd].max()))
    half_w = float(max(abs(OX[so] - tree["x"]).max(), abs(DX[sd] - tree["x"]).max()) + 1.5)
    ko = _thin(np.flatnonzero((np.abs(OY - tree["y"]) <= 1.0) & (np.abs(OX - tree["x"]) <= half_w) & (OH > 0.2) & (OH < hz + 1)), 600000)
    kd = np.flatnonzero((np.abs(DY - tree["y"]) <= 1.0) & (np.abs(DX - tree["x"]) <= half_w) & (DH > 0.2) & (DH < hz + 1))
    np.savez_compressed(PACK / "hero_slice.npz", ox=(OX[ko] - tree["x"]).astype(F16), oh=OH[ko].astype(F16),
                        dx=(DX[kd] - tree["x"]).astype(F16), dh=DH[kd].astype(F16))
    hero = dict(label=HERO["label"], footprint=HERO["fp"], crown_id=cid, h_field_m=float(row["h_field"]),
                h_drone_own_m=float(row["h_drone_own"]), h_ouster_own_m=float(row["ou_ivf3_max"]),
                top_m=hz, slice_half_thickness_m=1.0, slice_half_width_m=round(half_w, 2),
                n_ouster_slice=int(ko.size), n_drone_slice=int(kd.size),
                note="x = m east of the trunk; heights from own_crown_per_tree.csv (02d, adopted 2026-11-16); "
                     "walked lidar thinned at random to <= 600k points")
    (PACK / "hero_slice.json").write_text(json.dumps(hero, indent=1)); print("hero:", hero)

    # ---- side views
    side = {}
    arrays = {}
    for site in ("bartleson", "arboretum"):
        fp = SIDE[site]; cx, cy = sc.gedi_centre(site, fp)
        if site in SIDE_TREE:
            t = next(t for t in sc.field_trees(site) if t["label"] == SIDE_TREE[site]); cx, cy = t["x"], t["y"]
        for key, (X, Y, H) in (("drone", drone(site, fp)), ("ouster", ouster(site, fp))):
            mm = (np.abs(Y - cy) <= HALF_THICK) & (np.abs(X - cx) <= FOOT_R) & (H > -0.5) & (H < 40)
            k = _thin(np.flatnonzero(mm), 160000)
            arrays[f"{site}_{key}_x"] = (X[k] - cx).astype(F16); arrays[f"{site}_{key}_h"] = H[k].astype(F16)
        side[site] = dict(footprint=fp, tree=SIDE_TREE.get(site))
    np.savez_compressed(PACK / "side_views.npz", **arrays)
    (PACK / "side_views.json").write_text(json.dumps(dict(sites=side, half_thickness_m=HALF_THICK, half_length_m=FOOT_R,
                                                          note="x = m along the strip from its centre; thinned to <= 160k points per panel"), indent=1))
    print("side views:", side)

    # ---- own-crown top view
    lab, fp, half = TOPV["label"], TOPV["fp"], TOPV["half"]
    trees = [t for t in sc.field_trees(SITE) if t["footprint"] == fp and np.isfinite(t["x"])]
    t0 = next(t for t in trees if t["label"] == lab); tx, ty = t0["x"], t0["y"]
    chm = sc.Raster(str(sc.site_value(SITE, "chm_025"))); Rh = float(sc.site_value(SITE, "height_radius_m"))
    rows = {r["label"]: r for r in own_rows(SITE) if r["footprint"] == fp}
    r0, c0 = chm.rowcol(tx - half, ty + half); r0, c0 = int(math.floor(r0)), int(math.floor(c0)); n = int(round(2 * half / chm.dx))
    W = chm.a[r0:r0 + n, c0:c0 + n].copy(); wx0, wy0 = chm.x0 + c0 * chm.dx, chm.y0 - r0 * chm.dy
    h_search = chm.max_within(tx, ty, Rh)
    rr, cc = np.mgrid[0:n, 0:n]; xc = wx0 + (cc + 0.5) * chm.dx; yc = wy0 - (rr + 0.5) * chm.dy
    Wm = np.where((xc - tx) ** 2 + (yc - ty) ** 2 <= Rh ** 2, W, -np.inf); im_ = np.unravel_index(np.nanargmax(Wm), Wm.shape)
    G, gx0, gy0, gres = crown_grid(SITE, fp)
    gi = ((gy0 - yc) // gres).astype(int); gj = ((xc - gx0) // gres).astype(int)
    okg = (gi >= 0) & (gj >= 0) & (gi < G.shape[0]) & (gj < G.shape[1])
    Cw = np.zeros((n, n), np.int32); Cw[okg] = G[gi[okg], gj[okg]]
    owned = sorted({int(r["crown_id"]) for r in rows.values() if r["status"] == "own crown" and r["crown_id"]})
    crown_at_max = int(Cw[im_])
    owner = next((r for r in rows.values() if r["status"] == "own crown" and r["crown_id"] and int(r["crown_id"]) == crown_at_max), None)
    ot = next(t for t in trees if t["label"] == owner["label"]) if owner else None
    near = [t for t in trees if t["label"] != lab and abs(t["x"] - tx) < half - 0.3 and abs(t["y"] - ty) < half - 0.3]
    np.savez_compressed(PACK / "own_crown_topview.npz", chm=W.astype(np.float32), crowns=Cw,
                        trunks=np.array([[t["x"] - tx, t["y"] - ty] for t in near], np.float32))
    top = dict(label=lab, footprint=fp, half_m=half, h_field_m=t0["h_field"], height_radius_m=Rh,
               extent=[wx0 - tx, wx0 + n * chm.dx - tx, wy0 - n * chm.dy - ty, wy0 - ty],
               search_circle_height_m=round(h_search, 3),
               search_max_at_m=[round(float(xc[im_] - tx), 3), round(float(yc[im_] - ty), 3)],
               crown_at_search_max=crown_at_max, owned_crowns=owned,
               owner=dict(label=owner["label"], h_field_m=float(owner["h_field"]), h_drone_own_m=float(owner["h_drone_own"]),
                          xy=[ot["x"] - tx, ot["y"] - ty]) if owner else None,
               own_crown_status=rows[lab]["status"] if lab in rows else None,
               note="chm = drone 0.25 m CHM window centred on the tree; crowns = 04's drone crown ids on the same grid; "
                    "registered height in all_trees/height_per_tree.csv (24.1: 15.002 m)")
    (PACK / "own_crown_topview.json").write_text(json.dumps(top, indent=1)); print("top view:", top)


# ============================================================== render (any machine)
def _load(name):
    return np.load(PACK / f"{name}.npz"), json.loads((PACK / f"{name}.json").read_text())


def render_hero():
    S = STYLE; P, meta = _load("hero_slice"); hw, hz = meta["slice_half_width_m"], meta["top_m"]
    for name, (dc, oc) in (("hero_slice_glow.png", (S["drone_glow"], S["ouster_glow"])),
                           ("hero_slice_print.png", (S["drone"], S["ouster"]))):
        fig, ax = plt.subplots(figsize=(6, 7.5)); fig.patch.set_alpha(0); ax.set_axis_off()
        ax.scatter(P["ox"].astype(float), P["oh"].astype(float), s=S["hero_ouster_size"], c=oc, alpha=S["hero_alpha"], lw=0, rasterized=True)
        ax.scatter(P["dx"].astype(float), P["dh"].astype(float), s=S["hero_drone_size"], c=dc, alpha=S["hero_alpha"], lw=0, rasterized=True)
        ax.set_aspect("equal"); ax.set_ylim(0, hz + 0.5); ax.set_xlim(-hw, hw)
        fig.savefig(OUT / name, dpi=S["hero_dpi"], transparent=True, bbox_inches="tight"); plt.close(fig)


def render_side():
    S = STYLE; P, meta = _load("side_views")
    fig, axs = plt.subplots(2, 2, figsize=S["side_figsize"], sharex="col"); fig.patch.set_alpha(0)
    titles = {"bartleson": "Lemon Orchard (Trees ~4 m)",   # v1.17: plain title case
              "arboretum": "Arboretum (Canopy to 24 m)"}
    for j, site in enumerate(("bartleson", "arboretum")):
        info = meta["sites"][site]
        for i, (key, name, col) in enumerate((("drone", "Drone Lidar, From Above", S["drone"]),
                                            ("ouster", "Backpack Lidar, From Below", S["ouster"]))):
            ax = axs[i, j]; ax.set_facecolor("none"); ax.grid(color=S["grid"], lw=0.6); ax.set_axisbelow(True)
            ax.tick_params(labelsize=15, colors=S["ink2"], length=0)
            for s in ax.spines.values():
                s.set_visible(False)
            ax.scatter(P[f"{site}_{key}_x"].astype(float), P[f"{site}_{key}_h"].astype(float), s=S["side_size"], c=col,
                       lw=0, alpha=S["side_alpha"], rasterized=True)
            ax.set_ylim(-0.5, 7 if site == "bartleson" else 28); ax.set_xlim(-FOOT_R, FOOT_R)
            ax.text(0.01, 0.97, name, transform=ax.transAxes, va="top", fontsize=17, color=S["ink"], fontweight="bold")
            if j == 0:
                ax.set_ylabel("Height (m)", fontsize=16, color=S["ink2"])
        axs[0, j].set_title(titles[site], fontsize=19, color=S["ink"], loc="left", fontweight="bold")
        where = f"tree {info['tree']}, plot {info['footprint']}" if info["tree"] else f"plot {info['footprint']}"
        axs[1, j].set_xlabel("Distance Along the Strip (m)", fontsize=16, color=S["ink2"])
    fig.tight_layout(); fig.savefig(OUT / "side_views_print.png", dpi=S["dpi"], transparent=True); plt.close(fig)


def render_topview():
    S = STYLE; P, m = _load("own_crown_topview"); W, Cw, trunks = P["chm"], P["crowns"], P["trunks"]
    lab, half, Rh, ext = m["label"], m["half_m"], m["height_radius_m"], m["extent"]
    n = W.shape[0]; xs = np.linspace(ext[0], ext[1], n, endpoint=False) + (ext[1] - ext[0]) / n / 2
    ys = np.linspace(ext[3], ext[2], n, endpoint=False) - (ext[3] - ext[2]) / n / 2
    mx, my = m["search_max_at_m"]; owner = m["owner"]; ids_w = [i for i in np.unique(Cw) if i > 0]
    vmax = float(np.nanpercentile(W, 99.5)) * 1.15
    fig, axs = plt.subplots(1, 2, figsize=S["top_figsize"]); fig.patch.set_alpha(0)
    box = dict(boxstyle="square,pad=0.35", fc=S["paper"], ec="none", alpha=0.92)  # square, dark (v4)
    for k, ax in enumerate(axs):
        ax.imshow(np.where(np.isfinite(W) & (W > 0.3), W, np.nan), extent=ext, cmap=S["chm_cmap"], vmin=0, vmax=vmax,
                  interpolation="nearest")
        for cid in ids_w:
            ax.contour(xs, ys, (Cw == cid).astype(float), levels=[0.5], colors=S["crown_line"], linewidths=0.7, zorder=3)
        ax.set_xlim(-half, half); ax.set_ylim(-half, half); ax.set_aspect("equal")
        ax.tick_params(labelsize=8, colors=S["ink2"], length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xlabel(f"m east of tree {lab}", fontsize=8.5, color=S["ink2"])
        ax.scatter(trunks[:, 0], trunks[:, 1], s=14, c=S["ink"], lw=0, zorder=4)
        if k == 0:
            ax.add_patch(Circle((0, 0), Rh, fill=False, ec=S["search"], lw=2.0, ls=(0, (5, 3)), zorder=5))
            ax.scatter([mx], [my], marker="x", s=70, c=S["search"], lw=2.4, zorder=6)
            ax.scatter([0], [0], s=60, facecolor=S["paper"], edgecolor=S["search"], lw=2.0, zorder=6)
            ax.annotate(f"highest point in the circle: {m['search_circle_height_m']:.1f} m\n(a neighbour's crown)", (mx, my),
                        xytext=(0.03, 0.04), textcoords="axes fraction", fontsize=9, color=S["ink"], bbox=box,
                        arrowprops=dict(arrowstyle="-", color=S["search"], lw=1.2), zorder=7)
            ax.set_title(f"Search circle: tree {lab} ({m['h_field_m']:.1f} m) reads {m['search_circle_height_m']:.1f} m",
                         fontsize=10.5, color=S["search"], loc="left", fontweight="bold")
            ax.set_ylabel(f"m north of tree {lab}", fontsize=8.5, color=S["ink2"])
        else:
            for cid in ids_w:
                if cid in m["owned_crowns"]:
                    msk = (Cw == cid).astype(float)
                    ax.contour(xs, ys, msk, levels=[0.5], colors=S["paper"], linewidths=3.6, zorder=4)
                    ax.contour(xs, ys, msk, levels=[0.5], colors=S["ink"], linewidths=1.6, zorder=4)
            if owner:
                ax.annotate(f"tree {owner['label']} ({owner['h_field_m']:.1f} m)\nowns this crown", tuple(owner["xy"]),
                            xytext=(0.62, 0.86), textcoords="axes fraction", fontsize=9, color=S["ink"], bbox=box,
                            arrowprops=dict(arrowstyle="-", color=S["ink"], lw=1.2), zorder=7)
            ax.scatter([0], [0], s=60, facecolor=S["paper"], edgecolor=S["ink"], lw=2.0, zorder=6)
            ax.annotate(f"tree {lab}: no crown of its own\n→ reported \"not visible from above\"", (0, 0),
                        xytext=(0.03, 0.04), textcoords="axes fraction", fontsize=9, color=S["ink"], bbox=box,
                        arrowprops=dict(arrowstyle="-", color=S["ink"], lw=1.2), zorder=7)
            ax.set_title("Own crown: each crown belongs to one trunk", fontsize=10.5, color=S["owncrown"], loc="left",
                         fontweight="bold")
            ax.set_yticklabels([])
    fig.legend(handles=[Line2D([], [], color=S["crown_line"], lw=0.9, label="drone crown outlines"),
                        Line2D([], [], color=S["ink"], lw=1.8, label="crown owned by a surveyed tree"),
                        Line2D([], [], marker="o", ls="", color=S["ink"], ms=4, label="surveyed trunks")],
               loc="lower center", ncol=3, frameon=False, fontsize=8.5, labelcolor=S["ink"])
    fig.subplots_adjust(left=0.07, right=0.92, top=0.91, bottom=0.15, wspace=0.06)
    cax = fig.add_axes((0.935, 0.30, 0.012, 0.5))
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(0, vmax), cmap=S["chm_cmap"]), cax=cax)
    cb.set_label("drone canopy height (m)", fontsize=8.5, color=S["ink2"]); cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=S["ink2"], length=0)
    fig.savefig(OUT / "own_crown_topview.png", dpi=S["dpi"], transparent=True); plt.close(fig)


def render_tools():
    """Line illustrations of the four tools (no data; same ink, accents = sensor colours)."""
    from matplotlib.patches import FancyBboxPatch, Ellipse, Polygon, Rectangle
    S = STYLE; ink, lw = S["ink"], 2.4

    def canvas():
        fig, ax = plt.subplots(figsize=(4, 3.2)); fig.patch.set_alpha(0); ax.set_axis_off()
        ax.set_xlim(0, 10); ax.set_ylim(0, 8); ax.set_aspect("equal")
        ax.plot([0.6, 9.4], [0.6, 0.6], color=ink, lw=1.2)                       # ground
        return fig, ax

    def tree(ax, x, s=1.0, col=None):
        ax.plot([x, x], [0.6, 0.6 + 1.1 * s], color=ink, lw=lw * 0.7)
        ax.add_patch(Ellipse((x, 0.6 + 1.6 * s), 1.2 * s, 1.3 * s, fc=col or "none", ec=ink, lw=lw * 0.7))

    def save(fig, name):
        fig.savefig(OUT / f"tool_{name}.png", dpi=S["dpi"], transparent=True, bbox_inches="tight"); plt.close(fig)

    # 3-D camera on a tripod
    fig, ax = canvas()
    for x2 in (3.3, 6.7, 5.0):
        ax.plot([5, x2], [3.9, 0.6], color=ink, lw=lw)
    ax.add_patch(FancyBboxPatch((4.0, 3.9), 2.0, 3.4, boxstyle="round,pad=0.12", fc=S["paper"], ec=ink, lw=lw))
    for yy in (4.7, 5.6, 6.5):
        ax.add_patch(Ellipse((5, yy), 0.62, 0.62, fc=S["neutral"], ec=ink, lw=lw * 0.8))
    tree(ax, 8.3, 1.0); tree(ax, 1.6, 0.8)
    save(fig, "camera")

    # walked lidar backpack
    fig, ax = canvas()
    ax.add_patch(Ellipse((4.4, 6.25), 0.85, 0.85, fc=S["paper"], ec=ink, lw=lw))
    ax.plot([4.4, 4.3], [5.8, 3.6], color=ink, lw=lw)                            # torso
    ax.plot([4.3, 3.5], [3.6, 0.65], color=ink, lw=lw); ax.plot([4.3, 5.2], [3.6, 0.65], color=ink, lw=lw)
    ax.plot([4.4, 3.6], [5.3, 4.0], color=ink, lw=lw); ax.plot([4.4, 5.0], [5.3, 4.1], color=ink, lw=lw)
    ax.add_patch(FancyBboxPatch((4.75, 3.9), 0.9, 1.8, boxstyle="round,pad=0.08", fc=S["ouster"], ec=ink, lw=lw))
    ax.plot([5.2, 5.2], [5.8, 7.25], color=ink, lw=lw)                           # mast
    ax.add_patch(FancyBboxPatch((4.85, 7.25), 0.7, 0.45, boxstyle="round,pad=0.05", fc=S["ouster"], ec=ink, lw=lw))
    for ang in (-35, -12, 12, 35, 160, 185, 205):
        a = np.radians(ang); ax.plot([5.2, 5.2 + 3.2 * np.cos(a)], [7.47, 7.47 + 1.6 * np.sin(a)], color=S["ouster"],
                                     lw=1.2, ls=(0, (3, 3)), alpha=0.8)
    tree(ax, 8.4, 1.6); tree(ax, 1.3, 1.3)
    save(fig, "backpack")

    # drone lidar
    fig, ax = canvas()
    ax.add_patch(Polygon([[5, 4.3], [2.6, 0.62], [7.4, 0.62]], closed=True, fc=S["drone"], ec="none", alpha=0.18))
    ax.plot([5, 2.6], [4.3, 0.62], color=S["drone"], lw=1.2, ls=(0, (3, 3))); ax.plot([5, 7.4], [4.3, 0.62], color=S["drone"], lw=1.2, ls=(0, (3, 3)))
    ax.add_patch(FancyBboxPatch((4.1, 5.2), 1.8, 0.75, boxstyle="round,pad=0.1", fc=S["paper"], ec=ink, lw=lw))
    for x2 in (2.2, 7.8):
        ax.plot([5, x2], [5.6, 6.2], color=ink, lw=lw); ax.plot([x2, x2], [6.2, 6.55], color=ink, lw=lw)
        ax.add_patch(Ellipse((x2, 6.6), 2.0, 0.28, fc=S["paper"], ec=ink, lw=lw * 0.8))
    ax.add_patch(FancyBboxPatch((4.6, 4.35), 0.8, 0.6, boxstyle="round,pad=0.05", fc=S["drone"], ec=ink, lw=lw))
    ax.plot([4.3, 4.0], [5.1, 4.4], color=ink, lw=lw); ax.plot([5.7, 6.0], [5.1, 4.4], color=ink, lw=lw)
    tree(ax, 4.2, 1.0); tree(ax, 5.8, 1.2); tree(ax, 8.8, 0.9); tree(ax, 1.2, 0.9)
    save(fig, "drone")

    # GEDI on the space station
    fig, ax = canvas()
    for xx in (2.6, 5.0, 7.4):
        ax.plot([5, xx], [6.1, 0.85], color=S["neutral"], lw=1.2, ls=(0, (3, 3)))
        ax.add_patch(Ellipse((xx, 0.75), 1.3, 0.3, fc=S["grid"], ec=S["neutral"], lw=1.2))
    ax.add_patch(FancyBboxPatch((4.3, 6.0), 1.4, 0.9, boxstyle="round,pad=0.06", fc=S["paper"], ec=ink, lw=lw))
    ax.plot([0.8, 9.2], [6.45, 6.45], color=ink, lw=lw)
    for x0 in (1.0, 6.6):
        ax.add_patch(Rectangle((x0, 6.6), 2.4, 1.0, fc=S["neutral"], ec=ink, lw=lw * 0.8))
        ax.add_patch(Rectangle((x0, 5.3), 2.4, 1.0, fc=S["neutral"], ec=ink, lw=lw * 0.8))
        for k in (0.8, 1.6):
            ax.plot([x0 + k, x0 + k], [6.6, 7.6], color=ink, lw=0.8); ax.plot([x0 + k, x0 + k], [5.3, 6.3], color=ink, lw=0.8)
    save(fig, "gedi")


def main():
    plt.rcParams["font.family"] = STYLE["font"]
    if isinstance(STYLE["chm_cmap"], list):
        from matplotlib.colors import LinearSegmentedColormap
        STYLE["chm_cmap"] = LinearSegmentedColormap.from_list("poster_chm", STYLE["chm_cmap"])
    if sys.argv[1:2] == ["export"]:
        export()
    render_hero(); render_side(); render_topview(); render_tools()
    print("->", OUT)


if __name__ == "__main__":
    main()
