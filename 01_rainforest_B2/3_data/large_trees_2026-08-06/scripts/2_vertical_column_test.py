#!/usr/bin/env python
"""
Confirmatory test (2026-08-06): do LARGE trees have a dense woody column ABOVE the understory
(2-8 m) that empty locations lack?  If yes, the failure of the 0.15-1.0 m stem-band detectors is
a WRONG-HEIGHT problem, and the real next step is tall-cylinder fitting on the full-height cloud.

Cloud: rainforest_proxy_10M.laz (full height, same frame as stem_band; verified transform).
No HeightAboveGround here -> local ground = 2nd percentile of Z in a 1.5 m neighbourhood.
"""
import numpy as np, laspy, zipfile, time
import xml.etree.ElementTree as ET
from scipy.spatial import cKDTree
t0=time.time()
XL='/home/qim-group/Documents/HS_pt.2/Master_List_B2TRF_Trees_2026copy.xlsx'
d=np.load('/data/talps_work/coffee_se/registration_final.npz');R=d['R'];t=d['t']
def s2s(sx,sy):
    V=np.array([[-float(sx),float(sy)]]);P=V@R.T+t;return float(P[0,0]),float(P[0,1])
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
z=zipfile.ZipFile(XL)
ss=[''.join(x.text or '' for x in si.iter(NS+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(NS+'si')]
cc=lambda r:''.join(c for c in r if c.isalpha())
def cval(c):
    v=c.find(NS+'v');return '' if v is None else (ss[int(v.text)] if c.get('t')=='s' else v.text)
rows=[{cc(c.get('r')):cval(c) for c in r.findall(NS+'c')} for r in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(NS+'row')]
def num(s):
    try:return float(s)
    except:return None
PAIRS=[('AJ','AK'),('AA','AB'),('R','S'),('O','P'),('L','M'),('J',None),('H',None)]
def bd(r):
    for a,b in PAIRS:
        va=num(r.get(a,''));vb=num(r.get(b,'')) if b else None
        v=[x for x in (va,vb) if x and x>0]
        if v:return sum(v)/len(v)
    return None
survey={}
for r in rows[3:]:
    sp=r.get('A','').strip();pid=r.get('B','').strip();x=num(r.get('F',''));y=num(r.get('G',''))
    if sp and pid.startswith('R') and x is not None and y is not None: survey[pid]=(sp,x,y,bd(r))
COFFEE={'CofAra','TheCac','CofCan'}
LARGE=[(pid,sp,*s2s(sx,sy),dbh) for pid,(sp,sx,sy,dbh) in survey.items() if dbh and dbh>=15 and sp not in COFFEE]
LARGE.sort(key=lambda r:-r[-1]); LARGE=LARGE[:20]
allpos=np.array([[s2s(sx,sy)] for _,(_,sx,sy,_) in survey.items()]).reshape(-1,2)

las=laspy.read('/data/talps_work/rainforest_proxy_10M.laz')
X=np.asarray(las.x);Y=np.asarray(las.y);Z=np.asarray(las.z)
tree=cKDTree(np.column_stack([X,Y]));alr=cKDTree(allpos)
print(f"proxy loaded {time.time()-t0:.0f}s ({len(X):,} pts)",flush=True)

def column(px,py):
    """Refined tight column: return point counts per height band (above local ground)."""
    idx=np.asarray(tree.query_ball_point([px,py],1.5))
    if len(idx)<20:return None
    xs,ys,zs=X[idx],Y[idx],Z[idx]
    g=np.percentile(zs,2)
    hag=zs-g
    # center on densest column in 2-8 m band (offset grid, radius 0.35 m)
    hi=(hag>=2)&(hag<=8);best=(-1,px,py)
    if hi.sum()>=1:
        hx,hy=xs[hi],ys[hi]
        for ox in np.arange(-0.5,0.51,0.25):
            for oy in np.arange(-0.5,0.51,0.25):
                n=np.count_nonzero(np.hypot(hx-(px+ox),hy-(py+oy))<=0.35)
                if n>best[0]:best=(n,px+ox,py+oy)
    cx,cy=best[1],best[2]
    dxy=np.hypot(xs-cx,ys-cy);col=dxy<=0.35
    bands={}
    for lo,hib in [(1.5,3),(3,5),(5,8),(8,12)]:
        bands[f"{lo}-{hib}m"]=int(np.count_nonzero(col&(hag>=lo)&(hag<hib)))
    return bands

def summarize(name,pts):
    res=[column(px,py) for _,_,px,py,*_ in pts]
    res=[r for r in res if r]
    keys=["1.5-3m","3-5m","5-8m","8-12m"]
    print(f"\n{name} (n={len(res)}) median points in tight 0.35 m column per height band:")
    for k in keys:
        v=np.array([r[k] for r in res]);print(f"  {k:8s}: med={np.median(v):6.0f}  p75={np.percentile(v,75):6.0f}  frac_with_>=5pts={np.mean(v>=5):.2f}")
    return res

print("\n=== VERTICAL COLUMN TEST: LARGE trees vs empty controls ===")
summarize("LARGE (top-20 DBH)",LARGE)
rng=np.random.default_rng(3);ctrl=[]
while len(ctrl)<40:
    rx=rng.uniform(X.min(),X.max());ry=rng.uniform(Y.min(),Y.max())
    if alr.query([rx,ry])[0]>=1.5 and len(tree.query_ball_point([rx,ry],0.5))>10: ctrl.append(('C','c',rx,ry))
summarize("CONTROL (empty veg)",ctrl)
# per-tree detail for the largest few
print("\n=== per-tree column (top 12 by DBH) ===")
print(f"{'id':7s}{'sp':10s}{'DBH':>5s} | 1.5-3m  3-5m  5-8m  8-12m")
for pid,sp,px,py,dbh in LARGE[:12]:
    b=column(px,py)
    if b:print(f"{pid:7s}{sp:10s}{dbh:5.0f} | {b['1.5-3m']:6d}{b['3-5m']:6d}{b['5-8m']:6d}{b['8-12m']:6d}")
print(f"\nTOTAL {time.time()-t0:.0f}s")
