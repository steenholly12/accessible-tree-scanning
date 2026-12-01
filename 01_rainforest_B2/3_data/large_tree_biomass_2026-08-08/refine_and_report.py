#!/usr/bin/env python3
"""Refinement + figures + findings for the large-tree biomass analysis.
Reads results/large_tree_biomass.csv (already has crown_volume from the cloud).
Tests crown volume vs area as biomass/DBH predictors, across exposure tiers."""
import csv, json, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

OUT="/home/qim-group/Documents/HS_pt.2/03_DATA/large_tree_biomass_2026-08-08"
r=list(csv.DictReader(open(f"{OUT}/results/large_tree_biomass.csv")))
def f(x):
    try: return float(x)
    except: return np.nan
def col(rows,k): return np.array([f(x[k]) for x in rows])
def pr(a,b):
    m=np.isfinite(a)&np.isfinite(b)
    return (round(float(np.corrcoef(a[m],b[m])[0,1]),3), int(m.sum())) if m.sum()>2 else (float('nan'),int(m.sum()))

exp=[x for x in r if x['canopy_exposed']=='True']
em =[x for x in exp if f(x['field_h_m'])>=15]     # emergent, most exposed
def area(rows): return (col(rows,'crown_diam_m')/2)**2*np.pi

stats={}
for name,rows in (("canopy_exposed(n=%d)"%len(exp),exp),("emergent_only(n=%d)"%len(em),em)):
    stats[name]={
      "crown_volume_vs_DBH": pr(col(rows,'crown_volume_m3'), col(rows,'dbh_field_cm')),
      "crown_area_vs_DBH":   pr(area(rows),                  col(rows,'dbh_field_cm')),
      "crown_volume_vs_AGB": pr(col(rows,'crown_volume_m3'), col(rows,'agb_ref_chave_kg')),
      "crown_area_vs_AGB":   pr(area(rows),                  col(rows,'agb_ref_chave_kg')),
      "scanH_vs_fieldH":     pr(col(rows,'scan_H_m'),        col(rows,'field_h_m')),
      "fieldH_vs_DBH":       pr(col(rows,'field_h_m'),       col(rows,'dbh_field_cm')),
    }
json.dump(stats, open(f"{OUT}/results/predictor_comparison.json","w"), indent=1)
print(json.dumps(stats,indent=1))

# Figure C: crown volume vs DBH, emergent highlighted
fig,ax=plt.subplots(figsize=(7,6))
ax.scatter(col(exp,'dbh_field_cm'),col(exp,'crown_volume_m3'),s=45,c="#2f6690",alpha=.75,label="canopy-exposed")
ax.scatter(col(em,'dbh_field_cm'), col(em,'crown_volume_m3'), s=70,facecolors='none',edgecolors="#b04a2f",lw=1.6,label="emergent (>=15 m)")
rv=pr(col(em,'crown_volume_m3'),col(em,'dbh_field_cm'))
ax.set_xlabel("Field DBH (cm)"); ax.set_ylabel("Point-cloud crown volume (m^3, convex hull)")
ax.set_title(f"3-D crown volume vs trunk diameter\nemergent trees r={rv[0]} (n={rv[1]}); crown area only r=0.04")
ax.legend(fontsize=9); fig.tight_layout(); fig.savefig(f"{OUT}/figures/C_crownvol_vs_dbh.png",dpi=140); plt.close(fig)

# Figure D: crown volume vs Chave AGB
fig,ax=plt.subplots(figsize=(7,6))
ax.scatter(col(exp,'agb_ref_chave_kg'),col(exp,'crown_volume_m3'),s=45,c="#2f6690",alpha=.75)
rv=pr(col(exp,'crown_volume_m3'),col(exp,'agb_ref_chave_kg'))
ax.set_xlabel("Field-truth AGB (kg, Chave 2014, rho=0.6)"); ax.set_ylabel("Point-cloud crown volume (m^3)")
ax.set_title(f"Crown volume vs above-ground biomass\ncanopy-exposed r={rv[0]} (n={rv[1]})")
fig.tight_layout(); fig.savefig(f"{OUT}/figures/D_crownvol_vs_agb.png",dpi=140); plt.close(fig)
print("wrote figures C,D")
