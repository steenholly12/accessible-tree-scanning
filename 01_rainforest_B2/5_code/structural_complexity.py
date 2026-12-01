#!/opt/pointcloud/bin/python
"""Plot-level STRUCTURAL COMPLEXITY over the coffee zone -- validation-free descriptive metrics a dense
cloud is genuinely good at (no per-plant isolation, no light ground truth needed). Standard indices from
the terrestrial-lidar structural-diversity literature (Atkins et al. 2023 Methods Ecol Evol 10.1111/2041-
210X.14040; Nat Commun 2024/2025 s41467-024-52468-2/s41467-025-63946-6):
  - Foliage Height Diversity (FHD) = Shannon entropy of the vertical foliage distribution (MacArthur &
    MacArthur 1961) ; Vertical Complexity Index (VCI) = FHD normalised to [0,1] (van Ewijk et al. 2011)
  - Top-of-canopy rugosity (SD of canopy-top height) ; internal Canopy Rugosity (Hardiman et al. 2011)
  - Rumple (canopy-top surface area / ground area) ; mean canopy height
  - per-mapped-coffee LOCAL FHD (structural context each plant sits in -- no isolation)
"""
import glob, os, numpy as np, laspy
from scipy.stats import binned_statistic_2d
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
BASE='/data/talps_work/coffee_se'; PROXY='/data/talps_work/rainforest_proxy_45M.laz'
OUT=f'{BASE}/plot'; X0,X1,Y0,Y1=-25.0,12.0,-21.0,15.0

las=laspy.read(PROXY); X=np.asarray(las.x,float); Y=np.asarray(las.y,float); Z=np.asarray(las.z,float)
m=(X>=X0)&(X<=X1)&(Y>=Y0)&(Y<=Y1); X,Y,Z=X[m],Y[m],Z[m]
gx=np.arange(X0,X1+2,2.0); gy=np.arange(Y0,Y1+2,2.0)
gnd,_,_,_=binned_statistic_2d(X,Y,Z,statistic=lambda z:np.percentile(z,2),bins=[gx,gy]); gnd=np.where(np.isfinite(gnd),gnd,np.nanmedian(gnd))
ix=np.clip(((X-X0)/2).astype(int),0,gnd.shape[0]-1); iy=np.clip(((Y-Y0)/2).astype(int),0,gnd.shape[1]-1)
H=np.clip(Z-gnd[ix,iy],0,None)
print(f"coffee-zone: {len(X):,} pts", flush=True)

def fhd(h, hi=25.0, bw=1.0):
    b=np.arange(0,hi+bw,bw); c,_=np.histogram(h,b); p=c/c.sum(); p=p[p>0]
    F=-(p*np.log(p)).sum(); return F, F/np.log(len(b)-1)   # FHD, VCI

F,VCI=fhd(H)
print(f"\nFoliage Height Diversity (FHD) = {F:.2f}  |  Vertical Complexity Index (VCI) = {VCI:.2f} [0=single layer,1=even]")

# per-1m-cell canopy stats
ox=np.arange(X0,X1+1,1.0); oy=np.arange(Y0,Y1+1,1.0)
top,_,_,_=binned_statistic_2d(X,Y,H,statistic=lambda h:np.percentile(h,95),bins=[ox,oy])
sd,_,_,_ =binned_statistic_2d(X,Y,H,statistic='std',bins=[ox,oy])
top=np.where(np.isfinite(top),top,np.nan); sd=np.where(np.isfinite(sd),sd,np.nan)
top_rug=np.nanstd(top); can_rug=np.nanstd(sd); mean_h=np.nanmean(top)
# rumple = canopy-top surface area / planar area (gradient approximation)
tv=np.where(np.isfinite(top),top,np.nanmean(top)); dzy,dzx=np.gradient(tv,1.0)
rumple=np.nanmean(np.sqrt(1+dzx**2+dzy**2))
print(f"mean canopy height {mean_h:.1f} m | top-of-canopy rugosity {top_rug:.2f} m | internal canopy rugosity {can_rug:.2f} m | rumple {rumple:.2f}")

# per-mapped-coffee LOCAL structural context (3 m radius, no isolation)
print("\nper confident-tree LOCAL foliage height diversity (structural context):")
tv2=[]
for f in sorted(glob.glob(f'{BASE}/cache/*.npz')):
    tid=os.path.basename(f)[:-4]; d=np.load(f); sx,sy=float(d['sx']),float(d['sy'])
    if not(X0<sx<X1 and Y0<sy<Y1): continue
    loc=np.hypot(X-sx,Y-sy)<3.0
    if loc.sum()<500: continue
    lF,lV=fhd(H[loc]); tv2.append((tid,sx,sy,lF)); print(f"   {tid}: local FHD {lF:.2f}")
lf=np.array([t[3] for t in tv2])
print(f"across {len(tv2)} coffee: local FHD {lf.min():.2f}-{lf.max():.2f} (mean {lf.mean():.2f}) = structural heterogeneity of their neighbourhoods")

# render
fig,ax=plt.subplots(1,3,figsize=(17,6))
b=np.arange(0,25,1.0); c,_=np.histogram(H,np.arange(0,26,1.0)); ax[0].barh(b,c/c.max(),height=0.9,color='g',alpha=.6)
ax[0].set_title(f'vertical profile  FHD={F:.2f}  VCI={VCI:.2f}'); ax[0].set_xlabel('relative density'); ax[0].set_ylabel('height (m)'); ax[0].set_ylim(0,20)
im=ax[1].imshow(top.T,origin='lower',extent=[X0,X1,Y0,Y1],cmap='viridis',aspect='equal')
for tid,sx,sy,lF in tv2: ax[1].plot(sx,sy,'r+',ms=7)
plt.colorbar(im,ax=ax[1],label='canopy-top height (m)'); ax[1].set_title(f'canopy-top height  (top-rugosity {top_rug:.1f}m, rumple {rumple:.2f})'); ax[1].set_xlabel('X'); ax[1].set_ylabel('Y')
ax[2].bar(range(len(tv2)),[t[3] for t in tv2],color='teal'); ax[2].set_xticks(range(len(tv2))); ax[2].set_xticklabels([t[0][-4:] for t in tv2],rotation=90,fontsize=7)
ax[2].set_title('per-coffee local FHD (neighbourhood complexity)'); ax[2].set_ylabel('local FHD'); ax[2].axhline(F,color='r',ls='--',lw=.7,label=f'plot FHD {F:.2f}'); ax[2].legend(fontsize=7)
plt.tight_layout(); plt.savefig(f'{OUT}/structural_complexity.png',dpi=95); print(f"\nrender -> {OUT}/structural_complexity.png")
import json; json.dump(dict(FHD=F,VCI=VCI,mean_canopy_h=mean_h,top_rugosity=top_rug,canopy_rugosity=can_rug,rumple=rumple,
    per_tree_local_FHD={t[0]:t[3] for t in tv2}),open(f'{OUT}/structural_complexity.json','w'),indent=1)
