#!/usr/bin/env python3
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_combined.csv"; PIP=0.0001; RISK=1000; HORIZON=30000
raw=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r:
        est=datetime.strptime(row[0],"%Y-%m-%d %H:%M"); raw.append((est,float(row[2]),float(row[3])))
# SILJISHSIZ: doimiy GMT+5 = EST+10h, DST yo'q
rows=[]
for est,h,l in raw:
    g=est+timedelta(hours=10)
    rows.append((g,g.hour*60+g.minute,g.date(),h,l))
rows.sort(key=lambda x:x[0])
mod=np.array([r[1] for r in rows]); hi=np.array([r[3] for r in rows]); lo=np.array([r[4] for r in rows])
sdate=[r[2] for r in rows]; bounds={}; s=0
for i in range(1,len(sdate)+1):
    if i==len(sdate) or sdate[i]!=sdate[s]: bounds[sdate[s]]=(s,i); s=i
def run(bs,be):
    tr=[]
    for day,(s,e) in bounds.items():
        dm=mod[s:e]; bm=(dm>=bs)&(dm<be)
        if bm.sum()<5: continue
        bh=hi[s:e][bm].max(); bl=lo[s:e][bm].min(); R=bh-bl
        if R<=0: continue
        pm=np.where(dm>=be)[0]
        if len(pm)<1: continue
        ph=hi[s:e][pm]; pl=lo[s:e][pm]; up=ph>=bh; dn=pl<=bl
        iu=up.argmax() if up.any() else 10**9; idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        if iu<idn: long=True;tp=bh+R;sl=bl;gi=s+pm[iu]
        else: long=False;tp=bl-R;sl=bh;gi=s+pm[idn]
        end=min(gi+HORIZON,len(hi)); H=hi[gi:end]; L=lo[gi:end]
        if long: th=H>=tp; sh=L<=sl
        else: th=L<=tp; sh=H>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl))
    return sorted(tr,key=lambda x:x[0])
UZM=["","Yan","Fev","Mar","Apr","May","Iyn","Iyl","Avg","Sen","Okt","Noy","Dek"]
def rep(name,tr):
    n=len(tr); w=sum(1 for _,x in tr if x)
    eq=np.cumsum([RISK if x else -RISK for _,x in tr]); eq=np.concatenate([[0],eq])
    mdd=(eq-np.maximum.accumulate(eq)).min(); mru=(eq-np.minimum.accumulate(eq)).max()
    mon=defaultdict(lambda:[0,0])
    for day,x in tr: mon[(day.year,day.month)][0 if x else 1]+=1
    posM=sum(1 for k in mon if (mon[k][0]-mon[k][1])>0)
    print("="*74); print(f"  {name}"); print("="*74)
    for y in (2024,2025,2026):
        line=f"  {y}:"; yt=0
        for m in range(1,13):
            if (y,m) in mon:
                wn,ls=mon[(y,m)]; net=(wn-ls)*RISK; yt+=net; line+=f" {UZM[m]}{net//1000:+d}"
        print(line+f"   | JAMI {yt:+,}$")
    print(f"  Jami {n} savdo | WR {w/n*100:.1f}% | oy ijobiy {posM}/{len(mon)} ({posM/len(mon)*100:.0f}%)")
    print(f"  YAKUNIY: {int(eq[-1]):+,}$ (balans ${100000+int(eq[-1]):,}) | MAX MINUS -${-int(mdd):,} | MAX PLUS +${int(mru):,}\n")
rep("11:30-13:30 (2h) — eng yuqori foyda", run(690,810))
rep("11:00-13:30 (2.5h)", run(660,810))
rep("11:00-14:00 (3h) — har 3 yil ijobiy", run(660,840))
rep("16:30-18:30 (2h) — eng barqaror (NY sessiya)", run(990,1110))
