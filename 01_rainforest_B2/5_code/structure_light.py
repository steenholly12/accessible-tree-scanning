#!/opt/pointcloud/bin/python
"""FIRST structure->light result: does the scan-derived vertical FOLIAGE profile predict the MEASURED
vertical PAR gradient (5 towers x 5 heights) via Beer-Lambert canopy light extinction?
 PAR(h) = PAR_top * exp(-k * L_above(h))  ->  ln(PAR(h)) linear in cumulative foliage above h.
Whole-canopy version (no tower (x,y) needed): mean daytime PAR per height across towers  vs  the scan's
mean cumulative foliage-density above each height. Ground truth = real Apogee SQ-110 PAR (the correct
truth the confounded up-face imagery lacked).
"""
import glob, re, os, numpy as np, laspy
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HS='/home/qim-group/Documents/HS'; BASE='/data/talps_work/coffee_se'; PROXY='/data/talps_work/rainforest_proxy_45M.laz'

# ---- PAR sensors: mean daytime (10-14h) PAR per height, per tower ----
def read_csv(path):
    rows=[l.rstrip('\n') for l in open(path) if l.strip()]
    hi=[i for i,r in enumerate(rows) if r.startswith('DateTime')][0]
    cols=[c for c in rows[hi].split(',') if c and c!='DateTime']
    dt=[]; dat=[]
    for r in rows[hi+1:]:
        p=r.split(',');
        if not p[0][:4].isdigit(): continue
        dt.append(p[0]); dat.append([(float(v) if v not in ('','-9999') else np.nan) for v in p[1:1+len(cols)]])
    return cols, dt, np.array(dat)

parfiles=sorted(glob.glob(f'{HS}/RFD1')+glob.glob(f'{HS}/RFD[2-5].csv'))
tower_par={}   # tower -> {height_cm: mean daytime PAR}
allpar={}      # height_cm -> [per-tower means]
for f in parfiles:
    cols,dt,dat=read_csv(f)
    day=[i for i,d in enumerate(dt) if d[11:13] in ('10','11','12','13','14')]
    for j,c in enumerate(cols):
        m=re.search(r'_(\d+)_',c);
        if not m: continue
        h=int(m.group(1)); tw=c.split('_')[1]
        v=np.nanmean(dat[day,j])
        tower_par.setdefault(tw,{})[h]=v; allpar.setdefault(h,[]).append(v)
heights_cm=sorted(allpar); H=np.array(heights_cm)/100.0
par_mean=np.array([np.nanmean(allpar[h]) for h in heights_cm])
par_sd=np.array([np.nanstd(allpar[h]) for h in heights_cm])
print(f"PAR towers found: {list(tower_par)}")
print(f"heights (m): {list(H)}")
print("mean daytime PAR by height (umol/m2/s):", np.round(par_mean,1))

# ---- scan foliage profile -> cumulative foliage ABOVE each sensor height ----
las=laspy.read(PROXY); X=np.asarray(las.x,float); Y=np.asarray(las.y,float); Z=np.asarray(las.z,float)
m=(X>-40)&(X<25)&(Y>-30)&(Y<25); X,Y,Z=X[m],Y[m],Z[m]
from scipy.stats import binned_statistic_2d
gxb=np.arange(-40,25,2.0); gyb=np.arange(-30,25,2.0)
gnd,_,_,_=binned_statistic_2d(X,Y,Z,statistic=lambda z:np.percentile(z,2),bins=[gxb,gyb]); gnd=np.where(np.isfinite(gnd),gnd,np.nanmedian(gnd))
ix=np.clip(((X+40)/2).astype(int),0,gnd.shape[0]-1); iy=np.clip(((Y+30)/2).astype(int),0,gnd.shape[1]-1)
Hn=np.clip(Z-gnd[ix,iy],0,None)
bw=0.5; bins=np.arange(0,26,bw); dens,_=np.histogram(Hn,bins=bins); ctr=0.5*(bins[:-1]+bins[1:])
cum_above=np.array([dens[ctr>h].sum() for h in H])/1e6   # cumulative foliage returns above each sensor height (millions)
print("cumulative foliage above each height (millions of returns):", np.round(cum_above,2))

# ---- Beer-Lambert fit: ln(PAR) vs cumulative foliage above ----
good=(par_mean>0)&np.isfinite(cum_above)
lnPAR=np.log(par_mean[good]); cf=cum_above[good]
A=np.polyfit(cf,lnPAR,1); k=-A[0]; pred=np.polyval(A,cf)
ss=1-((lnPAR-pred)**2).sum()/((lnPAR-lnPAR.mean())**2).sum()
r=np.corrcoef(cf,lnPAR)[0,1]
print(f"\nBEER-LAMBERT: ln(PAR) = {A[1]:.2f} - {k:.3f}*cumulative_foliage_above")
print(f"  Pearson r(cum-foliage, ln PAR) = {r:.2f}   R^2 = {ss:.2f}   extinction slope k = {k:.3f}")
print(f"  => canopy foliage structure {'EXPLAINS' if ss>0.7 else 'relates to'} the vertical light gradient")

# ---- render ----
fig,ax=plt.subplots(1,3,figsize=(17,6))
ax[0].plot(dens/dens.max(),ctr,'g-'); ax[0].set_title('scan vertical foliage profile'); ax[0].set_xlabel('relative density'); ax[0].set_ylabel('height (m)'); ax[0].set_ylim(0,22)
ax[1].errorbar(par_mean,H,xerr=par_sd,fmt='o-',c='orange',capsize=3)
for tw,d in tower_par.items():
    hs=sorted(d); ax[1].plot([d[h] for h in hs],[h/100 for h in hs],'.',ms=4,alpha=.5)
ax[1].set_title('measured PAR by height (5 towers)'); ax[1].set_xlabel('PAR umol/m2/s'); ax[1].set_ylabel('height (m)'); ax[1].set_ylim(0,22)
ax[2].scatter(cf,lnPAR,c='b'); xs=np.linspace(cf.min(),cf.max(),20); ax[2].plot(xs,np.polyval(A,xs),'r-')
for x,y,h in zip(cf,lnPAR,H[good]): ax[2].annotate(f'{h:.0f}m',(x,y),fontsize=8)
ax[2].set_title(f'Beer-Lambert: R^2={ss:.2f}, k={k:.3f}'); ax[2].set_xlabel('cumulative foliage ABOVE (M returns)'); ax[2].set_ylabel('ln(PAR)')
plt.tight_layout(); plt.savefig(f'{BASE}/plot/structure_light.png',dpi=95); print(f"\nrender -> {BASE}/plot/structure_light.png")
