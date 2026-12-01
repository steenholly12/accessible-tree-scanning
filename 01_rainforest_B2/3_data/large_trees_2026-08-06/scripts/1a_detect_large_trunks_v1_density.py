#!/usr/bin/env python
"""
Large-diameter tree trunk detection on the dense rainforest stem band (2026-08-06).

Rationale (from DETECTION_RERUN_FINDINGS.md, 2026-08-05):
  Coffee stems are geometrically indistinguishable from understory foliage, so a
  density detector fired at ~90% of EMPTY locations (retracted). Large canopy trunks
  are the opposite case: a thick, solid, vertically-continuous woody column that
  foliage does not mimic. This script tests that hypothesis HONESTLY:

    1. Target = the largest-DBH non-coffee/cacao trees (measured tape DBH, master list).
    2. Detector = wide + SOLID + vertically-continuous core (geometry) with an
       optional wood-vs-leaf colour check (excess-green), NOT a bare density threshold.
    3. NEGATIVE CONTROL baked in: the SAME detector is run at (a) CONFIDENT coffee
       stems (thin) and (b) random empty vegetated locations. A trustworthy detector
       fires on large trunks and NOT on coffee/empty ground.
    4. VALIDATION: cloud-estimated trunk diameter (@ ~0.9 m) vs independent tape DBH
       (@ 1.3 m). Correlation = proof we found the real trunk, not foliage.

Cloud: /data/talps_work/coffee_se/stem_band.laz  (37.8 M pts, HeightAboveGround 0.15-1.00 m,
       RGB 8-bit, intensity). Survey->scan transform verified exact (reproduces 116 coffee
       pred_x/pred_y to 0.000 m): P_scan = t + [-sx, sy] @ R.T  (registration_final.npz).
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
COFFEE_SP = {'CofAra','TheCac','CofCan'}          # coffee + cacao (the "small" experiment plants)

# ---- survey -> scan transform ----------------------------------------------------
d = np.load(NPZ); R = d['R']; t = d['t']
def s2s(sx, sy):
    V = np.array([[-float(sx), float(sy)]]); P = V @ R.T + t
    return float(P[0,0]), float(P[0,1])

# ---- read master list (zipfile+XML, no openpyxl) ---------------------------------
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
survey = {}  # id -> (species, sx, sy, dbh_cm)
for r in rows[3:]:
    sp = r.get('A','').strip(); pid = r.get('B','').strip()
    x = num(r.get('F','')); y = num(r.get('G',''))
    if sp and pid.startswith('R') and x is not None and y is not None:
        survey[pid] = (sp, x, y, best_dbh(r))

klass = {r['id']: r['klass'] for r in csv.DictReader(open(TM))}

# target sets ----------------------------------------------------------------------
LARGE = [(pid,sp,*s2s(sx,sy),dbh) for pid,(sp,sx,sy,dbh) in survey.items()
         if dbh is not None and dbh >= 10.0 and sp not in COFFEE_SP]
LARGE.sort(key=lambda r: -r[-1])
COFFEE = [(pid,sp,*s2s(sx,sy),survey[pid][3]) for pid,(sp,sx,sy,dbh) in survey.items()
          if sp in COFFEE_SP and klass.get(pid)=='CONFIDENT']
print(f"targets: LARGE(non-coffee DBH>=10cm)={len(LARGE)}  COFFEE_CONF={len(COFFEE)}", flush=True)

# ---- load cloud ------------------------------------------------------------------
las = laspy.read(CLOUD)
X = np.asarray(las.x); Y = np.asarray(las.y)
HAG = np.asarray(las.HeightAboveGround)
Rc = np.asarray(las.red).astype(np.float32); Gc = np.asarray(las.green).astype(np.float32); Bc = np.asarray(las.blue).astype(np.float32)
EXG = 2*Gc - Rc - Bc                      # excess-green: high=leaf, low/neg=bark
tree = cKDTree(np.column_stack([X, Y]))
allpos = np.array([[s2s(sx,sy)] for _,(_,sx,sy,_) in survey.items()]).reshape(-1,2)
alr = cKDTree(allpos)
print(f"cloud+kdtree ready {time.time()-t0:.0f}s  ({len(X):,} pts)", flush=True)

# ---- detector --------------------------------------------------------------------
BAND = (0.15, 1.00)          # full normalized band available
BREAST = (0.80, 1.00)        # nearest-to-breast slice for diameter
VBINS = np.arange(0.15, 1.001, 0.10)

def detect(px, py):
    """Return trunk features at (px,py) or None if no points."""
    idx = tree.query_ball_point([px, py], 1.3)
    if len(idx) < 40: return None
    idx = np.asarray(idx)
    xs, ys, hs, ex = X[idx], Y[idx], HAG[idx], EXG[idx]
    br = (hs >= BREAST[0]) & (hs <= BREAST[1])          # breast slice mask
    if br.sum() < 15: return None
    bx, by = xs[br], ys[br]
    # coarse center = densest 0.20 m probe over an offset grid
    best = None
    for ox in np.arange(-0.5, 0.51, 0.1):
        for oy in np.arange(-0.5, 0.51, 0.1):
            cx, cy = px+ox, py+oy
            n = np.count_nonzero(np.hypot(bx-cx, by-cy) <= 0.20)
            if best is None or n > best[0]: best = (n, cx, cy)
    cx, cy = best[1], best[2]
    # refine: centroid of breast pts within 0.35 m, 2 iterations
    for _ in range(2):
        m = np.hypot(bx-cx, by-cy) <= 0.35
        if m.sum() >= 5: cx, cy = bx[m].mean(), by[m].mean()
    # radial density profile (breast slice) -> trunk edge
    ebr = ex[br]                                          # excess-green of breast pts (aligned with bx,by)
    rad_all = np.hypot(bx-cx, by-cy)
    keep = rad_all <= 1.0
    rad = rad_all[keep]; ebr = ebr[keep]                 # keep both in lockstep
    if len(rad) < 15: return None
    rings = np.arange(0.0, 1.0, 0.03)
    dens = []
    for r0 in rings:
        r1 = r0+0.03
        cnt = np.count_nonzero((rad>=r0)&(rad<r1))
        area = np.pi*(r1**2 - r0**2)
        dens.append(cnt/area)
    dens = np.array(dens)
    peak = dens[:5].max()                                 # near-center density
    edge = 0.03
    for i,r0 in enumerate(rings):
        if dens[i] >= 0.25*peak: edge = r0+0.03
        else: break
    est_diam = 2*edge
    n_core = int(np.count_nonzero(rad <= edge))
    core_area = np.pi*edge**2
    core_dens = n_core/core_area if core_area>0 else 0
    ann = (rad>edge)&(rad<=edge+0.3); ann_area = np.pi*((edge+0.3)**2-edge**2)
    ann_dens = np.count_nonzero(ann)/ann_area if ann_area>0 else 1e-9
    dens_ratio = core_dens/max(ann_dens,1e-9)
    # vertical continuity within est radius (or 0.12 m floor)
    rr = max(edge,0.12); dxy = np.hypot(xs-cx, ys-cy)
    filled = 0
    for i in range(len(VBINS)-1):
        m = (hs>=VBINS[i])&(hs<VBINS[i+1])&(dxy<=rr)
        if np.count_nonzero(m) >= 1: filled += 1
    vfill = filled/(len(VBINS)-1)
    # colour: core excess-green vs surrounding annulus foliage
    core_m = (dxy<=rr)&(hs>=BREAST[0])&(hs<=BREAST[1])
    foli_m = (dxy>rr+0.2)&(dxy<=1.0)&(hs>=BREAST[0])&(hs<=BREAST[1])
    core_exg = float(np.median(ebr[rad<=edge])) if n_core>0 else float('nan')
    foli_exg = float(np.median(EXG[idx][foli_m])) if foli_m.sum()>0 else float('nan')
    return dict(cx=cx, cy=cy, est_diam=est_diam, n_core=n_core, dens_ratio=dens_ratio,
                vfill=vfill, core_exg=core_exg, foli_exg=foli_exg)

def run(pts):
    out = []
    for rec in pts:
        pid, sp, px, py = rec[0], rec[1], rec[2], rec[3]
        dbh = rec[4] if len(rec) > 4 else None
        f = detect(px, py)
        out.append((pid, sp, px, py, dbh, f))
    return out

res_large = run(LARGE)
res_coffee = run(COFFEE)
# random empty vegetated controls (>=1.5 m from any known tree, but has some vegetation)
rng = np.random.default_rng(7); ctrl = []
while len(ctrl) < 80:
    rx = rng.uniform(X.min(), X.max()); ry = rng.uniform(Y.min(), Y.max())
    if alr.query([rx,ry])[0] >= 1.5 and len(tree.query_ball_point([rx,ry],0.4)) > 8:
        ctrl.append(('CTRL','random',rx,ry))
res_ctrl = run(ctrl)
print(f"detection done {time.time()-t0:.0f}s", flush=True)

# ---- fire criterion + separation sweep (honest, v9b-style) -----------------------
def fires(f, dmin, drmin, vfmin=0.8):
    return bool(f and f['vfill']>=vfmin and f['est_diam']>=dmin and f['dens_ratio']>=drmin)

print("\n=== SEPARATION SWEEP (fire rate: LARGE should be high, COFFEE+CTRL low) ===")
print(f"{'diam>=':>7} {'densR>=':>7} {'vfill>=':>7} | {'LARGE':>12} {'COFFEE':>10} {'CTRL':>10}")
sweeps = [(0.10,1.2,0.8),(0.14,1.3,0.8),(0.18,1.5,0.8),(0.24,1.5,0.9),(0.30,2.0,0.9)]
for dmin,drmin,vf in sweeps:
    L = sum(fires(f,dmin,drmin,vf) for *_,f in res_large)
    C = sum(fires(f,dmin,drmin,vf) for *_,f in res_coffee)
    K = sum(fires(f,dmin,drmin,vf) for *_,f in res_ctrl)
    print(f"{dmin:7.2f} {drmin:7.1f} {vf:7.1f} | {L:5}/{len(res_large):<6} {C:4}/{len(res_coffee):<5} {K:4}/{len(res_ctrl):<5}")

# operating point for the per-tree table + validation
DMIN,DRMIN,VF = 0.14,1.3,0.8

# ---- per-large-tree table + diameter validation ----------------------------------
print(f"\n=== LARGE TREES @ operating point (diam>={DMIN} densR>={DRMIN} vfill>={VF}) ===")
print(f"{'id':7s} {'sp':10s} {'DBH_cm':>7s} {'cloudD_cm':>9s} {'vfill':>5s} {'densR':>6s} {'nCore':>7s} {'cEXG':>6s} {'fEXG':>6s} {'FIRE':>5s}")
val = []
rows_csv = []
for pid,sp,px,py,dbh,f in res_large:
    if f is None:
        print(f"{pid:7s} {sp:10s} {dbh:7.1f} {'--':>9s} {'--':>5s} {'--':>6s} {'--':>7s} {'--':>6s} {'--':>6s} {'NODATA':>5s}")
        rows_csv.append(dict(id=pid,species=sp,dbh_cm=dbh,cloud_diam_cm='',vfill='',dens_ratio='',n_core='',core_exg='',foli_exg='',fire=0))
        continue
    fire = fires(f,DMIN,DRMIN,VF)
    cd = f['est_diam']*100
    print(f"{pid:7s} {sp:10s} {dbh:7.1f} {cd:9.1f} {f['vfill']:5.2f} {f['dens_ratio']:6.1f} {f['n_core']:7d} {f['core_exg']:6.1f} {f['foli_exg']:6.1f} {'YES' if fire else 'no':>5s}")
    rows_csv.append(dict(id=pid,species=sp,dbh_cm=round(dbh,1),cloud_diam_cm=round(cd,1),vfill=round(f['vfill'],2),
                         dens_ratio=round(f['dens_ratio'],2),n_core=f['n_core'],core_exg=round(f['core_exg'],1),
                         foli_exg=round(f['foli_exg'],1),fire=int(fire)))
    if fire and dbh: val.append((dbh, cd))
val = np.array(val)
print(f"\nLARGE fired: {int(sum(r['fire'] for r in rows_csv))}/{len(res_large)}")
if len(val) >= 3:
    r_p = np.corrcoef(val[:,0], val[:,1])[0,1]
    print(f"diameter validation (fired trees): cloudD(@~0.9m) vs tape DBH(@1.3m)  n={len(val)}  Pearson r={r_p:.3f}")
    print(f"  mean cloudD={val[:,1].mean():.1f}cm  mean DBH={val[:,0].mean():.1f}cm  (cloud>DBH expected: buttress flare below breast height)")

# colour separation summary
def med_exg_gap(res):
    g=[f['core_exg']-f['foli_exg'] for *_,f in res if f and not np.isnan(f['core_exg']) and not np.isnan(f['foli_exg'])]
    return np.median(g) if g else float('nan')
print(f"\ncolour (core_EXG - foliage_EXG, negative => core is bark not leaf):")
print(f"  LARGE median gap  = {med_exg_gap(res_large):+.1f}")
print(f"  COFFEE median gap = {med_exg_gap(res_coffee):+.1f}")
print(f"  CTRL median gap   = {med_exg_gap(res_ctrl):+.1f}")

# ---- persist ----------------------------------------------------------------------
with open(f'{OUT}/large_trunk_detections.csv','w',newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_csv[0].keys())); w.writeheader(); w.writerows(rows_csv)
summary = dict(
    n_large=len(res_large), n_coffee=len(res_coffee), n_ctrl=len(res_ctrl),
    operating_point=dict(diam_min_m=DMIN, dens_ratio_min=DRMIN, vfill_min=VF),
    large_fired=int(sum(r['fire'] for r in rows_csv)),
    coffee_fired=int(sum(fires(f,DMIN,DRMIN,VF) for *_,f in res_coffee)),
    ctrl_fired=int(sum(fires(f,DMIN,DRMIN,VF) for *_,f in res_ctrl)),
    diam_pearson_r=(float(np.corrcoef(val[:,0],val[:,1])[0,1]) if len(val)>=3 else None),
    n_val=int(len(val)),
)
json.dump(summary, open(f'{OUT}/summary.json','w'), indent=2)
print(f"\nwrote {OUT}/large_trunk_detections.csv and summary.json")
print(f"TOTAL {time.time()-t0:.0f}s")
