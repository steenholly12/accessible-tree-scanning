#!/usr/bin/env python
"""
Wood-vs-leaf test on PHOTOGRAMMETRIC data (2026-08-06).

Provenance verified this session: stem_band.laz / rainforest_full.laz are single-return, zero-
intensity, RGB — i.e. structure-from-motion, NOT LiDAR. So multi-return & intensity wood-leaf are
impossible. The ONLY radiometric channel is COLOUR. This tests whether a per-point wood-vs-leaf
COLOUR filter (strip green foliage, keep brown/grey bark) isolates trunks where raw geometry could not.

Method: classify each point woody via colour, keep woody points, re-run the v3 tight arc-fit trunk
detector on the woody-only cloud, with the SAME control (coffee + empty) and DBH validation. Sweep the
colour threshold so the result is shown, not assumed.
"""
import numpy as np, laspy, csv, time, zipfile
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
CFE={'CofAra','TheCac','CofCan'}
klass={r['id']:r['klass'] for r in csv.DictReader(open('/home/qim-group/VSC_Steen/HS_pt.2/03_DATA/scan_analysis_results/tree_matches_classified.csv'))}
LARGE=[(pid,sp,*s2s(sx,sy),dbh) for pid,(sp,sx,sy,dbh) in survey.items() if dbh and dbh>=10 and sp not in CFE]
LARGE.sort(key=lambda r:-r[-1])
COFFEE=[(pid,sp,*s2s(sx,sy),survey[pid][3]) for pid,(sp,sx,sy,dbh) in survey.items() if sp in CFE and klass.get(pid)=='CONFIDENT']

las=laspy.read('/data/talps_work/coffee_se/stem_band.laz')
X=np.asarray(las.x);Y=np.asarray(las.y);HAG=np.asarray(las.HeightAboveGround)
Rc=np.asarray(las.red).astype(np.float32);Gc=np.asarray(las.green).astype(np.float32);Bc=np.asarray(las.blue).astype(np.float32)
EXG=2*Gc-Rc-Bc                       # >0 leaf (green-excess), <=0 bark/grey/brown
bright=(Rc+Gc+Bc)/3
print(f"loaded {time.time()-t0:.0f}s ({len(X):,} pts)",flush=True)
print("\n=== whole-cloud colour distribution ===")
for name,arr in [('EXG(2G-R-B)',EXG),('R-G',Rc-Gc),('brightness',bright)]:
    p=np.percentile(arr,[5,25,50,75,95]);print(f"  {name:12s}: p5={p[0]:6.1f} p25={p[1]:6.1f} med={p[2]:6.1f} p75={p[3]:6.1f} p95={p[4]:6.1f}")
print(f"  frac EXG<=0 (bark-candidate): {np.mean(EXG<=0):.3f}   frac EXG<=-10: {np.mean(EXG<=-10):.3f}")

allpos=np.array([[s2s(sx,sy)] for _,(_,sx,sy,_) in survey.items()]).reshape(-1,2)
rng=np.random.default_rng(7)

BREAST=(0.80,1.00)
def kasa(x,y):
    A=np.column_stack([x,y,np.ones_like(x)]);b=x*x+y*y
    sol,*_=np.linalg.lstsq(A,b,rcond=None);cx,cy=sol[0]/2,sol[1]/2
    return cx,cy,np.sqrt(max(sol[2]+cx*cx+cy*cy,1e-9))

def make_detector(tree, Xs, Ys, Hs):
    def detect(px,py):
        idx=np.asarray(tree.query_ball_point([px,py],1.3))
        if len(idx)<30:return None
        xs,ys,hs=Xs[idx],Ys[idx],Hs[idx]
        br=(hs>=BREAST[0])&(hs<=BREAST[1])
        if br.sum()<15:return None
        bx,by=xs[br],ys[br]
        sel=np.hypot(bx-px,by-py)<=0.6
        if sel.sum()<15:return None
        gx=np.round(bx[sel]/0.05);gy=np.round(by[sel]/0.05)
        cells,counts=np.unique(np.column_stack([gx,gy]),axis=0,return_counts=True)
        ck=cells[counts.argmax()];cx,cy=ck[0]*0.05,ck[1]*0.05
        r=0.12;win=0.22
        for _ in range(5):
            m=np.hypot(bx-cx,by-cy)<=win
            if m.sum()<10:break
            fx,fy=bx[m],by[m];c2x,c2y,r=kasa(fx,fy)
            resid=np.abs(np.hypot(fx-c2x,fy-c2y)-r);inl=resid<=0.03
            if inl.sum()>=8:cx,cy,r=kasa(fx[inl],fy[inl])
            else:cx,cy=c2x,c2y
            r=min(max(r,0.03),0.9);win=min(max(r+0.06,0.12),0.6)
        m=np.hypot(bx-cx,by-cy)<=win;fx,fy=bx[m],by[m]
        if len(fx)<10:return None
        resid=np.abs(np.hypot(fx-cx,fy-cy)-r);inl=resid<=0.03;n_in=int(inl.sum())
        frac=n_in/len(fx);rms=float(np.sqrt(np.mean(resid[inl]**2))) if n_in>=5 else 9.9
        ang=np.arctan2(fy[inl]-cy,fx[inl]-cx) if n_in>=5 else np.array([0.0])
        cov=len(np.unique((ang//(np.pi/12)).astype(int)))/24.0
        return dict(r=r,diam=2*r,n_in=n_in,frac=frac,rms=rms,cov=cov)
    return detect

def fires(f):
    return bool(f and f['r']>=0.05 and f['r']<=0.9 and f['frac']>=0.65 and f['rms']<=0.018 and f['n_in']>=15)

print("\n=== WOOD-COLOUR FILTER SWEEP (keep points with EXG <= thr) ===")
print(f"{'EXG<=':>6}{'wood_pts':>12}{'wood_frac':>10} | {'LARGE':>9}{'COFFEE':>9}{'CTRL':>9}{'diam_r':>8}{'medErr':>8}")
for thr in [999, 0, -10, -20, -30]:      # 999 = no filter (baseline)
    keep = EXG <= thr if thr<999 else np.ones(len(X),bool)
    if keep.sum()<50000:
        print(f"{thr:6d}{keep.sum():12,}{np.mean(keep):10.3f} | (too few woody points)"); continue
    Xk,Yk,Hk=X[keep],Y[keep],HAG[keep]
    tree=cKDTree(np.column_stack([Xk,Yk]))
    det=make_detector(tree,Xk,Yk,Hk)
    rL=[(pid,dbh,det(px,py)) for pid,sp,px,py,dbh in LARGE]
    rC=[det(px,py) for pid,sp,px,py,dbh in COFFEE]
    alr=cKDTree(allpos);ctrl=[]
    r2=np.random.default_rng(7)
    while len(ctrl)<80:
        rx=r2.uniform(X.min(),X.max());ry=r2.uniform(Y.min(),Y.max())
        if alr.query([rx,ry])[0]>=1.5 and len(tree.query_ball_point([rx,ry],0.5))>5: ctrl.append((rx,ry))
    rK=[det(px,py) for px,py in ctrl]
    L=sum(fires(f) for *_,f in rL);C=sum(fires(f) for f in rC);K=sum(fires(f) for f in rK)
    val=np.array([(dbh,f['diam']*100) for pid,dbh,f in rL if fires(f) and dbh])
    dr=(np.corrcoef(val[:,0],val[:,1])[0,1] if len(val)>=3 else float('nan'))
    me=(np.median(np.abs(val[:,1]-val[:,0])) if len(val)>=3 else float('nan'))
    lbl='none' if thr==999 else str(thr)
    print(f"{lbl:>6}{keep.sum():12,}{np.mean(keep):10.3f} | {L:4}/{len(LARGE):<4}{C:4}/{len(COFFEE):<4}{K:4}/80  {dr:7.2f}{me:8.1f}",flush=True)
print(f"\nTOTAL {time.time()-t0:.0f}s")
