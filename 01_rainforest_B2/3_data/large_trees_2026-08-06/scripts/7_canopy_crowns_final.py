#!/usr/bin/env python
"""
Definitive canopy map (2026-08-06): 402 located trees + clean crowns for the 29 canopy-forming trees.

Seeds the crown watershed ONLY at the 29 field>=8 m trees (not all 402) -> no understory fragmentation,
no over-merging. Each canopy tree gets one radius-capped crown. All 402 trees plotted by field height.
Uses cached CHM; verified survey->scan transform; newest Height(cm)/DBH(cm) from the master list.
"""
import numpy as np, zipfile, csv, json, time, heapq
import xml.etree.ElementTree as ET
from scipy import ndimage as ndi
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
t0=time.time();OUT='/home/qim-group/Documents/HS_pt.2/03_DATA/large_trees_2026-08-06';CELL=0.25
d=np.load('/data/talps_work/coffee_se/registration_final.npz');R=d['R'];t=d['t']
def s2s(sx,sy):
    V=np.array([[-float(sx),float(sy)]]);P=V@R.T+t;return float(P[0,0]),float(P[0,1])
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
z=zipfile.ZipFile('/home/qim-group/Documents/HS_pt.2/Master_List_B2TRF_Trees_2026copy.xlsx')
ss=[''.join(x.text or '' for x in si.iter(NS+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(NS+'si')]
cc=lambda r:''.join(c for c in r if c.isalpha())
def cval(c):
    v=c.find(NS+'v');return '' if v is None else (ss[int(v.text)] if c.get('t')=='s' else v.text)
rows=[{cc(c.get('r')):cval(c) for c in r.findall(NS+'c')} for r in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(NS+'row')]
def num(s):
    try:return float(s)
    except:return None
HC=['AR','AI','Z','Q','N','K','I'];DP=[('AJ','AK'),('AA','AB'),('R','S'),('O','P'),('L','M'),('J',None),('H',None)]
def fh(r):
    for c in HC:
        v=num(r.get(c,''))
        if v and v>0:return v
    return None
def bd(r):
    for a,b in DP:
        va=num(r.get(a,''));vb=num(r.get(b,'')) if b else None
        v=[x for x in (va,vb) if x and x>0]
        if v:return sum(v)/len(v)
    return None
recs=[]
for r in rows[3:]:
    sp=r.get('A','').strip();pid=r.get('B','').strip();x=num(r.get('F',''));y=num(r.get('G',''))
    if sp and pid.startswith('R') and x is not None and y is not None:
        px,py=s2s(x,y);recs.append(dict(id=pid,sp=sp,px=px,py=py,fh=(fh(r)/100 if fh(r) else None),dbh=bd(r)))
cz=np.load(f'{OUT}/_chm_cache.npz');CHM=cz['CHM_s'];W=int(cz['W']);H=int(cz['H'])
pxs=np.array([r['px'] for r in recs]);pys=np.array([r['py'] for r in recs]);x0,y0=pxs.min()-8,pys.min()-8;x1,y1=x0+W*CELL,y0+H*CELL
def rc(px,py):return int(np.clip((py-y0)/CELL,0,H-1)),int(np.clip((px-x0)/CELL,0,W-1))
CAN=[r for r in recs if r['fh'] and r['fh']>=8];CAN.sort(key=lambda r:-r['fh'])
print(f"402 trees; {len(CAN)} canopy-forming (field>=8m)  {time.time()-t0:.0f}s",flush=True)

# ---- watershed seeded ONLY at the canopy trees ----
HMIN=5.0;RCAP=int(round(8.0/CELL))
labels=np.zeros((H,W),np.int32);apex={};heap=[];NB=[(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]
for k,r in enumerate(CAN,1):
    r0,c0=rc(r['px'],r['py'])
    rr=slice(max(r0-8,0),min(r0+9,H));ccx=slice(max(c0-8,0),min(c0+9,W))   # snap to apex within 2 m
    sub=CHM[rr,ccx];ai=np.unravel_index(np.argmax(sub),sub.shape);ar,ac=rr.start+ai[0],ccx.start+ai[1]
    if labels[ar,ac]==0:
        labels[ar,ac]=k;apex[k]=(ar,ac,r['id']);heapq.heappush(heap,(-float(CHM[ar,ac]),ar,ac,k))
while heap:
    _,r_,c_,k=heapq.heappop(heap);ar,ac,_=apex[k]
    for dr,dc in NB:
        nr,nc=r_+dr,c_+dc
        if 0<=nr<H and 0<=nc<W and labels[nr,nc]==0 and CHM[nr,nc]>=HMIN and ((nr-ar)**2+(nc-ac)**2)<=RCAP*RCAP:
            labels[nr,nc]=k;heapq.heappush(heap,(-float(CHM[nr,nc]),nr,nc,k))
print(f"crowns for {len(apex)} canopy trees  {time.time()-t0:.0f}s",flush=True)

# ---- crown metrics ----
id2k={apex[k][2]:k for k in apex};out=[]
for r in CAN:
    k=id2k.get(r['id']);
    if k is None:out.append(dict(id=r['id'],sp=r['sp'],field_h_m=round(r['fh'],1),dbh_cm=(round(r['dbh'],1) if r['dbh'] else ''),crown_area_m2='',crown_r_m='',apex_h_m=''));continue
    mk=labels==k;area=int(mk.sum())*CELL*CELL;ah=float(CHM[apex[k][0],apex[k][1]])
    out.append(dict(id=r['id'],sp=r['sp'],field_h_m=round(r['fh'],1),dbh_cm=(round(r['dbh'],1) if r['dbh'] else ''),
        crown_area_m2=round(area,1),crown_r_m=round(np.sqrt(area/np.pi),2),apex_h_m=round(ah,1)))
print(f"\n{'id':7s}{'sp':10s}{'fieldH':>7s}{'DBH':>6s}{'apexH':>7s}{'crownA':>8s}{'crownR':>7s}")
for r in out: print(f"{r['id']:7s}{r['sp']:10s}{r['field_h_m']:7.1f}{str(r['dbh_cm']):>6s}{str(r['apex_h_m']):>7s}{str(r['crown_area_m2']):>8s}{str(r['crown_r_m']):>7s}")
areas=[r['crown_area_m2'] for r in out if r['crown_area_m2']!='']
print(f"\ncanopy crowns: n={len(areas)}  crown area med={np.median(areas):.0f} m2  total canopy covered={sum(areas):.0f} m2")

# ---- figure ----
fig,ax=plt.subplots(figsize=(14,11))
im=ax.imshow(CHM,origin='lower',cmap='viridis',extent=[x0,x1,y0,y1],vmin=0,vmax=min(CHM.max(),25))
plt.colorbar(im,ax=ax,label='canopy height above ground (m)',shrink=0.65)
for k in apex:
    ax.contour((labels==k).astype(float),levels=[0.5],colors='white',linewidths=1.1,extent=[x0,x1,y0,y1],origin='lower')
# all 402 trees, size~DBH, understory small grey
for r in recs:
    if r['fh'] and r['fh']>=8:continue
    ax.plot(r['px'],r['py'],'.',color='0.75',ms=max((r['dbh'] or 2)*0.5,1.5),alpha=0.55)
for r in CAN:
    ax.plot(r['px'],r['py'],'o',mfc='red',mec='white',ms=7,mew=0.8)
    ax.text(r['px'],r['py'],r['id'][1:],color='white',fontsize=6,ha='center',va='bottom',weight='bold')
ax.legend(handles=[Line2D([],[],marker='o',mfc='red',mec='white',ls='',label=f'{len(CAN)} canopy-forming trees (field ≥8 m)'),
    Line2D([],[],marker='.',color='0.75',ls='',label=f'{len(recs)-len(CAN)} understory/midstory trees'),
    Line2D([],[],color='white',label='delineated canopy crown')],loc='upper right',fontsize=9,framealpha=0.7)
ax.set_title(f'Biosphere 2 rainforest — canopy crown map\n'
    f'{len(CAN)} canopy-forming trees delineated over {len(recs)} located trees; total crown cover {sum(areas):.0f} m² (photogrammetric proxy_45M)')
ax.set_xlabel('scan X (m)');ax.set_ylabel('scan Y (m)');ax.set_aspect('equal')
plt.tight_layout();plt.savefig(f'{OUT}/canopy_crowns_final.png',dpi=150);plt.close()
print("wrote canopy_crowns_final.png")
with open(f'{OUT}/canopy_crown_metrics.csv','w',newline='') as fhd:
    w=csv.DictWriter(fhd,fieldnames=list(out[0].keys()));w.writeheader();w.writerows(out)
json.dump(dict(n_trees=len(recs),n_canopy=len(CAN),n_crowns=len(areas),crown_area_med=float(np.median(areas)),total_crown_m2=float(sum(areas))),open(f'{OUT}/canopy_crown_summary.json','w'),indent=2)
print(f"wrote canopy_crown_metrics.csv + summary  TOTAL {time.time()-t0:.0f}s")
