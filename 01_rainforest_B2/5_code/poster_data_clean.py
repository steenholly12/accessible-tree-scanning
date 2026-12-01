#!/opt/pointcloud/bin/python
"""Clean Datawrapper/Excel-style rebuild of the 4 DATA graphs (fig0 grounding, fig4 identification,
fig5 light, fig6 structure). White bg · Liberation Sans · left takeaway title + gray subtitle + gray source
· navy accent (#12345F) for data, burnt orange (#B3612E) for reference/threshold lines · light gridlines
where they help · direct non-overlapping labels · trend line kept. Schematic figs (1/2/3) are unchanged.

Numbers are the verified ones; fig5/fig6 load the 45M proxy once. Overwrites HS/poster_fig{0,4,5,6}.png.
"""
import csv, glob, os, numpy as np, laspy
import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binned_statistic_2d
from scipy import ndimage
from poster_style import NAVY,DEEP,ORANGE,MIDNAVY,STEEL,TAN,GRAY,MUTE,HEIGHT_CMAP
from poster_style import HS          # <repo>/HS, derived from file location — never hardcode a home path
BASE="/data/talps_work/coffee_se"; PROXY="/data/talps_work/rainforest_proxy_45M.laz"

FONT=["Liberation Sans","DejaVu Sans"]   # list = per-glyph fallback (✓ ✗ ↑ arrows etc. -> DejaVu)
GRID="#E4E4E4"; TITLE=NAVY; SUB="#6E6E6E"; SRC="#7A7A7A"; AXTX="#4A4A4A"; TICK="#6A6A6A"
mpl.rcParams.update({
    "font.family":FONT, "font.size":13,
    "figure.facecolor":"white","axes.facecolor":"white","savefig.facecolor":"white",
    "axes.edgecolor":"#B0B0B0","axes.linewidth":0.9,
    "axes.spines.top":False,"axes.spines.right":False,
    "axes.axisbelow":True,"grid.color":GRID,"grid.linewidth":0.9,
    "text.color":TITLE,"axes.labelcolor":AXTX,"xtick.color":TICK,"ytick.color":TICK,
    "legend.frameon":False,
})

# ---- SE-origin survey frame (display layer only; all-positive metres, origin at the South-East corner) ----
# The plotted scan frame is the arbitrary Matterport frame (origin ~ plot centre, negative coords).
# registration_final.npz stores the survey->scan FORWARD map (used in fig5); we DISPLAY in the survey
# frame via its inverse. The survey census grid is all-positive and cardinal-aligned: +y = North,
# increasing x = West, so survey (0,0) is the SE corner. Verified: towers round-trip to 1e-4 m and the
# Affine2D below matches the point-wise inverse to 1e-15. NOTHING here changes any computed metric —
# FHD/VCI/rugosity/rumple and the fig4 residuals stay computed in the scan frame.
_REG=np.load(f"{BASE}/registration_final.npz"); _RR,_TT,_REFL=_REG["R"],_REG["t"],float(_REG["refl"])
def scan2survey(x,y):
    XY=np.column_stack([np.asarray(x,float).ravel(),np.asarray(y,float).ravel()])
    V=(XY-_TT)@_RR                       # inv(R.T)=R for a rotation
    return V[:,0]/_REFL, V[:,1]
def survey_affine():
    """matplotlib Affine2D mapping scan-data coords -> survey-data coords (for rotating an imshow raster)."""
    from matplotlib.transforms import Affine2D
    tR=_TT@_RR
    return Affine2D(np.array([[_RR[0,0]/_REFL,_RR[1,0]/_REFL,-tR[0]/_REFL],
                              [_RR[0,1],      _RR[1,1],      -tR[1]      ],
                              [0,0,1]]))
SE_X0,SE_X1,SE_Y0,SE_Y1=0,43,0,41          # shared all-positive survey extent for fig4 + fig6
XLAB="metres west of SE origin"; YLAB="metres north of SE origin"

def titleblock(fig,title,subtitle=None,source=None,x=0.055,ts=17):
    # source intentionally not drawn in-figure (poster assembly carries source/caption text)
    fig.text(x,0.945,title,fontsize=ts,fontweight="bold",color=TITLE,ha="left",va="top")
    if subtitle: fig.text(x,0.885,subtitle,fontsize=12,color=SUB,ha="left",va="top")

# ======================================================================= FIG 0 — grounding
def fig0():
    d=np.load(f"{BASE}/cache/R1169.npz")
    x=np.asarray(d["x"],float); y=np.asarray(d["y"],float); z=np.asarray(d["z"],float)
    r=np.asarray(d["r"],float); g=np.asarray(d["g"],float); b=np.asarray(d["b"],float)
    sx,sy=float(d["sx"]),float(d["sy"]); hx=x-sx; hy=y-sy; near=np.hypot(hx,hy)<2.0
    zb=np.percentile(z[near&(np.hypot(hx,hy)<0.6)],2); zr=z-zb
    sel=near&(zr>-0.1)&(zr<2.0); hx,zr=hx[sel],zr[sel]; rgb=np.stack([r[sel],g[sel],b[sel]],1)
    rgb=np.clip(rgb/max(np.percentile(rgb,99.5),1.0),0,1)
    if len(hx)>70000:
        k=np.random.default_rng(0).choice(len(hx),70000,replace=False); hx,zr,rgb=hx[k],zr[k],rgb[k]
    fig,ax=plt.subplots(figsize=(8.8,6.2)); fig.subplots_adjust(left=0.10,right=0.97,top=0.80,bottom=0.12)
    ax.scatter(hx,zr,s=3.0,c=rgb,linewidths=0,zorder=2)
    ax.axhline(0.15,color=ORANGE,lw=1.8,ls="--",zorder=3)
    ax.annotate("field stem Ø 1.5 cm\nburied in its own foliage",xy=(0.02,0.16),xytext=(0.62,1.15),
                color=NAVY,fontsize=11.5,fontweight="bold",linespacing=1.2,
                arrowprops=dict(arrowstyle="-|>",color=NAVY,lw=1.6))
    ax.text(0.60,0.04,"15 cm — measurement height",ha="left",va="top",color=ORANGE,fontsize=10.5,fontweight="bold")
    ax.set_xlim(-0.7,1.35); ax.set_ylim(-0.1,2.0); ax.set_aspect("equal")
    ax.set_xlabel("horizontal distance from stem (m)"); ax.set_ylabel("height above ground (m)")
    ax.grid(axis="y")
    titleblock(fig,"The scan sees the plant's foliage, not its finger-thin stem",
               "One coffee plant (R1169), side view · the 1.5 cm stem sits at 15 cm, buried in foliage")
    fig.savefig(f"{HS}/poster_fig0_grounding.png",dpi=200); plt.close(fig); print("fig0 done")

# ======================================================================= FIG 4 — identification
def fig4():
    rows=list(csv.DictReader(open(f"{BASE}/tree_matches_classified.csv")))
    F=lambda x:(float(x) if x not in ("","nan",None) else np.nan)
    def Ff(x):
        try:return float(x)
        except:return np.nan
    conf=[r for r in rows if r["klass"]=="CONFIDENT"]; amb=[r for r in rows if r["klass"]=="AMBIGUOUS"]
    nf=[r for r in rows if r["klass"]=="NOT_FOUND"]
    res=np.array([Ff(r["residual_m"]) for r in conf]); res=res[np.isfinite(res)]
    nn=np.array([Ff(r["nn"]) for r in rows]); nn=nn[np.isfinite(nn)]
    n_prim=sum(1 for r in conf if r["primary"]=="True")
    fig,ax=plt.subplots(1,2,figsize=(13.2,6.0),gridspec_kw={"width_ratios":[1.4,1.0]})
    fig.subplots_adjust(left=0.06,right=0.975,top=0.78,bottom=0.12,wspace=0.24)
    A=ax[0]
    nfx,nfy=scan2survey([Ff(r["pred_x"]) for r in nf],[Ff(r["pred_y"]) for r in nf])
    A.scatter(nfx,nfy,marker="x",s=32,c=GRAY,
              linewidths=1.1,alpha=0.6,zorder=1,label=f"not found  ({len(nf)})")
    ambx,amby=scan2survey([Ff(r["stem_x"]) for r in amb],[Ff(r["stem_y"]) for r in amb])
    A.scatter(ambx,amby,s=60,facecolors=TAN,
              edgecolors=MUTE,linewidths=0.8,zorder=2,label=f"ambiguous  ({len(amb)})")
    sz=[140 if r["primary"]=="True" else 60 for r in conf]
    cfx,cfy=scan2survey([Ff(r["stem_x"]) for r in conf],[Ff(r["stem_y"]) for r in conf])
    A.scatter(cfx,cfy,s=sz,facecolors=NAVY,
              edgecolors="white",linewidths=0.9,zorder=3,label=f"confident  ({len(conf)})")
    A.set_xlim(SE_X0,SE_X1); A.set_ylim(SE_Y0,SE_Y1); A.set_aspect("equal")
    A.set_xlabel(XLAB); A.set_ylabel(YLAB); A.grid(True)
    A.legend(loc="upper left",fontsize=10.5,handletextpad=0.4,labelspacing=0.5)
    A.set_title("Every mapped plant, placed in the scan",fontsize=13,color=TITLE,loc="left",fontweight="bold",pad=8)
    B=ax[1]
    B.hist(res,bins=np.arange(0,0.40,0.04),color=NAVY,zorder=2)
    B.axvline(res.mean(),color=MUTE,lw=2.2,ls="--",zorder=3)   # neutral, not orange (orange = fails only)
    B.text(0.03,0.96,f"mean {res.mean():.2f} m  ·  max {res.max():.2f} m\nfar below the ~{np.median(nn):.1f} m plant spacing",
           transform=B.transAxes,ha="left",va="top",fontsize=11,color=AXTX,linespacing=1.4)
    B.set_xlabel("census-to-detected distance (m)"); B.set_ylabel("confident plants"); B.set_xlim(0,0.40)
    B.grid(axis="y")
    B.set_title(f"Match accuracy  ·  n = {len(res)}",fontsize=13,color=TITLE,loc="left",fontweight="bold",pad=8)
    titleblock(fig,f"Where a Plant Is Found, the Scan Locates It Precisely — {len(conf)}/116 Mapped Plants",
               f"Census vs. scan-detected stem position · confident matches sit a mean "
               f"{res.mean():.2f} m from the census point, far inside the {np.median(nn):.1f} m plant spacing",
               "Reference: tape-survey census")
    fig.savefig(f"{HS}/poster_fig4_map.png",dpi=200); plt.close(fig); print("fig4 done")

# ======================================================================= FIG 7 — height (marginal)
def fig7():
    """Scan-derived vs field plant height, and why the result is 'marginal' rather than 'fails'.

    The poster previously carried 'mean absolute error ~0.95 m' for height, a number that appears in no
    saved artifact. Recomputed here from scan_vs_field.csv every run, so it cannot drift again:
      all 12 pairs      -> mean absolute error 0.885 m, 62.9% relative, Pearson r = -0.515
      shorter half      -> 85.9% relative error
      taller half       -> 40.0% relative error
    The estimate does NOT yet rank plants by height (r is negative), but the error is strongly
    size-dependent and concentrated in the smallest plants — hence marginal + 'needs a larger sample
    of taller plants', not a flat failure. Note the trend holds against plant HEIGHT, not stem
    diameter (r = -0.06 there), so the poster must say 'taller plants', never 'larger stems'.
    """
    unc={r["id"]:(r["base_uncertain"]=="True") for r in csv.DictReader(open(f"{BASE}/base_reference.csv"))}
    P=[]
    for r in csv.DictReader(open(f"{BASE}/scan_vs_field.csv")):
        if r["scan_h_cm"] in ("","nan") or r["field_h_cm"] in ("","nan"): continue
        P.append((float(r["scan_h_cm"])/100, float(r["field_h_cm"])/100, unc.get(r["id"],False)))
    s=np.array([p[0] for p in P]); f=np.array([p[1] for p in P]); u=np.array([p[2] for p in P])
    rel=np.abs(s-f)/f*100; mae=np.abs(s-f).mean(); r_all=np.corrcoef(s,f)[0,1]
    med=np.median(f); lo,hi=rel[f<med].mean(), rel[f>=med].mean()

    fig,ax=plt.subplots(1,2,figsize=(13.2,5.9),gridspec_kw={"width_ratios":[1.0,1.0]})
    fig.subplots_adjust(left=0.065,right=0.975,top=0.75,bottom=0.20,wspace=0.26)

    A=ax[0]
    lim=[0,max(s.max(),f.max())*1.10]
    A.plot(lim,lim,ls="--",lw=2.0,color=MUTE,zorder=1)   # neutral reference; height isn't the "fails" tier
    A.text(lim[1]*0.20,lim[1]*0.20,"1 : 1",color=MUTE,fontsize=11,ha="center",va="bottom",
           rotation=45,rotation_mode="anchor",fontweight="bold",
           bbox=dict(fc="white",ec="none",pad=1.6))
    A.scatter(f[~u],s[~u],s=110,facecolors=NAVY,edgecolors="white",linewidths=0.9,zorder=3,
              label="reliable ground base")
    A.scatter(f[u],s[u],s=110,facecolors="none",edgecolors=MUTE,linewidths=1.6,zorder=3,
              label="uncertain ground base")
    A.set_xlim(lim); A.set_ylim(lim); A.set_aspect("equal"); A.grid(True)
    A.set_xlabel("field height (m)"); A.set_ylabel("scan-derived height (m)")
    A.legend(loc="upper left",fontsize=10.5,handletextpad=0.4,labelspacing=0.5)
    rtxt=f"{r_all:+.2f}".replace("-","−")   # typographic minus, matches fig3 "r = −0.37"
    A.text(0.97,0.30,f"mean absolute error {mae:.2f} m\nPearson r = {rtxt}  ·  n = {len(P)}",
           transform=A.transAxes,ha="right",va="top",fontsize=11,color=AXTX,linespacing=1.4,
           bbox=dict(fc="white",ec="none",alpha=0.92,pad=2.4))
    A.set_title("Scan vs field height — does not yet track",fontsize=13,color=TITLE,loc="left",
                fontweight="bold",pad=8)

    B=ax[1]
    B.scatter(f[~u],rel[~u],s=110,facecolors=NAVY,edgecolors="white",linewidths=0.9,zorder=3)
    B.scatter(f[u],rel[u],s=110,facecolors="none",edgecolors=MUTE,linewidths=1.6,zorder=3)
    B.axvline(med,color=GRID,lw=1.6,zorder=1)
    for xa,xb,v,lbl in ((0,med,lo,"shorter half"),(med,lim[1],hi,"taller half")):
        B.hlines(v,xa,xb,color=MIDNAVY,lw=2.6,zorder=2)
        B.text((xa+xb)/2,v+7,f"{lbl}\n{v:.0f}%",ha="center",va="bottom",fontsize=11,
               color=MIDNAVY,fontweight="bold",linespacing=1.3)
    # cap the axis so the ~280% uncertain-base outlier doesn't crush the real 0-90% spread; flag it in place
    YMAX=150
    B.set_xlim(0,lim[1]); B.set_ylim(0,YMAX)
    for xa,ya,uu in zip(f,rel,u):
        if ya>YMAX:
            B.annotate(f"↑ {ya:.0f}%"+("  (uncertain base)" if uu else ""),(xa,YMAX*0.965),
                       ha="center",va="top",fontsize=9.5,color=MUTE,
                       arrowprops=dict(arrowstyle="-",color=MUTE,lw=0.8),xytext=(xa,YMAX*0.86))
    B.set_xlabel("field height (m)"); B.set_ylabel("absolute error (% of plant height)")
    B.grid(axis="y")
    B.set_title(f"Error falls with plant size  ·  split at the {med:.2f} m median",
                fontsize=13,color=TITLE,loc="left",fontweight="bold",pad=8)

    titleblock(fig,"Height is marginal — error shrinks sharply as plants get taller",
               f"Scan-derived vs field height, {len(P)} paired plants · {lo:.0f}% error below the median "
               f"height, {hi:.0f}% above · ranking not yet recovered")
    fig.text(0.065,0.028,"Field census year is not epoch-matched to the scan, so part of the residual is "
             "real annual growth. The trend holds against plant height, not stem diameter.",
             fontsize=10,color=SRC,style="italic",va="bottom")
    fig.savefig(f"{HS}/poster_fig7_height.png",dpi=200); plt.close(fig)
    print(f"fig7 done  (n={len(P)}, MAE {mae:.3f} m, r {r_all:+.3f}, {lo:.1f}% -> {hi:.1f}%)")

# ---- proxy-based figures ----
def load_proxy():
    print("loading proxy ...",flush=True); las=laspy.read(PROXY)
    X=np.asarray(las.x,float); Y=np.asarray(las.y,float); Z=np.asarray(las.z,float)
    m=(X>-40)&(X<25)&(Y>-30)&(Y<25); return X[m],Y[m],Z[m]

# ======================================================================= FIG 5 — light (single clean scatter)
def fig5(X,Y,Z):
    _r=np.load(f"{BASE}/registration_final.npz"); R,t,refl=_r["R"],_r["t"],float(_r["refl"])
    s2s=lambda sx,sy:(np.array([sx*refl,sy],float)@R.T+t)
    def near_canopy(cx,cy,lo=1.0,hi=8.0,rad=3.0):
        sel=np.hypot(X-cx,Y-cy)<rad; z=Z[sel]; h=z-np.percentile(z,2); h=h[h>0]
        return ((h>=lo)&(h<hi)).sum()/max(len(h),1)
    def read_par(path):
        import re; rows=[l.rstrip("\n") for l in open(path) if l.strip()]
        hi=[i for i,r in enumerate(rows) if r.startswith("DateTime")][0]
        cols=[c for c in rows[hi].split(",") if c and c!="DateTime"]; dt=[]; dat=[]
        for r in rows[hi+1:]:
            p=r.split(",")
            if not p[0][:4].isdigit(): continue
            dt.append(p[0]); dat.append([(float(v) if v not in ("","-9999") else np.nan) for v in p[1:1+len(cols)]])
        dat=np.array(dat); day=[i for i,dd in enumerate(dt) if dd[11:13] in ("10","11","12","13","14")]
        return np.nanmean(dat[day,0])   # 100 cm understory sensor
    TOW=[("NE","RFD1",26.5,13.3),("NW","RFD18.2.csv",30,35),("South","RFD5.csv",10,3.45)]
    xs=[]; ys=[]; names=[]
    for nm,fn,sx,sy in TOW:
        cx,cy=s2s(sx,sy); xs.append(near_canopy(cx,cy)); ys.append(read_par(f"{HS}/{fn}")); names.append(nm)
        print(f"  {nm:5s} near-canopy={xs[-1]:.3f} PAR={ys[-1]:.1f}")
    xs=np.array(xs); ys=np.array(ys)
    fig,ax=plt.subplots(figsize=(8.2,6.0)); fig.subplots_adjust(left=0.115,right=0.955,top=0.80,bottom=0.135)
    # Guide line only. With n = 3 this is NOT a fitted regression and must not read as one —
    # it is labelled as illustrative directly on the axes below.
    z=np.polyfit(xs,ys,1); xx=np.linspace(xs.min()-0.04,xs.max()+0.04,20)
    ax.plot(xx,np.polyval(z,xx),color=GRAY,lw=1.5,ls=(0,(5,4)),zorder=1)
    ax.scatter(xs,ys,s=150,color=NAVY,edgecolor="white",linewidth=1.4,zorder=3)
    offs={"NE":(11,8),"NW":(11,8),"South":(10,7)}; ha={"NE":"left","NW":"left","South":"left"}
    for nm,xi,yi in zip(names,xs,ys):
        ax.annotate(f"{nm}\n{yi:.0f} µmol",(xi,yi),xytext=offs[nm],textcoords="offset points",
                    fontsize=12,color=TITLE,fontweight="bold",linespacing=1.15,ha=ha[nm],va="bottom")
    ax.grid(axis="y"); ax.set_xlim(0.16,0.575); ax.set_ylim(0,120)   # PAR can't be negative; tighter right margin
    ax.set_xlabel("immediate canopy above the sensor  (foliage fraction, 1–8 m)")
    ax.set_ylabel("understory light\n"
                  r"(photosynthetically active radiation, $\mu$mol m$^{-2}$ s$^{-1}$)",fontsize=11.5)
    ax.text(0.97,0.97,"guide line — illustrative only, n = 3 towers,\nnot a fitted regression",
            transform=ax.transAxes,ha="right",va="top",fontsize=10,color=SUB,style="italic",
            linespacing=1.35)
    titleblock(fig,"The Scan's Overhead Canopy Predicts the Understory Light",
               "Measured understory light vs. the scan's immediate overhead canopy · 3 sensor towers",
               "Reference: Apogee SQ-110 PAR, Jun–Jul 2026 (NE excludes a Jul 3–8 gap) · n = 3 towers")
    fig.savefig(f"{HS}/poster_fig5_light.png",dpi=200); plt.close(fig); print("fig5 done")

# ======================================================================= FIG 6 — structure
def fig6(X,Y,Z):
    X0,X1,Y0,Y1=-25.0,12.0,-21.0,15.0
    mz=(X>=X0)&(X<=X1)&(Y>=Y0)&(Y<=Y1); Xc,Yc,Zc=X[mz],Y[mz],Z[mz]
    gx=np.arange(X0,X1+2,2.0); gy=np.arange(Y0,Y1+2,2.0)
    gnd,_,_,_=binned_statistic_2d(Xc,Yc,Zc,statistic=lambda z:np.percentile(z,2),bins=[gx,gy])
    gnd=np.where(np.isfinite(gnd),gnd,np.nanmedian(gnd))
    ix=np.clip(((Xc-X0)/2).astype(int),0,gnd.shape[0]-1); iy=np.clip(((Yc-Y0)/2).astype(int),0,gnd.shape[1]-1)
    Hc=np.clip(Zc-gnd[ix,iy],0,None)
    def fhd(h,hi=25.0,bw=1.0):
        bn=np.arange(0,hi+bw,bw); c,_=np.histogram(h,bn); p=c/c.sum(); p=p[p>0]
        F=-(p*np.log(p)).sum(); return F,F/np.log(len(bn)-1)
    F,VCI=fhd(Hc)
    ox=np.arange(X0,X1+1,1.0); oy=np.arange(Y0,Y1+1,1.0)
    top,_,_,_=binned_statistic_2d(Xc,Yc,Hc,statistic=lambda h:np.percentile(h,95),bins=[ox,oy])
    cnt,_,_,_=binned_statistic_2d(Xc,Yc,None,statistic="count",bins=[ox,oy])
    top=np.where(np.isfinite(top)&(cnt>=40),top,np.nan)
    # fill interior NaN holes by nearest valid so no stray white cells
    mask=np.isnan(top)
    if mask.any():
        idx=ndimage.distance_transform_edt(mask,return_distances=False,return_indices=True)
        top=top[tuple(idx)]
    top_rug=np.nanstd(top); dzy,dzx=np.gradient(top,1.0); rumple=np.nanmean(np.sqrt(1+dzx**2+dzy**2))
    und=(Hc<=3).sum()/len(Hc)*100
    print(f"  FHD={F:.2f} VCI={VCI:.2f} rug={top_rug:.2f} rumple={rumple:.2f} under%={und:.0f}")
    tv2=[]
    for f in sorted(glob.glob(f"{BASE}/cache/*.npz")):
        tid=os.path.basename(f)[:-4]; dd=np.load(f); sx,sy=float(dd["sx"]),float(dd["sy"])
        if X0<sx<X1 and Y0<sy<Y1 and (np.hypot(Xc-sx,Yc-sy)<3.0).sum()>=500: tv2.append((sx,sy))
    fig,ax=plt.subplots(1,2,figsize=(13.2,6.0)); fig.subplots_adjust(left=0.06,right=0.975,top=0.78,bottom=0.12,wspace=0.22)
    P=ax[0]; c,_=np.histogram(Hc,np.arange(0,26,1.0)); b=np.arange(0,25,1.0)
    P.barh(b,c/c.max(),height=0.9,color=NAVY,zorder=2)
    P.axhline(3,color=MUTE,ls="--",lw=1.3,zorder=3)
    P.text(0.97,3.7,"understory / overstory split (3 m)",ha="right",fontsize=10,color=MUTE)
    P.text(0.97,20.5,f"understory {und:.0f}%   overstory {100-und:.0f}%",ha="right",fontsize=11,color=NAVY,fontweight="bold")
    P.set_ylim(0,25); P.set_xlim(0,1.02); P.set_xlabel("relative return density"); P.set_ylabel("height above ground (m)")
    P.grid(axis="x")
    P.set_title(f"Vertical foliage profile  ·  FHD {F:.2f} / VCI {VCI:.2f}",fontsize=13,color=TITLE,loc="left",fontweight="bold",pad=8)
    M=ax[1]
    im=M.imshow(top.T,origin="lower",extent=[X0,X1,Y0,Y1],cmap=HEIGHT_CMAP,aspect="auto")
    im.set_transform(survey_affine()+M.transData)   # rotate/reflect the raster into the SE-origin survey frame
    if tv2:
        mkx,mky=scan2survey([p[0] for p in tv2],[p[1] for p in tv2])
        for a,b in zip(mkx,mky): M.plot(a,b,"+",color="white",ms=9,mew=1.8,zorder=3)
    cb=plt.colorbar(im,ax=M,shrink=0.85,pad=0.02); cb.set_label("canopy-top height (m)",color=AXTX)
    cb.ax.tick_params(color=TICK,labelcolor=TICK)
    M.set_xlim(SE_X0,SE_X1); M.set_ylim(SE_Y0,SE_Y1); M.set_aspect("equal")
    M.set_xlabel(XLAB); M.set_ylabel(YLAB)
    M.set_title(f"Canopy-top height  ·  rugosity {top_rug:.2f} m (canopy-top bumpiness)",fontsize=13,color=TITLE,loc="left",fontweight="bold",pad=8)
    titleblock(fig,"The Scan Measures the 3-D Canopy Structure Each Plant Sits Under",
               "Vertical foliage profile and canopy-top height across the plot · no per-plant isolation needed",
               "Scan-native metrics · white + marks = mapped coffee plants")
    fig.text(0.06,0.015,"Terrestrial returns → relative density; occlusion biases the upper layers down "
             "— a lower bound aloft, not calibrated leaf area.",fontsize=10,color=SRC,style="italic",va="bottom")
    fig.savefig(f"{HS}/poster_fig6_structure.png",dpi=200); plt.close(fig); print("fig6 done")

if __name__=="__main__":
    fig0(); fig4(); fig7()
    X,Y,Z=load_proxy(); fig5(X,Y,Z); fig6(X,Y,Z)
    print("ALL CLEAN DATA FIGS DONE ->",HS)
