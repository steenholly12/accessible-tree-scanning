import csv,sys,math,glob,statistics as st
sys.path.insert(0,r"<REPO>\00_cross_site\scripts")
import slo_common as sc
K=sc.KARA_REPO
def f(x):
    try: v=float(x); return v if math.isfinite(v) else None
    except: return None
kara={r['Tree Num']:r for r in csv.DictReader(open(K/"data"/"arboretum_trees_biomass_calcs.csv",encoding='latin-1'),delimiter='\t')}
seed={r['tree_num']:r for r in csv.DictReader(open(K/"outputs"/"Arboretum Seeded Segmentation"/"ground_height_comparison.csv"))}
fz={r['tree_num']:r for r in csv.DictReader(open(sc.SETUP_RESULTS/"field_trees_arboretum_frozen.csv"))}
B=r"<REPO>\03_arboretum\results\2_analysis"
ours={};ot={}
for p in glob.glob(B+r"\footprints\fp*\height_per_tree.csv")+glob.glob(B+r"\footprints_excluded\*\height_per_tree.csv"):
    for r in csv.DictReader(open(p)): ours.setdefault(r['label'],r)
for p in glob.glob(B+r"\footprints\fp*\overtopped.csv"):
    for r in csv.DictReader(open(p)): ot[r['label']]=r['overtopped']
lab2num={r['label']:t for t,r in fz.items()}
print("trees: kara csv",len(kara),"kara seeded",len(seed),"ours frozen",len(fz),"ours with heights",len(ours))
# positions + field heights
dpos=[];dgt=[]
for t,r in fz.items():
    k=kara.get(t)
    if not k: print('not in kara csv',t); continue
    x,y=sc.project("arboretum",float(k['Lat']),float(k['Long']))
    dpos.append(math.hypot(x-float(r['x_as_logged']),y-float(r['y_as_logged'])))
    if f(k['GT Height']) and f(r['h_field']): dgt.append(f(k['GT Height'])-f(r['h_field']))
print("position diff (m): max %.4f median %.4f n %d"%(max(dpos),st.median(dpos),len(dpos)))
print("GT height diff: max abs %.3f n %d"%(max(map(abs,dgt)),len(dgt)))
rows=[]
for lab,o in ours.items():
    t=lab2num[lab]; k=kara.get(t,{}); s=seed.get(t,{})
    rows.append(dict(label=lab,tree_num=t,fp=o['footprint'],gt=f(o['h_field']),
      our_dr=f(o['h_drone']),our_seg=f(o['h_drone_seg']),our_ou=f(o.get('h_ouster')),
      k_dr=f(k.get('Drone Height (m)')),k_ou=f(k.get('Ouster Height (m)')),
      k_seed=f(s.get('seg_height_m')),k_rawmax=f(s.get('raw_max_m')),k_snap=f(s.get('snap_dist_m')),
      ot=ot.get(lab,'')))
def stats(name,pairs):
    e=[a-b for a,b in pairs if a is not None and b is not None]
    if not e: print(name,'n 0'); return
    print("%-42s n=%3d bias %+6.2f  RMSE %5.2f"%(name,len(e),st.mean(e),math.sqrt(st.mean([v*v for v in e]))))
stats("OUR drone (max CHM 1.5 m) - GT",[(r['our_dr'],r['gt']) for r in rows])
stats("KARA csv drone - GT",[(r['k_dr'],r['gt']) for r in rows])
stats("KARA seeded smoothed seed - GT",[(r['k_seed'],r['gt']) for r in rows])
stats("KARA seeded raw max in crown - GT",[(r['k_rawmax'],r['gt']) for r in rows])
stats("KARA csv drone - KARA seed (same?)",[(r['k_dr'],r['k_seed']) for r in rows])
stats("OUR ouster - GT",[(r['our_ou'],r['gt']) for r in rows])
stats("KARA ouster - GT",[(r['k_ou'],r['gt']) for r in rows])
stats("KARA ouster - OUR ouster",[(r['k_ou'],r['our_ou']) for r in rows])
stats("KARA drone - OUR drone",[(r['k_dr'],r['our_dr']) for r in rows])
# same set: trees with all
both=[r for r in rows if None not in (r['k_dr'],r['k_ou'],r['our_dr'],r['our_ou'],r['gt'])]
print("--- common set n",len(both))
for a in ['our_dr','k_dr','our_ou','k_ou']: stats(a+" - GT",[(r[a],r['gt']) for r in both])
print("--- per fp:")
for fp in sorted({r['fp'] for r in rows}):
    rr=[r for r in rows if r['fp']==fp]
    print(' fp',fp,'n',len(rr),'k_ou n',sum(r['k_ou'] is not None for r in rr),'our_ou n',sum(r['our_ou'] is not None for r in rr))
print("--- largest Ouster disagreements (kara-ours):")
for r in sorted([r for r in rows if r['k_ou'] and r['our_ou']],key=lambda r:-abs(r['k_ou']-r['our_ou']))[:12]:
    print(' %s fp%s GT %.1f  ourOu %.2f karaOu %.2f  ourDr %.2f karaDr %s  overtopped %s'%(r['label'],r['fp'],r['gt'],r['our_ou'],r['k_ou'],r['our_dr'] or -1,r['k_dr'],r['ot']))
print("--- largest drone disagreements:")
for r in sorted([r for r in rows if r['k_dr'] and r['our_dr']],key=lambda r:-abs(r['k_dr']-r['our_dr']))[:12]:
    print(' %s fp%s GT %.1f ourDr %.2f karaDr %.2f karaSeed %s rawmax %s snap %s ot %s'%(r['label'],r['fp'],r['gt'],r['our_dr'],r['k_dr'],r['k_seed'],r['k_rawmax'],r['k_snap'],r['ot']))
csv.DictWriter(open(sys.argv[1],'w',newline=''),fieldnames=list(rows[0])).writeheader() if False else None
w=csv.DictWriter(open(sys.argv[1],'w',newline=''),fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
