#!/usr/bin/env python3
"""
Large-tree biomass / carbon / volume from the Biosphere 2 rainforest photogrammetric scan.

Two questions:
  A. Why does the survey grid not let us find every tree?  (detection vs occlusion)
  B. For the LARGE trees, can biomass / carbon / crown volume be recovered from the
     point cloud crown geometry, validated against field-measured DBH?

Method:
  - Reuse the prior survey-anchored crown metrics (crown_metrics.csv, all_trees_located.csv,
    canopy_crown_metrics.csv from large_trees_2026-08-06).
  - Crown-geometry allometry (remotely sensible H, crown diameter CD):
      Jucker et al. 2017 GCB (angiosperm):
        AGB_kg   = 0.016 * (H*CD)^2.013 * exp(0.204^2/2)
        DBH_pred = 0.557 * (H*CD)^0.809 * exp(0.056^2/2)
  - Field-truth biomass (validation reference): Chave et al. 2014 GCB pantropical
        AGB_kg = 0.0673 * (rho * DBH^2 * H)^0.976     (rho = basic wood density g/cm^3)
  - Carbon = 0.47 * AGB (IPCC default).
  - Crown VOLUME: direct 3-D convex hull of the crown points extracted from
    rainforest_proxy_45M.laz for the canopy-exposed trees.

Run: /opt/pointcloud/bin/python analyze_large_tree_biomass.py
"""
import csv, json, glob, os, math
import numpy as np

OUT   = "/home/qim-group/Documents/HS_pt.2/03_DATA/large_tree_biomass_2026-08-08"
FIG   = f"{OUT}/figures"; RES = f"{OUT}/results"
LT    = "/home/qim-group/Documents/HS_pt.2/03_DATA/large_trees_2026-08-06"
PROXY = "/data/talps_work/rainforest_proxy_45M.laz"

# ---- allometry constants (verified from primary sources this session) -------------
J_AGB_a, J_AGB_b, J_AGB_s = 0.016, 2.013, 0.204     # Jucker 2017 angiosperm AGB
J_D_a,   J_D_b,   J_D_s   = 0.557, 0.809, 0.056     # Jucker 2017 stem-diameter
CHAVE_a, CHAVE_b          = 0.0673, 0.976            # Chave 2014 pantropical
RHO_DEFAULT = 0.60                                   # basic wood density g/cm^3 (pantropical mean; AGB ~ rho^0.976)
CARBON_FRAC = 0.47
CANOPY_H    = 8.0                                    # field height (m) defining a canopy-forming tree (project convention)

def jucker_agb(H, CD):  return J_AGB_a*(H*CD)**J_AGB_b*math.exp(J_AGB_s**2/2)
def jucker_dbh(H, CD):  return J_D_a  *(H*CD)**J_D_b  *math.exp(J_D_s**2/2)
def chave_agb(rho,D,H): return CHAVE_a*(rho*D*D*H)**CHAVE_b

def pear(x, y):
    x=np.asarray(x,float); y=np.asarray(y,float); m=np.isfinite(x)&np.isfinite(y)
    if m.sum()<3: return float('nan'), int(m.sum())
    return float(np.corrcoef(x[m],y[m])[0,1]), int(m.sum())

def rd(path):
    for p in (f"{LT}/{path}", f"{LT}/results/{path}"):
        if os.path.exists(p): return list(csv.DictReader(open(p)))
    raise FileNotFoundError(path)

# ================================================================= PART A
def part_A():
    rows = rd("all_trees_located.csv")
    layers = {}
    fh, ct = [], []
    for r in rows:
        lay = r["layer"].split(" (")[0]
        layers.setdefault(lay, []).append(r)
        try:
            f=float(r["field_height_m"]); c=float(r["cloud_canopy_top_m"])
            fh.append(f); ct.append(c)
        except: pass
    fh=np.array(fh); ct=np.array(ct)
    # a tree is "canopy-exposed" if its own field height reaches near the local canopy top
    exposed = fh >= 0.7*ct
    r_all,_ = pear(fh, ct)
    tall = fh>=CANOPY_H
    r_tall,_ = pear(fh[tall], ct[tall])
    summ = {
        "n_trees": len(rows),
        "layer_counts": {k:len(v) for k,v in sorted(layers.items())},
        "n_field_ge_8m_canopy_forming": int(tall.sum()),
        "pct_canopy_forming": round(100*tall.sum()/len(fh),1),
        "r_fieldH_vs_cloudTop_all": round(r_all,3),
        "r_fieldH_vs_cloudTop_tall_only": round(r_tall,3),
        "median_field_height_m": round(float(np.median(fh)),2),
        "frac_selfvisible_fieldH_ge_0.7xcloudtop": round(float(exposed.mean()),3),
    }
    # figure: field height vs cloud canopy top
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,6.2))
    palette={"emergent":"#1b3a5b","canopy":"#2f6690","midstory":"#3aa17e","understory":"#d08c34","ground":"#b04a2f","unknown":"#999"}
    for lay,rs in layers.items():
        xs=[];ys=[]
        for r in rs:
            try: xs.append(float(r["field_height_m"])); ys.append(float(r["cloud_canopy_top_m"]))
            except: pass
        ax.scatter(xs,ys,s=18,alpha=.75,label=f"{lay} (n={len(rs)})",color=palette.get(lay,"#777"),edgecolor="none")
    lim=max(ct.max(),fh.max())+1
    ax.plot([0,lim],[0,lim],"k--",lw=1,label="1:1 (self-visible)")
    ax.set_xlabel("Field-measured tree height (m)"); ax.set_ylabel("Scan canopy-surface height above tree (m)")
    ax.set_title("Why the grid can't find every tree:\nthe scan only reconstructs the canopy surface, not occluded understory")
    ax.legend(fontsize=8,loc="upper left"); ax.set_xlim(0,lim); ax.set_ylim(0,lim)
    fig.tight_layout(); fig.savefig(f"{FIG}/A_field_vs_cloud_height.png",dpi=140); plt.close(fig)
    return summ

# ================================================================= PART B
def load_proxy_kdtree():
    import laspy
    from scipy.spatial import cKDTree
    las=laspy.read(PROXY)
    xyz=np.column_stack([np.asarray(las.x),np.asarray(las.y),np.asarray(las.z)]).astype(np.float64)
    tree=cKDTree(xyz[:,:2])
    return xyz, tree

def crown_volume(xyz, tree, px, py, crown_r):
    """Extract crown points near (px,py) and return convex-hull volume (m^3) + height extent."""
    from scipy.spatial import ConvexHull, QhullError
    if not (crown_r and crown_r>0.3): return None
    idx=tree.query_ball_point([px,py], r=max(crown_r,1.0))
    if len(idx)<50: return None
    P=xyz[idx]
    ground=np.percentile(P[:,2],5)
    crown=P[(P[:,2]-ground)>=5.0]          # canopy layer, matches HMIN=5 in prior crown work
    if len(crown)<20: return None
    try:
        vol=float(ConvexHull(crown).volume)
    except (QhullError, Exception):
        return None
    return dict(volume_m3=round(vol,1),
                crown_base_m=round(float(crown[:,2].min()-ground),1),
                crown_top_m=round(float(crown[:,2].max()-ground),1),
                n_pts=int(len(crown)))

def part_B(with_cloud=True):
    lt = rd("crown_metrics.csv")     # 36 large trees: id,species,dbh_cm,canopy_h_m,crown_area_m2,crown_radius_m,crown_maxh_m,status,crown_label
    loc = {r["id"]:r for r in rd("all_trees_located.csv")}
    # field height (m) per id from all_trees_located
    xyz=tree=None
    if with_cloud:
        try: xyz,tree=load_proxy_kdtree()
        except Exception as e: print("cloud load failed:",e); with_cloud=False

    out=[]
    for r in lt:
        tid=r["id"]; sp=r["species"]
        dbh=float(r["dbh_cm"])
        cr=r.get("crown_radius_m") or ""; ca=r.get("crown_area_m2") or ""
        crmax=r.get("crown_maxh_m") or ""
        CD = 2*float(cr) if cr not in ("","None") else float("nan")
        Hs = float(crmax) if crmax not in ("","None") else float("nan")
        lr = loc.get(tid,{})
        fh = float(lr["field_height_m"]) if lr.get("field_height_m") not in (None,"","None") else float("nan")
        ctop = float(lr["cloud_canopy_top_m"]) if lr.get("cloud_canopy_top_m") not in (None,"","None") else float("nan")
        exposed = (np.isfinite(fh) and fh>=CANOPY_H)          # canopy-forming by field height
        # allometry
        agb_scan = jucker_agb(Hs, CD) if np.isfinite(Hs*CD) else float("nan")
        dbh_pred = jucker_dbh(Hs, CD) if np.isfinite(Hs*CD) else float("nan")
        agb_fieldH = jucker_agb(fh, CD) if np.isfinite(fh*CD) else float("nan")
        agb_ref = chave_agb(RHO_DEFAULT, dbh, fh) if np.isfinite(fh) else float("nan")
        rec=dict(id=tid, species=sp, dbh_field_cm=dbh, field_h_m=(round(fh,1) if np.isfinite(fh) else None),
                 scan_canopy_top_m=(round(ctop,1) if np.isfinite(ctop) else None),
                 crown_diam_m=(round(CD,2) if np.isfinite(CD) else None),
                 scan_H_m=(round(Hs,1) if np.isfinite(Hs) else None),
                 canopy_exposed=bool(exposed),
                 dbh_pred_cm=(round(dbh_pred,1) if np.isfinite(dbh_pred) else None),
                 agb_scan_kg=(round(agb_scan,1) if np.isfinite(agb_scan) else None),
                 agb_scan_fieldH_kg=(round(agb_fieldH,1) if np.isfinite(agb_fieldH) else None),
                 agb_ref_chave_kg=(round(agb_ref,1) if np.isfinite(agb_ref) else None),
                 carbon_scan_kg=(round(CARBON_FRAC*agb_scan,1) if np.isfinite(agb_scan) else None))
        if with_cloud:
            px=float(lr["px"]); py=float(lr["py"])
            cv=crown_volume(xyz,tree,px,py,float(cr) if cr not in("","None") else 0)
            rec["crown_volume_m3"]= cv["volume_m3"] if cv else None
        out.append(rec)

    # ---- validation on the canopy-exposed subset ----
    exp=[o for o in out if o["canopy_exposed"]]
    occ=[o for o in out if not o["canopy_exposed"]]
    def col(rows,k): return [ (o[k] if o[k] is not None else float("nan")) for o in rows ]
    r_dbh_exp,n1 = pear(col(exp,"dbh_pred_cm"), col(exp,"dbh_field_cm"))
    r_dbh_occ,_  = pear(col(occ,"dbh_pred_cm"), col(occ,"dbh_field_cm"))
    r_agb_exp,n2 = pear(col(exp,"agb_scan_fieldH_kg"), col(exp,"agb_ref_chave_kg"))
    # RMSE / bias of DBH prediction on exposed
    dp=np.array(col(exp,"dbh_pred_cm")); df=np.array(col(exp,"dbh_field_cm")); m=np.isfinite(dp)&np.isfinite(df)
    rmse=float(np.sqrt(np.nanmean((dp[m]-df[m])**2))) if m.sum() else float("nan")
    bias=float(np.nanmean(dp[m]-df[m])) if m.sum() else float("nan")

    summ=dict(
        n_large=len(out), n_canopy_exposed=len(exp), n_occluded=len(occ),
        r_predDBH_vs_fieldDBH_exposed=round(r_dbh_exp,3), n_exposed_used=n1,
        r_predDBH_vs_fieldDBH_occluded=round(r_dbh_occ,3),
        dbh_pred_RMSE_cm=round(rmse,1), dbh_pred_bias_cm=round(bias,1),
        r_scanAGB_vs_chaveAGB_exposed=round(r_agb_exp,3), n_agb_used=n2,
        total_scan_AGB_exposed_Mg=round(sum(o["agb_scan_fieldH_kg"] or 0 for o in exp)/1000,2),
        total_scan_carbon_exposed_Mg=round(CARBON_FRAC*sum(o["agb_scan_fieldH_kg"] or 0 for o in exp)/1000,2),
        rho_assumed=RHO_DEFAULT, cloud_volume_computed=with_cloud)

    # ---- figures ----
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    # DBH pred vs field
    fig,ax=plt.subplots(figsize=(6.8,6.2))
    for grp,c,lab in ((exp,"#2f6690","canopy-exposed (crown is its own)"),(occ,"#d08c34","occluded understory (crown = neighbour)")):
        ax.scatter(col(grp,"dbh_field_cm"),col(grp,"dbh_pred_cm"),s=40,color=c,alpha=.8,label=lab,edgecolor="none")
    mx=200; ax.plot([0,mx],[0,mx],"k--",lw=1,label="1:1")
    ax.set_xlabel("Field-measured DBH (cm)"); ax.set_ylabel("Scan crown-predicted DBH (cm, Jucker 2017)")
    ax.set_title(f"Recovering trunk diameter from the scan crown\ncanopy-exposed r={r_dbh_exp:.2f} (n={n1}) vs occluded r={r_dbh_occ:.2f}")
    ax.legend(fontsize=8); ax.set_xlim(0,mx); ax.set_ylim(0,mx)
    fig.tight_layout(); fig.savefig(f"{FIG}/B_dbh_pred_vs_field.png",dpi=140); plt.close(fig)
    # AGB scan vs Chave
    fig,ax=plt.subplots(figsize=(6.8,6.2))
    ax.scatter(col(exp,"agb_ref_chave_kg"),col(exp,"agb_scan_fieldH_kg"),s=40,color="#2f6690",alpha=.8)
    mx=max([v for v in col(exp,"agb_ref_chave_kg")+col(exp,"agb_scan_fieldH_kg") if np.isfinite(v)]+[1])*1.1
    ax.plot([0,mx],[0,mx],"k--",lw=1,label="1:1")
    ax.set_xlabel(f"Field-truth AGB (kg, Chave 2014, rho={RHO_DEFAULT})"); ax.set_ylabel("Scan crown AGB (kg, Jucker 2017)")
    ax.set_title(f"Above-ground biomass, canopy-exposed large trees\nr={r_agb_exp:.2f} (n={n2})")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(f"{FIG}/B_agb_scan_vs_chave.png",dpi=140); plt.close(fig)

    return out, summ

if __name__=="__main__":
    A=part_A(); print("PART A:",json.dumps(A,indent=1))
    rows,B=part_B(with_cloud=True); print("PART B:",json.dumps(B,indent=1))
    with open(f"{RES}/large_tree_biomass.csv","w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
    json.dump({"partA":A,"partB":B}, open(f"{RES}/biomass_summary.json","w"), indent=1)
    print("WROTE", f"{RES}/large_tree_biomass.csv")
