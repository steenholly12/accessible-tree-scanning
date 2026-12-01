#!/usr/bin/env python
"""
Large-diameter tree trunk detection v2 — CIRCLE-FIT method (2026-08-06).

v1 finding: a density / vertical-continuity detector is NON-SPECIFIC (fired on 21/36 large
trees but also 45/54 coffee and 57/80 empty ground; cloud-vs-DBH diameter r=-0.107). Understory
foliage around a large tree forms the same dense vertically-continuous blob a thin stem does.

v2 hypothesis: a real trunk cross-section is a COMPACT, SHARP-EDGED, roughly CIRCULAR arc of
points that foliage cannot fake. So instead of thresholding density, FIT A CIRCLE to the breast-
slice points (standard terrestrial-laser stem method, Kasa algebraic fit + robust reweighting)
and use the FIT QUALITY (inlier fraction, RMS residual) as the discriminator, and the fitted
radius as the diameter estimate to validate against tape DBH.

Same negative control as v1 (CONFIDENT coffee stems + random empty vegetated locations).
Same verified transform + dense cloud. Dumps feature DISTRIBUTIONS so separation is shown, not asserted.
"""
import numpy as np, laspy, csv, time, json, zipfile
import xml.etree.ElementTree as ET
from scipy.spatial import cKDTree

t0 = time.time()
OUT = '/home/qim-group/Documents/HS_pt.2/03_DATA/large_trees_2026-08-06'
XL  = '/home/qim-group/Documents/HS_pt.2/Master_List_B2TRF_Trees_2026copy.xlsx'
CLOUD = '/data/talps_work/coffee_se/stem_band.laz'
NPZ = '/data/talps_work/coffee_se/registration_final.npz'
TM  = '/home/qim-group/VSC_Steen/HS_pt.2/03_DATA/scan_analysis_results/tree_matches_classified.csv'
COFFEE_SP = {'CofAra','TheCac','CofCan'}

d = np.load(NPZ); R = d['R']; t = d['t']
def s2s(sx, sy):
    V = np.array([[-float(sx), float(sy)]]); P = V @ R.T + t
    return float(P[0,0]), float(P[0,1])

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
z = zipfile.ZipFile(XL)
ss = [''.join(x.text or '' for x in si.iter(NS+'t')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(NS+'si')]
cc = lambda r: ''.join(c for c in r if c.isalpha())
def cval(c):
    v = c.find(NS+'v')
    return '' if v is None else (ss[int(v.text)] if c.get('t')=='s' else v.text)
rows = [{cc(c.get('r')): cval(c) for c in r.findall(NS+'c')} for r in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(NS+'row')]
def num(s):
    try: return float(s)
    except: return None
YEAR_PAIRS = [('2025',('AJ','AK')),('2024',('AA','AB')),('2023Nov',('R','S')),('2023Mar',('O','P')),('2022',('L','M')),('2021',('J',None)),('2020',('H',None))]
def best_dbh(r):
    for yr,(a,b) in YEAR_PAIRS:
        va = num(r.get(a,'')); vb = num(r.get(b,'')) if b else None
        vals = [v for v in (va,vb) if v is not None and v>0]
        if vals: return sum(vals)/len(vals)
    return None
survey = {}
for r in rows[3:]:
    sp = r.get('A','').strip(); pid = r.get('B','').strip()
    x = num(r.get('F','')); y = num(r.get('G',''))
    if sp and pid.startswith('R') and x is not None and y is not None:
        survey[pid] = (sp, x, y, best_dbh(r))
klass = {r['id']: r['klass'] for r in csv.DictReader(open(TM))}

LARGE = [(pid,sp,*s2s(sx,sy),dbh) for pid,(sp,sx,sy,dbh) in survey.items()
         if dbh is not None and dbh >= 10.0 and sp not in COFFEE_SP]
LARGE.sort(key=lambda r: -r[-1])
COFFEE = [(pid,sp,*s2s(sx,sy),survey[pid][3]) for pid,(sp,sx,sy,dbh) in survey.items()
          if sp in COFFEE_SP and klass.get(pid)=='CONFIDENT']
print(f"targets: LARGE={len(LARGE)}  COFFEE_CONF={len(COFFEE)}", flush=True)

las = laspy.read(CLOUD)
X = np.asarray(las.x); Y = np.asarray(las.y); HAG = np.asarray(las.HeightAboveGround)
Rc = np.asarray(las.red).astype(np.float32); Gc = np.asarray(las.green).astype(np.float32); Bc = np.asarray(las.blue).astype(np.float32)
EXG = 2*Gc - Rc - Bc
tree = cKDTree(np.column_stack([X, Y]))
allpos = np.array([[s2s(sx,sy)] for _,(_,sx,sy,_) in survey.items()]).reshape(-1,2)
alr = cKDTree(allpos)
print(f"cloud+kdtree ready {time.time()-t0:.0f}s ({len(X):,} pts)", flush=True)

BREAST = (0.80, 1.00)

def kasa(x, y):
    """Algebraic (Kasa) circle fit -> (cx,cy,r)."""
    A = np.column_stack([x, y, np.ones_like(x)])
    b = x*x + y*y
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = sol[0]/2, sol[1]/2
    r = np.sqrt(max(sol[2] + cx*cx + cy*cy, 1e-9))
    return cx, cy, r

def detect(px, py):
    idx = np.asarray(tree.query_ball_point([px, py], 1.3))
    if len(idx) < 40: return None
    xs, ys, hs, ex = X[idx], Y[idx], HAG[idx], EXG[idx]
    br = (hs >= BREAST[0]) & (hs <= BREAST[1])
    if br.sum() < 20: return None
    bx, by, bex = xs[br], ys[br], ex[br]
    # seed center = densest 0.05 m occupancy cell within +/-0.6 m of the survey point
    sel = np.hypot(bx-px, by-py) <= 0.6
    if sel.sum() < 20: return None
    gx = np.round(bx[sel]/0.05); gy = np.round(by[sel]/0.05)
    cells, counts = np.unique(np.column_stack([gx,gy]), axis=0, return_counts=True)
    peak_dens = int(counts.max())
    ck = cells[counts.argmax()]; cx, cy = ck[0]*0.05, ck[1]*0.05
    # TIGHT ADAPTIVE circle fit: window tracks the emerging trunk radius so foliage is excluded.
    # Trunk seen one-sided in single-scan TLS => fit an ARC; window ~ r + margin around fitted centre.
    r = 0.12; win = 0.22
    for _ in range(5):
        m = np.hypot(bx-cx, by-cy) <= win
        if m.sum() < 12: break
        fx, fy = bx[m], by[m]
        c2x, c2y, r = kasa(fx, fy)
        resid = np.abs(np.hypot(fx-c2x, fy-c2y) - r)
        inl = resid <= 0.03
        if inl.sum() >= 8: cx, cy, r = kasa(fx[inl], fy[inl])
        else: cx, cy = c2x, c2y
        r = min(max(r, 0.03), 0.9)
        win = min(max(r + 0.06, 0.12), 0.6)
    m = np.hypot(bx-cx, by-cy) <= win
    fx, fy, fex = bx[m], by[m], bex[m]
    if len(fx) < 12: return None
    resid = np.abs(np.hypot(fx-cx, fy-cy) - r)
    inl = resid <= 0.03
    n_in = int(inl.sum())
    frac_in = n_in / len(fx)                          # arc cleanliness within the tight window
    rms = float(np.sqrt(np.mean(resid[inl]**2))) if n_in>=5 else float('nan')
    ang = np.arctan2(fy[inl]-cy, fx[inl]-cx) if n_in>=5 else np.array([0.0])
    cov = len(np.unique((ang//(np.pi/12)).astype(int)))/24.0  # fraction of 15-deg sectors hit
    core_exg = float(np.median(fex[inl])) if n_in>=5 else float('nan')
    foli = (np.hypot(bx-cx,by-cy) > r+0.25) & (np.hypot(bx-cx,by-cy) <= 1.0)
    foli_exg = float(np.median(bex[foli])) if foli.sum()>0 else float('nan')
    return dict(cx=cx, cy=cy, r=r, diam=2*r, n_in=n_in, frac_in=frac_in, rms=rms,
                cov=cov, peak_dens=peak_dens, core_exg=core_exg, foli_exg=foli_exg)

def run(pts):
    return [(rec[0], rec[1], rec[2], rec[3], (rec[4] if len(rec)>4 else None), detect(rec[2], rec[3])) for rec in pts]

res_large = run(LARGE)
res_coffee = run(COFFEE)
rng = np.random.default_rng(7); ctrl = []
while len(ctrl) < 80:
    rx = rng.uniform(X.min(), X.max()); ry = rng.uniform(Y.min(), Y.max())
    if alr.query([rx,ry])[0] >= 1.5 and len(tree.query_ball_point([rx,ry],0.4)) > 8:
        ctrl.append(('CTRL','random',rx,ry))
res_ctrl = run(ctrl)
print(f"detection done {time.time()-t0:.0f}s", flush=True)

# ---- feature DISTRIBUTIONS (show separation, don't assert it) ---------------------
def feat(res, key):
    return np.array([f[key] for *_,f in res if f and not (isinstance(f[key],float) and np.isnan(f[key]))])
def dist(name, res):
    print(f"\n{name} (n_with_fit={sum(1 for *_,f in res if f)})")
    for key in ['diam','frac_in','rms','cov','peak_dens']:
        v = feat(res, key)
        if len(v)==0: print(f"  {key:9s}: (none)"); continue
        p = np.percentile(v, [10,25,50,75,90])
        print(f"  {key:9s}: p10={p[0]:7.3f} p25={p[1]:7.3f} med={p[2]:7.3f} p75={p[3]:7.3f} p90={p[4]:7.3f}")
print("\n=== FEATURE DISTRIBUTIONS ===")
dist("LARGE ", res_large); dist("COFFEE", res_coffee); dist("CTRL  ", res_ctrl)

# ---- fire = clean circle of plausible trunk size ----------------------------------
def fires(f, rmin, fracmin, rmsmax, covmin):
    return bool(f and f['r']>=rmin and f['frac_in']>=fracmin and f['rms']<=rmsmax and f['cov']>=covmin
                and f['n_in']>=15 and f['r']<=1.0)
print("\n=== SEPARATION SWEEP (circle-fit fire: LARGE high, COFFEE+CTRL low) ===")
print(f"{'r>=':>5}{'frac>=':>7}{'rms<=':>7}{'cov>=':>6} | {'LARGE':>9}{'COFFEE':>9}{'CTRL':>9}")
for rmin,fr,rmsx,cv in [(0.05,0.55,0.02,0.15),(0.05,0.65,0.018,0.20),(0.05,0.70,0.015,0.20),(0.06,0.75,0.015,0.25),(0.05,0.80,0.012,0.20)]:
    L=sum(fires(f,rmin,fr,rmsx,cv) for *_,f in res_large)
    C=sum(fires(f,rmin,fr,rmsx,cv) for *_,f in res_coffee)
    K=sum(fires(f,rmin,fr,rmsx,cv) for *_,f in res_ctrl)
    print(f"{rmin:5.2f}{fr:7.2f}{rmsx:7.3f}{cv:6.2f} | {L:4}/{len(res_large):<4}{C:4}/{len(res_coffee):<4}{K:4}/{len(res_ctrl):<4}")

RMIN,FR,RMSX,CV = 0.05,0.65,0.018,0.20
print(f"\n=== LARGE TREES @ operating point (r>={RMIN} frac>={FR} rms<={RMSX} cov>={CV}) ===")
print(f"{'id':7s}{'sp':11s}{'DBH_cm':>7s}{'cloudD_cm':>10s}{'frac':>6s}{'rms_cm':>7s}{'cov':>5s}{'nIn':>6s}{'cEXG':>6s}{'FIRE':>6s}")
rows_csv=[]; val=[]
for pid,sp,px,py,dbh,f in res_large:
    if f is None:
        print(f"{pid:7s}{sp:11s}{dbh:7.1f}{'--':>10s}{'--':>6s}{'--':>7s}{'--':>5s}{'--':>6s}{'--':>6s}{'NODATA':>6s}")
        rows_csv.append(dict(id=pid,species=sp,dbh_cm=round(dbh,1) if dbh else '',cloud_diam_cm='',frac_in='',rms_cm='',cov='',n_in='',core_exg='',fire=0)); continue
    fire=fires(f,RMIN,FR,RMSX,CV); cd=f['diam']*100
    print(f"{pid:7s}{sp:11s}{dbh:7.1f}{cd:10.1f}{f['frac_in']:6.2f}{f['rms']*100:7.2f}{f['cov']:5.2f}{f['n_in']:6d}{f['core_exg']:6.1f}{'YES' if fire else 'no':>6s}")
    rows_csv.append(dict(id=pid,species=sp,dbh_cm=round(dbh,1),cloud_diam_cm=round(cd,1),frac_in=round(f['frac_in'],2),
                         rms_cm=round(f['rms']*100,2),cov=round(f['cov'],2),n_in=f['n_in'],core_exg=round(f['core_exg'],1),fire=int(fire)))
    if fire and dbh: val.append((dbh,cd))
val=np.array(val)
nf=int(sum(r['fire'] for r in rows_csv))
print(f"\nLARGE fired {nf}/{len(res_large)}   COFFEE {sum(fires(f,RMIN,FR,RMSX,CV) for *_,f in res_coffee)}/{len(res_coffee)}   CTRL {sum(fires(f,RMIN,FR,RMSX,CV) for *_,f in res_ctrl)}/{len(res_ctrl)}")
if len(val)>=3:
    r_p=np.corrcoef(val[:,0],val[:,1])[0,1]
    ae=np.abs(val[:,1]-val[:,0])
    print(f"diameter validation (fired): cloudD(@0.9m) vs tape DBH(@1.3m)  n={len(val)}  Pearson r={r_p:.3f}  medAbsErr={np.median(ae):.1f}cm")

with open(f'{OUT}/large_trunk_detections_v3.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows_csv[0].keys())); w.writeheader(); w.writerows(rows_csv)
json.dump(dict(n_large=len(res_large),n_coffee=len(res_coffee),n_ctrl=len(res_ctrl),
    op=dict(rmin=RMIN,frac=FR,rmsmax=RMSX,cov=CV),large_fired=nf,
    coffee_fired=int(sum(fires(f,RMIN,FR,RMSX,CV) for *_,f in res_coffee)),
    ctrl_fired=int(sum(fires(f,RMIN,FR,RMSX,CV) for *_,f in res_ctrl)),
    diam_r=(float(np.corrcoef(val[:,0],val[:,1])[0,1]) if len(val)>=3 else None),n_val=int(len(val))),
    open(f'{OUT}/summary_v3.json','w'),indent=2)
print(f"\nwrote v3 CSV + summary_v3.json   TOTAL {time.time()-t0:.0f}s")
