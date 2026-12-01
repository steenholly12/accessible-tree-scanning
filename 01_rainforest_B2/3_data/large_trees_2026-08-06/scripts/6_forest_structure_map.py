#!/usr/bin/env python
"""
Forest-structure map: all 402 located trees over the cloud canopy roof (2026-08-06).

Finding that drove this: 390/402 surveyed trees have field height <= a few metres (median 1.3 m) —
they are UNDERSTORY beneath a 15-25 m closed canopy formed by only ~29 tall individuals. Blind
top-down crown detection therefore caps low (the canopy is nearly continuous and made of few trees).
The clear, high-count, truthful product is the layered structure map: cloud canopy height model (the
roof) + every surveyed tree located and coloured by MEASURED field height, with the true canopy-
forming trees (field height >= 8 m) identified, counted, and labelled.

Cloud contribution validated where it can be: for tall trees (field >= 8 m) cloud canopy-top vs field
height correlate (r~0.4); across understory it does not (the cloud sees the roof, not the plant).
Uses cached CHM. Verified survey->scan transform. Field height = newest non-empty Height (cm) column.
"""
import numpy as np, zipfile, csv, json, time
import xml.etree.ElementTree as ET
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
t0=time.time()
OUT='/home/qim-group/Documents/HS_pt.2/03_DATA/large_trees_2026-08-06';CELL=0.25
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
HCOLS=['AR','AI','Z','Q','N','K','I']        # Height(cm) newest-first
DPAIRS=[('AJ','AK'),('AA','AB'),('R','S'),('O','P'),('L','M'),('J',None),('H',None)]
def fh(r):
    for c in HCOLS:
        v=num(r.get(c,''))
        if v and v>0:return v
    return None
def bd(r):
    for a,b in DPAIRS:
        va=num(r.get(a,''));vb=num(r.get(b,'')) if b else None
        v=[x for x in (va,vb) if x and x>0]
        if v:return sum(v)/len(v)
    return None
CFE={'CofAra','TheCac','CofCan'}
recs=[]
for r in rows[3:]:
    sp=r.get('A','').strip();pid=r.get('B','').strip();x=num(r.get('F',''));y=num(r.get('G',''))
    if sp and pid.startswith('R') and x is not None and y is not None:
        px,py=s2s(x,y);recs.append(dict(id=pid,sp=sp,px=px,py=py,fh=fh(r),dbh=bd(r)))
print(f"trees: {len(recs)}",flush=True)
cz=np.load(f'{OUT}/_chm_cache.npz');CHM=cz['CHM_s'];W=int(cz['W']);H=int(cz['H'])
pxs=np.array([r['px'] for r in recs]);pys=np.array([r['py'] for r in recs])
x0,y0=pxs.min()-8,pys.min()-8;x1,y1=x0+W*CELL,y0+H*CELL
def loc_top(px,py,rad=4):
    c=int(np.clip((px-x0)/CELL,0,W-1));r=int(np.clip((py-y0)/CELL,0,H-1))
    return float(CHM[max(r-rad,0):r+rad+1,max(c-rad,0):c+rad+1].max())
for r in recs:
    r['cloud_top']=loc_top(r['px'],r['py']); r['fh_m']=r['fh']/100 if r['fh'] else None

# ---- height-class structure ----
fhm=np.array([r['fh_m'] for r in recs if r['fh_m'] is not None])
classes=[('emergent (>=15 m)',15,999),('canopy (8-15 m)',8,15),('midstory (3-8 m)',3,8),
         ('understory (1-3 m)',1,3),('ground (<1 m)',0,1)]
print("\n=== FOREST HEIGHT STRUCTURE (field-measured) ===")
counts={}
for nm,lo,hi in classes:
    n=int(np.sum((fhm>=lo)&(fhm<hi)));counts[nm]=n
    print(f"  {nm:20s}: {n:3d} trees")
canopy_trees=[r for r in recs if r['fh_m'] and r['fh_m']>=8]
print(f"\nCANOPY-FORMING trees (field >=8 m): {len(canopy_trees)}  — these make the closed canopy")
print(f"validation (field>=8 m): cloud canopy-top vs field height r="
      f"{np.corrcoef([r['fh_m'] for r in canopy_trees],[r['cloud_top'] for r in canopy_trees])[0,1]:.2f}")

# ---- MAP ----
fig,(ax,axh)=plt.subplots(1,2,figsize=(19,10),gridspec_kw={'width_ratios':[3,1]})
im=ax.imshow(CHM,origin='lower',cmap='Greys_r',extent=[x0,x1,y0,y1],vmin=0,vmax=min(CHM.max(),25),alpha=0.85)
plt.colorbar(im,ax=ax,label='cloud canopy height (m) — the roof',shrink=0.6)
fhs=np.array([r['fh_m'] if r['fh_m'] else 0 for r in recs])
sc=ax.scatter(pxs,pys,c=fhs,cmap='turbo',s=[max((r['dbh'] or 3)*1.4,6) for r in recs],
              vmin=0,vmax=20,edgecolors='k',linewidths=0.3)
plt.colorbar(sc,ax=ax,label='tree field height (m); point size ~ DBH',shrink=0.6)
for r in canopy_trees:
    ax.text(r['px'],r['py'],r['id'][1:],color='cyan',fontsize=6,ha='center',va='bottom',weight='bold')
ax.set_title(f'Biosphere 2 rainforest — {len(recs)} located trees over the canopy roof\n'
             f'{len(canopy_trees)} canopy-forming (field >=8 m, cyan labels); '
             f'{counts["understory (1-3 m)"]+counts["ground (<1 m)"]} understory beneath them')
ax.set_xlabel('scan X (m)');ax.set_ylabel('scan Y (m)');ax.set_aspect('equal')
# height profile bar
names=[c[0] for c in classes];vals=[counts[n] for n in names]
axh.barh(range(len(names)),vals,color=['#d7191c','#fdae61','#a6d96a','#66bd63','#1a9850'][::1])
axh.set_yticks(range(len(names)));axh.set_yticklabels(names,fontsize=9);axh.invert_yaxis()
for i,v in enumerate(vals): axh.text(v+2,i,str(v),va='center',fontsize=9)
axh.set_xlabel('tree count');axh.set_title('vertical structure')
plt.tight_layout();plt.savefig(f'{OUT}/forest_structure_map.png',dpi=145);plt.close()
print("wrote forest_structure_map.png")

with open(f'{OUT}/all_trees_located.csv','w',newline='') as fh_:
    w=csv.DictWriter(fh_,fieldnames=['id','sp','px','py','dbh','field_height_m','cloud_canopy_top_m','layer'])
    w.writeheader()
    for r in recs:
        h=r['fh_m'];layer=next((nm for nm,lo,hi in classes if h is not None and lo<=h<hi),'unknown')
        w.writerow(dict(id=r['id'],sp=r['sp'],px=round(r['px'],2),py=round(r['py'],2),
            dbh=r['dbh'],field_height_m=h,cloud_canopy_top_m=round(r['cloud_top'],1),layer=layer))
json.dump(dict(n_trees=len(recs),structure=counts,n_canopy_forming=len(canopy_trees)),
    open(f'{OUT}/forest_structure_summary.json','w'),indent=2)
print(f"wrote all_trees_located.csv + summary  TOTAL {time.time()-t0:.0f}s")
