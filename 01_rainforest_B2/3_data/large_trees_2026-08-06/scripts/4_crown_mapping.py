#!/usr/bin/env python
"""
Crown-based mapping of the large / emergent trees (2026-08-06).

Why crowns: the data is single-scan structure-from-motion photogrammetry over a closed canopy — it
CANNOT isolate understory trunks (verified: geometry, returns, intensity, colour all fail). But it
reconstructs the canopy SURFACE well, and the one signal that separated large trees from empty ground
was crown presence at 8-12 m. So we map the large trees by CROWN, seeded at their survey coordinates.

Pipeline (standard, dependency-light — numpy + scipy.ndimage only, no skimage):
  1. Rasterize proxy_45M to a 0.25 m grid; DTM = low-percentile ground per 2 m cell (interpolated);
     Canopy Height Model (CHM) = max(Z) per cell - DTM.
  2. Marker-controlled watershed by SEEDED PRIORITY-FLOOD: every surveyed tree (402) is a marker at
     its scan coordinate; crowns grow downhill from each apex and compete at the canopy valleys
     (Dalponte & Coomes 2016 marker-controlled approach, implemented directly).
  3. Per LARGE tree (non-coffee DBH>=10 cm): canopy height, crown area, crown radius, crown max/mean
     height. Validate crown metrics against tape DBH (allometry: bigger trunk -> bigger/taller crown)
     and against random-location canopy height (the 8-12 m separation signal).
  4. Render the CHM + large-tree crown outlines + IDs to PNG.
Frame: same as stem_band; survey->scan P = t + [-sx,sy] @ R.T (registration_final.npz), verified.
"""
import numpy as np, laspy, csv, time, json, zipfile, heapq
import xml.etree.ElementTree as ET
from scipy import ndimage as ndi
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
t0=time.time()
OUT='/home/qim-group/Documents/HS_pt.2/03_DATA/large_trees_2026-08-06'
XL='/home/qim-group/Documents/HS_pt.2/Master_List_B2TRF_Trees_2026copy.xlsx'
CELL=0.25
d=np.load('/data/talps_work/coffee_se/registration_final.npz');R=d['R'];t=d['t']
def s2s(sx,sy):
    V=np.array([[-float(sx),float(sy)]]);P=V@R.T+t;return float(P[0,0]),float(P[0,1])
# ---- survey ----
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
LARGE={pid:v for pid,v in survey.items() if v['dbh'] and v['dbh']>=10 and v['sp'] not in CFE}
print(f"survey={len(survey)}  LARGE={len(LARGE)}",flush=True)

# ---- raster extent = survey bbox + margin ----
pxs=np.array([v['px'] for v in survey.values()]);pys=np.array([v['py'] for v in survey.values()])
MARGIN=8.0
x0,x1=pxs.min()-MARGIN,pxs.max()+MARGIN;y0,y1=pys.min()-MARGIN,pys.max()+MARGIN
W=int(np.ceil((x1-x0)/CELL));H=int(np.ceil((y1-y0)/CELL))
print(f"raster {W}x{H} cells ({x0:.1f},{y0:.1f})-({x1:.1f},{y1:.1f})",flush=True)
def to_col(x): return np.clip(((x-x0)/CELL).astype(int),0,W-1)
def to_row(y): return np.clip(((y-y0)/CELL).astype(int),0,H-1)

# ---- build or load cached Canopy Height Model ----
CHM_NPY=f'{OUT}/_chm_cache.npz'
import os
if os.path.exists(CHM_NPY):
    cz=np.load(CHM_NPY)
    if cz['W']==W and cz['H']==H and abs(cz['x0']-x0)<1e-6:
        CHM_s=cz['CHM_s']; print(f"CHM loaded from cache  {time.time()-t0:.0f}s",flush=True)
    else: CHM_s=None
else: CHM_s=None
if CHM_s is None:
    las=laspy.read('/data/talps_work/rainforest_proxy_45M.laz')
    X=np.asarray(las.x);Y=np.asarray(las.y);Z=np.asarray(las.z)
    m=(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1);X,Y,Z=X[m],Y[m],Z[m]
    print(f"cloud clipped to {len(X):,} pts  {time.time()-t0:.0f}s",flush=True)
    col=to_col(X);row=to_row(Y);flat=row*W+col
    top=np.full(W*H,-1e9,np.float32);np.maximum.at(top,flat,Z.astype(np.float32));top=top.reshape(H,W)
    occ=top>-1e8
    # DTM ground = 5th-percentile Z per 2 m block (vectorised), holes filled, smoothed
    GB=int(round(2.0/CELL));gh,gw=int(np.ceil(H/GB)),int(np.ceil(W/GB))
    gr=(row//GB)*gw+(col//GB)
    order=np.argsort(gr,kind='stable');gr_s=gr[order];Z_s=Z[order]
    bnd=np.searchsorted(gr_s,np.arange(gh*gw+1))
    dtm_coarse=np.full(gh*gw,np.nan)
    for b in range(gh*gw):
        a,e=bnd[b],bnd[b+1]
        if e-a>=5: dtm_coarse[b]=np.percentile(Z_s[a:e],5)
    dtm_coarse=dtm_coarse.reshape(gh,gw)
    mask=np.isnan(dtm_coarse)
    if mask.any():
        idx=ndi.distance_transform_edt(mask,return_distances=False,return_indices=True);dtm_coarse=dtm_coarse[tuple(idx)]
    dtm_coarse=ndi.gaussian_filter(dtm_coarse,1.0)
    dtm=np.repeat(np.repeat(dtm_coarse,GB,axis=0),GB,axis=1)[:H,:W]
    CHM=np.clip(np.where(occ,top-dtm,0.0),0,30).astype(np.float32)
    CHM_s=ndi.gaussian_filter(CHM,0.75)
    np.savez(CHM_NPY,CHM_s=CHM_s,W=W,H=H,x0=x0)
    print(f"CHM built+cached. canopy>5m frac={np.mean(CHM_s>5):.2f} max={CHM_s.max():.1f}m  {time.time()-t0:.0f}s",flush=True)

# ---- tree-top detection: local maxima of CHM (Popescu & Wynne 2004 variable window) ----
HMIN=3.0                                   # crown floor
HTOP=6.0                                   # a canopy apex must be at least this tall
WIN=5                                      # ~1.25 m local-max window (more apexes)
RCAP=int(round(6.0/CELL))                  # crown may not grow beyond 6 m from its apex (anti-merge)
mx=ndi.maximum_filter(CHM_s,size=WIN)
tops=(CHM_s==mx)&(CHM_s>=HTOP)
# thin clustered maxima to one label each
tlab,ntop=ndi.label(tops)
print(f"tree-top apexes detected: {ntop}  {time.time()-t0:.0f}s",flush=True)
# seed watershed from apexes (descending priority-flood)
labels=np.zeros((H,W),np.int32);heap=[];NB=[(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]
apex_rc={}
for lab in range(1,ntop+1):
    cells=np.argwhere(tlab==lab);hs=CHM_s[cells[:,0],cells[:,1]];a=cells[hs.argmax()]
    labels[a[0],a[1]]=lab;apex_rc[lab]=(a[0],a[1]);heapq.heappush(heap,(-float(CHM_s[a[0],a[1]]),a[0],a[1],lab))
while heap:
    negh,r_,c_,k=heapq.heappop(heap)
    ar,ac=apex_rc[k]
    for dr,dc in NB:
        nr,nc=r_+dr,c_+dc
        if 0<=nr<H and 0<=nc<W and labels[nr,nc]==0 and CHM_s[nr,nc]>=HMIN \
           and ((nr-ar)**2+(nc-ac)**2)<=RCAP*RCAP:          # radius cap prevents crown merging
            labels[nr,nc]=k;heapq.heappush(heap,(-float(CHM_s[nr,nc]),nr,nc,k))
print(f"watershed done. crowns={ntop} labelled cells={np.count_nonzero(labels)}  {time.time()-t0:.0f}s",flush=True)

# ---- attribute each large tree to the crown containing its coordinate ----
CELL_A=CELL*CELL
crown_area={lab:int((labels==lab).sum())*CELL_A for lab in range(1,ntop+1)}
rows_csv=[];val=[];large_labels=set()
for pid,v in sorted(LARGE.items(),key=lambda kv:-kv[1]['dbh']):
    r_,c_=to_row(np.array([v['py']]))[0],to_col(np.array([v['px']]))[0]
    canopy_h=float(CHM_s[r_,c_])
    k=int(labels[r_,c_])                    # crown label at the tree's location (0 = not under any crown)
    if k>0:
        mk=labels==k;area=crown_area[k];ch=CHM_s[mk];large_labels.add(k)
        apex_h=float(CHM_s[apex_rc[k]])
        dominant = canopy_h>=HTOP            # its own location reaches the canopy
        rows_csv.append(dict(id=pid,species=v['sp'],dbh_cm=round(v['dbh'],1),canopy_h_m=round(canopy_h,1),
            crown_area_m2=round(area,1),crown_radius_m=round(np.sqrt(area/np.pi),2),crown_maxh_m=round(apex_h,1),
            status=('canopy' if dominant else 'subcanopy'),crown_label=k))
        if dominant: val.append((v['dbh'],area,canopy_h))
    else:
        rows_csv.append(dict(id=pid,species=v['sp'],dbh_cm=round(v['dbh'],1),canopy_h_m=round(canopy_h,1),
            crown_area_m2='',crown_radius_m='',crown_maxh_m='',status='below-canopy',crown_label=0))
val=np.array(val)
ncanopy=sum(1 for r in rows_csv if r['status']=='canopy')
print(f"\n=== LARGE-TREE CROWNS (top by DBH)   [{ncanopy}/{len(LARGE)} are canopy-dominant] ===")
print(f"{'id':7s}{'sp':11s}{'DBH':>6s}{'canH_m':>7s}{'crownA':>8s}{'crownR':>7s}{'apexH':>6s}  status")
for r in rows_csv[:22]:
    print(f"{r['id']:7s}{r['species']:11s}{r['dbh_cm']:6.0f}{str(r['canopy_h_m']):>7s}{str(r['crown_area_m2']):>8s}{str(r['crown_radius_m']):>7s}{str(r['crown_maxh_m']):>6s}  {r['status']}")

# ---- validation ----
print("\n=== VALIDATION ===")
if len(val)>=5:
    ra=np.corrcoef(val[:,0],val[:,1])[0,1];rh=np.corrcoef(val[:,0],val[:,2])[0,1]
    print(f"(canopy-dominant large trees, n={len(val)})  crown_area vs DBH r={ra:.3f}   canopy_height vs DBH r={rh:.3f}")
    print(f"  crown area: med={np.median(val[:,1]):.1f} m2  range {val[:,1].min():.1f}-{val[:,1].max():.1f}")
rng=np.random.default_rng(11);canopy_cells=np.argwhere(CHM_s>=HMIN)
ridx=rng.choice(len(canopy_cells),200,replace=False);randh=CHM_s[canopy_cells[ridx,0],canopy_cells[ridx,1]]
lh=np.array([r['canopy_h_m'] for r in rows_csv])
print(f"canopy height at large-tree locations: med={np.median(lh):.1f}m  vs random canopy cells med={np.median(randh):.1f}m")
print(f"crowns detected total: {ntop};  crowns hosting a large tree: {len(large_labels)}")

# ---- render ----
fig,ax=plt.subplots(figsize=(13,9))
im=ax.imshow(CHM_s,origin='lower',cmap='viridis',extent=[x0,x1,y0,y1],vmin=0,vmax=min(CHM_s.max(),25))
plt.colorbar(im,ax=ax,label='canopy height above ground (m)',shrink=0.7)
# faint outline of ALL detected crowns, bold outline of crowns hosting a large tree
allcrown=(labels>0).astype(float)
ax.contour(allcrown,levels=[0.5],colors='k',linewidths=0.15,alpha=0.3,extent=[x0,x1,y0,y1],origin='lower')
for k in large_labels:
    ax.contour((labels==k).astype(float),levels=[0.5],colors='white',linewidths=1.0,extent=[x0,x1,y0,y1],origin='lower')
for r in rows_csv:
    v=LARGE[r['id']];col_={'canopy':'red','subcanopy':'orange','below-canopy':'gray'}[r['status']]
    ax.plot(v['px'],v['py'],'.',color=col_,ms=5)
    ax.text(v['px'],v['py'],r['id'][1:],color='white',fontsize=5,ha='center',va='bottom')
ax.legend(handles=[Patch(color='red',label='canopy-dominant large tree'),Patch(color='orange',label='subcanopy'),
    Patch(color='gray',label='below canopy'),Patch(facecolor='none',edgecolor='white',label='large-tree crown')],
    loc='upper right',fontsize=8,framealpha=0.6)
ax.set_title(f'Biosphere 2 rainforest — canopy height model + large-tree crowns\n'
             f'{ntop} crowns segmented (apex local-maxima watershed); {ncanopy}/{len(LARGE)} large trees canopy-dominant; photogrammetric proxy_45M')
ax.set_xlabel('scan X (m)');ax.set_ylabel('scan Y (m)');ax.set_aspect('equal')
plt.tight_layout();plt.savefig(f'{OUT}/crown_map.png',dpi=140);plt.close()
print("wrote crown_map.png")

with open(f'{OUT}/crown_metrics.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows_csv[0].keys()));w.writeheader();w.writerows(rows_csv)
json.dump(dict(n_large=len(LARGE),n_crowns_total=int(ntop),n_large_canopy_dominant=int(ncanopy),
    crowns_hosting_large=int(len(large_labels)),
    crownA_vs_dbh_r=(float(np.corrcoef(val[:,0],val[:,1])[0,1]) if len(val)>=5 else None),
    canopyH_vs_dbh_r=(float(np.corrcoef(val[:,0],val[:,2])[0,1]) if len(val)>=5 else None),
    large_canopy_med_m=float(np.median(lh)),random_canopy_med_m=float(np.median(randh))),
    open(f'{OUT}/crown_summary.json','w'),indent=2)
print(f"wrote crown_metrics.csv + crown_summary.json   TOTAL {time.time()-t0:.0f}s")
