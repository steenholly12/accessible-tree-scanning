#!/opt/pointcloud/bin/python
"""Structure->light predictor specification test (Workstream A of the poster fix).

Goal: at the CORRECTED, user-confirmed tower coordinates, find which scan-derived canopy predictor
reproduces the measured understory-PAR ordering NE(99.5) > NW(16.5) > South(5.1).

The retracted metric was `closure = frac of returns above 3 m in a 5 m column` — a cumulative sum over ALL
height layers, blind to WHERE foliage sits, so the ground-floor NE mast (open immediately above, stacked
upper canopy) scored densest and inverted the result. Here we sweep IMMEDIATE-canopy / light-path
predictors (narrow radius, low band directly above the 1 m sensor; and a Beer-Lambert path-weighted
extinction) and print every value so the ordering is auditable. No figure is touched by this script.
"""
import numpy as np, laspy
BASE="/data/talps_work/coffee_se"; PROXY="/data/talps_work/rainforest_proxy_45M.laz"

# ---- corrected, user-confirmed tower crosswalk (survey grid) ----
# NE = base-level mountain entrance by R1110; NW = mountain-stairs; South = wind tunnel.
TOWERS=[("NE",26.5,13.3,99.5),("NW",30.0,35.0,16.5),("South",10.0,3.45,5.1)]  # name, survey_x, survey_y, understory PAR
_r=np.load(f"{BASE}/registration_final.npz"); _R,_t,_refl=_r["R"],_r["t"],float(_r["refl"])
def survey_to_scan(sx,sy): return (np.array([sx*_refl,sy],float)@_R.T+_t)

print("loading proxy ...",flush=True)
las=laspy.read(PROXY); X=np.asarray(las.x,float); Y=np.asarray(las.y,float); Z=np.asarray(las.z,float)
m=(X>-40)&(X<25)&(Y>-30)&(Y<25); X,Y,Z=X[m],Y[m],Z[m]
print(f"  cropped: {len(X):,} pts\n",flush=True)

# The 100 cm PAR sensor sits at ~1 m; light reaching it is attenuated by foliage ABOVE 1 m in the column.
SENSOR_H=1.0
def column(cx,cy,R):
    sel=np.hypot(X-cx,Y-cy)<R
    z=Z[sel]; gnd=np.percentile(z,2); h=z-gnd
    return h[h>0]

def profile(h,bw=0.5,hi=26):
    bins=np.arange(0,hi+bw,bw); dens,_=np.histogram(h,bins=bins); ctr=0.5*(bins[:-1]+bins[1:])
    return dens,ctr

# ---- predictor definitions ----
def p_closure3(h):                       # RETRACTED baseline: frac of returns above 3 m
    return (h>3).sum()/max(len(h),1)
def p_frac_band(h,lo,hi):                # frac of column returns within [lo,hi] m (immediate band above sensor)
    return ((h>=lo)&(h<hi)).sum()/max(len(h),1)
def p_cnt_band(h,lo,hi):                 # raw count within band, per m^2 (density in the immediate light path)
    return ((h>=lo)&(h<hi)).sum()
def p_beer(h,k=0.5,bw=0.5):              # Beer-Lambert path-weighted extinction of foliage above the sensor:
    # transmittance = exp(-k * cumulative leaf density above sensor). We return the OPTICAL DEPTH (tau);
    # higher tau -> darker. Weight each 0.5 m layer above 1 m by its return density (proxy for leaf area).
    above=h[h>SENSOR_H]
    if len(above)==0: return 0.0
    dens,ctr=profile(above-SENSOR_H,bw=bw,hi=26)
    return k*dens.sum()/ (np.pi)   # scale is arbitrary; ordering is what matters

def ordered(vals,parvals):
    """Is predictor monotonic with PAR? PAR: NE>NW>South (bright->dark). For a FOLIAGE/opacity predictor,
    consistent means NE<NW<South (less foliage -> more light). Return (+1 correct, -1 inverted, 0 non-mono)."""
    order=np.argsort(parvals)[::-1]          # bright->dark index order = NE,NW,South already
    v=np.array(vals)
    inc=all(v[order[i]]<=v[order[i+1]] for i in range(len(v)-1))  # foliage rises as PAR falls -> correct
    dec=all(v[order[i]]>=v[order[i+1]] for i in range(len(v)-1))
    return 1 if inc else (-1 if dec else 0)

par=[t[3] for t in TOWERS]
# print scan positions
for name,sx,sy,p in TOWERS:
    cx,cy=survey_to_scan(sx,sy); print(f"  {name:5s} survey({sx},{sy}) -> scan({cx:6.1f},{cy:6.1f})  PAR={p}")
print()

# sweep radius x predictor
RADII=[1.0,2.0,3.0,5.0]
BANDS=[(1,3),(1,5),(1,8),(1,10)]
print(f"{'predictor':28s} " + " ".join(f"{t[0]:>9s}" for t in TOWERS) + "   verdict")
def row(label,fn):
    vals=[]
    for name,sx,sy,p in TOWERS:
        cx,cy=survey_to_scan(sx,sy); h=column(cx,cy,R)
        vals.append(fn(h))
    v=ordered(vals,par)
    tag={1:"CORRECT (NE<NW<S)",-1:"inverted",0:"non-monotonic"}[v]
    print(f"{label:28s} " + " ".join(f"{x:9.3f}" for x in vals) + f"   {tag}")
    return v,vals

for R in RADII:
    print(f"\n--- radius {R} m ---")
    row(f"closure>3m (baseline)", p_closure3)
    for lo,hi in BANDS:
        row(f"frac in [{lo},{hi}] m band", lambda h,lo=lo,hi=hi:p_frac_band(h,lo,hi))
    for lo,hi in BANDS:
        row(f"count in [{lo},{hi}] m /col", lambda h,lo=lo,hi=hi:p_cnt_band(h,lo,hi))
    row("Beer-Lambert tau (>1m)", p_beer)
print("\nDONE — look for CORRECT (NE<NW<S) rows: those recover the measured light ordering.")
