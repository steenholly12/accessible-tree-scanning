#!/opt/pointcloud/bin/python
"""PLOT-LEVEL structure over the coffee zone (needs NO per-plant isolation -- the wall that killed the
per-individual stem+crown work). Two scan-native metrics:
 (A) vertical RETURN-DENSITY profile (relative foliage-by-height; understory coffee layer vs overstory
     shade canopy). Terrestrial scanner -> report RELATIVE density, occlusion biases upper layers DOWN
     (lower bound aloft); not a calibrated leaf-area-density.
 (B) canopy OPENNESS / light map (overhead canopy density per 1m cell -> openness), and per mapped-coffee
     openness at its own ground column. Light drives shade-coffee productivity+carbon. Validatable vs an
     upward hemispherical view rendered from the posed imagery (flagged, next step).
"""
import glob, os, numpy as np, laspy
from scipy.stats import binned_statistic_2d
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

BASE='/data/talps_work/coffee_se'; PROXY='/data/talps_work/rainforest_proxy_45M.laz'
OUT=f'{BASE}/plot'; os.makedirs(OUT,exist_ok=True)
X0,X1,Y0,Y1=-25.0,12.0,-21.0,15.0     # coffee zone, ~2m inside the tree bbox (avoid biome walls)

print("loading proxy ...", flush=True)
las=laspy.read(PROXY); X=np.asarray(las.x,float); Y=np.asarray(las.y,float); Z=np.asarray(las.z,float)
m=(X>=X0)&(X<=X1)&(Y>=Y0)&(Y<=Y1); X,Y,Z=X[m],Y[m],Z[m]
print(f"coffee-zone crop: {len(X):,} pts over {X1-X0:.0f}x{Y1-Y0:.0f} m", flush=True)

# per-2m-cell ground = 2nd percentile Z (robust; ground is sparse under canopy)
GC=2.0
gx=np.arange(X0,X1+GC,GC); gy=np.arange(Y0,Y1+GC,GC)
gnd,_,_,_=binned_statistic_2d(X,Y,Z,statistic=lambda z:np.percentile(z,2),bins=[gx,gy])
gnd=np.where(np.isfinite(gnd),gnd,np.nanmedian(gnd))
ix=np.clip(((X-X0)/GC).astype(int),0,gnd.shape[0]-1); iy=np.clip(((Y-Y0)/GC).astype(int),0,gnd.shape[1]-1)
H=Z-gnd[ix,iy]                                        # height above local ground
H=np.clip(H,0,None)

# (A) vertical return-density profile
bins=np.arange(0,25.01,0.25); cnt,_=np.histogram(H,bins=bins); ctr=0.5*(bins[:-1]+bins[1:])
dens=cnt/cnt.max()
under=(H<=3.0).sum(); over=(H>3.0).sum()
canopy_top=np.percentile(H,99.5)
print(f"\n(A) VERTICAL PROFILE: understory (<=3m) {under/len(H)*100:.1f}% of returns | overstory (>3m) {over/len(H)*100:.1f}% | canopy top ~{canopy_top:.1f} m")
peak=ctr[cnt.argmax()]; print(f"    densest height band ~{peak:.2f} m; understory coffee layer visible 0-3 m")

# (B) canopy openness map (1m cells): overhead canopy density (3-25m) -> openness
OC=1.0
ox=np.arange(X0,X1+OC,OC); oy=np.arange(Y0,Y1+OC,OC)
over_m=H>3.0
canopy,_,_,_=binned_statistic_2d(X[over_m],Y[over_m],None,statistic='count',bins=[ox,oy])
canopy=np.nan_to_num(canopy)
p95=np.percentile(canopy[canopy>0],95) if (canopy>0).any() else 1
openness=np.clip(1-canopy/p95,0,1)
print(f"\n(B) CANOPY OPENNESS: mean {openness.mean():.2f} | fully-open cells (openness>0.8) {100*(openness>0.8).mean():.0f}% | closed (<0.2) {100*(openness<0.2).mean():.0f}%")

# per mapped-coffee openness at its own column
trees={os.path.basename(f)[:-4]:np.load(f) for f in sorted(glob.glob(f'{BASE}/cache/*.npz'))}
print("\n    per confident-tree canopy openness (light index):")
tvals=[]
for tid,d in trees.items():
    sx,sy=float(d['sx']),float(d['sy'])
    if not(X0<sx<X1 and Y0<sy<Y1): continue
    cxi=int((sx-X0)/OC); cyi=int((sy-Y0)/OC)
    o=openness[max(0,cxi-1):cxi+2, max(0,cyi-1):cyi+2].mean()   # 3x3 cell mean
    tvals.append((tid,sx,sy,o)); print(f"      {tid}: openness {o:.2f}")
ov=np.array([t[3] for t in tvals])
print(f"    across {len(tvals)} coffee: openness {ov.min():.2f}-{ov.max():.2f} (mean {ov.mean():.2f}) -> light heterogeneity over the coffee")

# render
fig,ax=plt.subplots(1,3,figsize=(17,6))
ax[0].plot(dens,ctr,'g-'); ax[0].axhspan(0,3,color='0.85'); ax[0].axhline(3,color='r',lw=.6,ls='--')
ax[0].set_title('(A) return-density profile'); ax[0].set_xlabel('relative density'); ax[0].set_ylabel('height above ground (m)'); ax[0].set_ylim(0,20)
ax[0].text(0.5,1.4,'understory\n(coffee)',fontsize=8); ax[0].text(0.5,8,'overstory (shade canopy)',fontsize=8)
im=ax[1].imshow(openness.T,origin='lower',extent=[X0,X1,Y0,Y1],cmap='YlGn',vmin=0,vmax=1,aspect='equal')
for tid,sx,sy,o in tvals: ax[1].plot(sx,sy,'k+',ms=8); ax[1].annotate(tid[-3:],(sx,sy),fontsize=6)
plt.colorbar(im,ax=ax[1],label='canopy openness'); ax[1].set_title('(B) openness + mapped coffee'); ax[1].set_xlabel('X'); ax[1].set_ylabel('Y')
s=np.random.default_rng(0).choice(len(X),min(200000,len(X)),replace=False)
sl=np.abs(Y[s]-(-2.0))<2.0
ax[2].scatter(X[s][sl],H[s][sl],s=1,c=H[s][sl],cmap='viridis'); ax[2].axhline(3,color='r',lw=.6,ls='--')
ax[2].set_title('side slice (Y=-2+-2m): understory band under canopy'); ax[2].set_xlabel('X'); ax[2].set_ylabel('height (m)'); ax[2].set_ylim(0,20)
plt.tight_layout(); plt.savefig(f'{OUT}/plot_structure.png',dpi=95); print(f"\nrender -> {OUT}/plot_structure.png")
