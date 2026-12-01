#!/opt/pointcloud/bin/python
"""ARCHIVED PROVENANCE — the ORIGINAL scan-height method. DO NOT use its output on the poster.

Kept in the repo so the height result is reproducible from VSC_Steen alone, and so nobody
re-derives its number by accident. This script takes the 99th percentile of z inside a 0.30 m
radius column above the stem. In a closed-canopy understory that column captures the OVERSTORY
CANOPY 6-23 m overhead, not the coffee plant: field heights are 0.8-2.7 m while this reports
6.5-23.5 m, a mean absolute error of 12.5 m (+843%). Verified 2026-07-30.

The height figure on the poster (poster_data_clean.fig7) instead uses the stem-segment estimate in
scan_vs_field.csv, which gives mean absolute error 0.885 m / Pearson r = -0.515 over n = 12.
"""
import csv, glob, os, numpy as np

CACHE='/data/talps_work/coffee_se/cache'
from poster_content import HS   # <repo>/HS — never hardcode a home path
DBHH=f'{HS}/DBH&Height 2025(Sheet1) (4).csv'

base={}
for r in csv.DictReader(open('/data/talps_work/coffee_se/base_reference.csv')):
    base[r['id']]=(float(r['base_z']), r['base_uncertain']=='True')

def num(s):
    try: return float(str(s).split(',')[0].replace('#DIV/0!','nan'))
    except: return np.nan

# field: col1=ID, col8=Height(cm)2025, col9=DBH2025avg, col20=Height(cm)2024
fld={}
rows=list(csv.reader(open(DBHH,encoding='utf-8',errors='replace')))
for row in rows[2:]:
    if len(row)<9 or not row[1].strip(): continue
    tid=row[1].strip()
    h25=num(row[8]) if len(row)>8 else np.nan
    h24=num(row[20]) if len(row)>20 else np.nan
    fld[tid]=(h25,h24)

def scan_h(x,y,z,sx,sy,bz,r):
    m=np.hypot(x-sx,y-sy)<r
    return float(np.percentile(z[m],99)-bz) if m.sum()>=10 else np.nan

out=[]
for f in sorted(glob.glob(f'{CACHE}/*.npz')):
    tid=os.path.basename(f)[:-4]; d=np.load(f)
    x,y,z=d['x'].astype('f8'),d['y'].astype('f8'),d['z'].astype('f8'); sx,sy=float(d['sx']),float(d['sy'])
    bz,unc=base[tid]; h25,h24=fld.get(tid,(np.nan,np.nan))
    h02,h03,h04=(scan_h(x,y,z,sx,sy,bz,r) for r in (0.2,0.3,0.4))
    out.append(dict(id=tid,unc=unc,fh25=h25,fh24=h24,
                    s02=h02*100,s03=h03*100,s04=h04*100,
                    zmax=(z.max()-bz)*100,npts=len(x)))

# ---- report ----
hdr=f"{'id':7}{'baseUnc':8}{'fld25':7}{'fld24':7}{'scan_r20':9}{'scan_r30':9}{'scan_r40':9}{'zmax':7}{'e25_r30':8}"
print(hdr); print('-'*len(hdr))
e25=[]; e25_rel=[]
for o in out:
    e=o['s03']-o['fh25'] if o['fh25']==o['fh25'] else np.nan
    if e==e and not o['unc']: e25.append(e)
    print(f"{o['id']:7}{str(o['unc']):8}{o['fh25']:<7.0f}{o['fh24']:<7.0f}"
          f"{o['s02']:<9.1f}{o['s03']:<9.1f}{o['s04']:<9.1f}{o['zmax']:<7.1f}{e:<+8.1f}")
e25=np.array(e25)
print(f"\nHEIGHT scan(r=0.30m,p99) vs FIELD 2025, reliable-base only (n={len(e25)}):")
print(f"  bias {e25.mean():+.1f} cm | MAE {np.abs(e25).mean():.1f} cm | RMSE {np.sqrt((e25**2).mean()):.1f} cm")
print(f"  Bland-Altman 95% limits of agreement: [{e25.mean()-1.96*e25.std():+.1f}, {e25.mean()+1.96*e25.std():+.1f}] cm")
# relative error
rel=np.array([ (o['s03']-o['fh25'])/o['fh25']*100 for o in out if o['fh25']==o['fh25'] and not o['unc'] ])
print(f"  mean relative error: {rel.mean():+.1f}%  (MAE {np.abs(rel).mean():.1f}%)")
print("\nNOTE: field year NOT yet epoch-matched to scan; fld25 vs fld24 spread shows annual growth magnitude.")
print("aperture columns (r20/r30/r40): if r20<<r40 the tall points are OFF-axis -> neighbour overhang / lean.")
