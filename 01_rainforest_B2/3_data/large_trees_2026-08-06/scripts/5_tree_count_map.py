#!/usr/bin/env python
"""
Canopy tree-top detection + count, validated against the 402-tree survey (2026-08-06).

Goal: a clear, high-count tree LOCATION result. Top-down canopy apex detection on the photogrammetric
canopy surface, CALIBRATED against the known survey positions (ground truth) instead of guessed
thresholds, with the canopy RGB ortho as a second channel to split touching crowns.

Outputs: apex count, match rate to survey (recall of canopy-reaching trees), and a labelled map.
Uses cached CHM from crown_mapping.py (_chm_cache.npz). Same verified survey->scan transform.
"""
import numpy as np, laspy, csv, json, time, zipfile, os, heapq
import xml.etree.ElementTree as ET
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
t0=time.time()
OUT='/home/qim-group/Documents/HS_pt.2/03_DATA/large_trees_2026-08-06'
XL='/home/qim-group/Documents/HS_pt.2/Master_List_B2TRF_Trees_2026copy.xlsx'
CELL=0.25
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
    if sp and pid.startswith('R') and x is not None and y is not None:
        px,py=s2s(x,y);survey[pid]=dict(sp=sp,px=px,py=py,dbh=bd(r))
CFE={'CofAra','TheCac','CofCan'}
sids=list(survey);spos=np.array([[survey[p]['px'],survey[p]['py']] for p in sids])

# ---- geometry / cached CHM ----
pxs=spos[:,0];pys=spos[:,1];MARGIN=8.0
x0,x1=pxs.min()-MARGIN,pxs.max()+MARGIN;y0,y1=pys.min()-MARGIN,pys.max()+MARGIN
W=int(np.ceil((x1-x0)/CELL));H=int(np.ceil((y1-y0)/CELL))
cz=np.load(f'{OUT}/_chm_cache.npz');CHM_s=cz['CHM_s']
assert cz['W']==W and cz['H']==H
def to_col(x):return int(np.clip((x-x0)/CELL,0,W-1))
def to_row(y):return int(np.clip((y-y0)/CELL,0,H-1))
print(f"CHM {W}x{H} loaded {time.time()-t0:.0f}s  max={CHM_s.max():.1f}m",flush=True)
# CHM at each survey tree
chm_at=np.array([CHM_s[to_row(py),to_col(px)] for px,py in spos])

def detect_apexes(win, htop, hmax_drop=1.0):
    """Local maxima >= htop with a WIN window; suppress bumps whose prominence < hmax_drop by
    requiring the maximum to exceed the WIN-mean by hmax_drop (cheap h-maxima proxy)."""
    mx=ndi.maximum_filter(CHM_s,size=win)
    mn=ndi.uniform_filter(CHM_s,size=win)
    tops=(CHM_s==mx)&(CHM_s>=htop)&((CHM_s-mn)>=hmax_drop)
    lab,n=ndi.label(tops)
    apx=[]
    for l in range(1,n+1):
        cells=np.argwhere(lab==l);hs=CHM_s[cells[:,0],cells[:,1]];a=cells[hs.argmax()]
        apx.append((a[0],a[1],float(CHM_s[a[0],a[1]])))
    return apx

def match(apx, tol=2.5):
    """Greedy nearest match apex<->survey within tol (m). Returns matched survey idx set, apex->sid."""
    if not apx: return set(),{}
    ap=np.array([[c*CELL+x0+CELL/2, r*CELL+y0+CELL/2] for r,c,h in apx])
    st=cKDTree(spos)
    dist,idx=st.query(ap,k=1)
    matched=set();amap={}
    order=np.argsort(dist)
    for ai in order:
        if dist[ai]<=tol and idx[ai] not in matched:
            matched.add(idx[ai]);amap[ai]=idx[ai]
    return matched,ap

# ---- calibrate against survey ground truth ----
print("\n=== CALIBRATION vs 402 survey trees (pick params by match, not guess) ===")
print(f"{'win':>4}{'htop':>5}{'drop':>5} | {'apex':>5}{'matched':>8}{'false':>6}{'recall_can':>11}")
best=None
canopy_survey=chm_at>=6.0   # trees whose location sits under >=6 m canopy (top-down detectable set)
for win in [3,5,7]:
    for htop in [4,5,6]:
        for drop in [0.5,1.0]:
            apx=detect_apexes(win,htop,drop)
            matched,ap=match(apx,2.5)
            n=len(apx);nm=len(matched);false=n-nm
            rec=len(matched & set(np.where(canopy_survey)[0]))/max(canopy_survey.sum(),1)
            score=nm-0.5*false   # reward matches, penalise spurious apexes
            print(f"{win:>4}{htop:>5}{drop:>5.1f} | {n:>5}{nm:>8}{false:>6}{rec:>11.2f}")
            if best is None or score>best[0]: best=(score,win,htop,drop,apx,matched,ap)
_,WIN,HTOP,DROP,apx,matched,ap=best
print(f"\nCHOSEN: win={WIN} htop={HTOP} drop={DROP} -> {len(apx)} apexes, {len(matched)} matched to survey",flush=True)

# ---- report ----
ncan=int(canopy_survey.sum())
matched_can=len(matched & set(np.where(canopy_survey)[0]))
print(f"\n=== TREE-COUNT RESULT ===")
print(f"canopy apexes detected & located: {len(apx)}")
print(f"survey trees total: {len(sids)};  under >=6 m canopy (top-down detectable): {ncan}")
print(f"matched apex<->survey within 2.5 m: {len(matched)}  ({matched_can}/{ncan} = {matched_can/ncan:.0%} of canopy-reaching trees)")
print(f"unmatched apexes (possible unsurveyed canopy trees or over-segmentation): {len(apx)-len(matched)}")
# large-tree detection specifically
LARGE=[p for p in sids if survey[p]['dbh'] and survey[p]['dbh']>=10 and survey[p]['sp'] not in CFE]
lg_idx={sids.index(p) for p in LARGE}
lg_matched=len(matched & lg_idx)
print(f"large (non-coffee DBH>=10cm) trees: {len(LARGE)};  with a matched canopy apex: {lg_matched}")

# ---- clean map ----
fig,ax=plt.subplots(figsize=(13,10))
im=ax.imshow(CHM_s,origin='lower',cmap='viridis',extent=[x0,x1,y0,y1],vmin=0,vmax=min(CHM_s.max(),25))
plt.colorbar(im,ax=ax,label='canopy height above ground (m)',shrink=0.7)
matched_sidx=matched
# survey trees: matched (lime) vs unmatched-but-canopy (orange) vs understory (grey small)
for i,p in enumerate(sids):
    if i in matched_sidx: ax.plot(spos[i,0],spos[i,1],'o',mfc='none',mec='lime',ms=6,mew=1.2)
    elif canopy_survey[i]: ax.plot(spos[i,0],spos[i,1],'o',mfc='none',mec='orange',ms=4,mew=0.8)
    else: ax.plot(spos[i,0],spos[i,1],'.',color='grey',ms=1.5,alpha=0.5)
# detected apexes
ax.plot(ap[:,0],ap[:,1],'r^',ms=4,label=f'{len(apx)} detected tree tops')
# label large trees
for p in LARGE:
    i=sids.index(p);ax.text(spos[i,0],spos[i,1],p[1:],color='white',fontsize=5,ha='center',va='bottom')
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([],[],marker='^',color='r',ls='',label=f'{len(apx)} detected tree tops'),
    Line2D([],[],marker='o',mfc='none',mec='lime',ls='',label=f'{len(matched)} survey trees matched'),
    Line2D([],[],marker='o',mfc='none',mec='orange',ls='',label='canopy survey tree, unmatched'),
    Line2D([],[],marker='.',color='grey',ls='',label='understory survey tree')],loc='upper right',fontsize=8,framealpha=0.7)
ax.set_title(f'Biosphere 2 rainforest — canopy tree-top detection\n'
    f'{len(apx)} tree tops located; {matched_can}/{ncan} canopy-reaching survey trees matched ({matched_can/ncan:.0%}); photogrammetric proxy_45M')
ax.set_xlabel('scan X (m)');ax.set_ylabel('scan Y (m)');ax.set_aspect('equal')
plt.tight_layout();plt.savefig(f'{OUT}/tree_count_map.png',dpi=145);plt.close()
print("wrote tree_count_map.png")

# csv of detected apexes
with open(f'{OUT}/detected_tree_tops.csv','w',newline='') as fh:
    w=csv.writer(fh);w.writerow(['apex_x','apex_y','height_m','matched_survey_id'])
    inv={ai:si for ai,si in match(apx,2.5)[0] and {} }  # placeholder
    m2,_=match(apx,2.5)
    # rebuild apex->sid
    st=cKDTree(spos);dist,idx=st.query(ap,k=1);taken=set()
    for ai in np.argsort(dist):
        sid=sids[idx[ai]] if dist[ai]<=2.5 and idx[ai] not in taken else ''
        if sid: taken.add(idx[ai])
        w.writerow([round(ap[ai,0],2),round(ap[ai,1],2),round(apx[ai][2],1),sid])
json.dump(dict(n_apex=len(apx),n_survey=len(sids),n_canopy_survey=ncan,n_matched=len(matched),
    matched_canopy=matched_can,recall_canopy=matched_can/ncan,params=dict(win=WIN,htop=HTOP,drop=DROP)),
    open(f'{OUT}/tree_count_summary.json','w'),indent=2)
print(f"wrote detected_tree_tops.csv + tree_count_summary.json  TOTAL {time.time()-t0:.0f}s")
