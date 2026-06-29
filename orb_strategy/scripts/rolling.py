#!/usr/bin/env python3
"""Istalgan oydan boshlasang, N oydan keyin plusdami? + underwater davri."""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_combined_2020-2026.csv"; HORIZON=30000
def last_sunday(y,m):
    d=date(y,m,28)
    while d.month==m: d+=timedelta(days=1)
    d-=timedelta(days=1)
    while d.weekday()!=6: d-=timedelta(days=1)
    return d
def is_eu_dst(d): return last_sunday(d.year,3)<=d<last_sunday(d.year,10)
raw=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r: raw.append((datetime.strptime(row[0],"%Y-%m-%d %H:%M"),float(row[1]),float(row[2])))
rows=[]
for est,h,l in raw:
    g=est+timedelta(hours=10)
    if is_eu_dst(g.date()): g+=timedelta(hours=1)
    rows.append((g,g.hour*60+g.minute,g.date(),h,l))
rows.sort(key=lambda x:x[0])
mod=np.array([r[1] for r in rows]); hi=np.array([r[3] for r in rows]); lo=np.array([r[4] for r in rows])
sdate=[r[2] for r in rows]; bounds={}; s=0
for i in range(1,len(sdate)+1):
    if i==len(sdate) or sdate[i]!=sdate[s]: bounds[sdate[s]]=(s,i); s=i
bs,be=660,840; tr=[]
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
tr.sort(key=lambda x:x[0])
# oylik net seriya (tartibda)
mon=defaultdict(int)
for d,x in tr: mon[(d.year,d.month)]+= 1 if x else -1
keys=sorted(mon); series=[mon[k] for k in keys]
n=len(series)
print(f"Jami {n} oy ({keys[0]} ... {keys[-1]})\n")
# rolling N-oy: istalgan oydan boshlab N oy yig'indisi plusdami?
for N in (3,6,12):
    res=[sum(series[i:i+N]) for i in range(0,n-N+1)]
    pos=sum(1 for x in res if x>0)
    print(f"  {N:>2} oylik oyna: {pos}/{len(res)} plusda ({pos/len(res)*100:.0f}%) | "
          f"eng yomon {min(res):+} net | o'rtacha {sum(res)/len(res):+.1f} net")
# underwater: cumulative, peak, necha oy peakka qaytmaydi
cum=np.cumsum(series); peak=-10**9; under=0; maxunder=0; peakidx=0; worst=(0,0)
run=0
cmax=np.maximum.accumulate(cum)
under_run=0; max_run=0
for i in range(n):
    if cum[i]>=cmax[i]: under_run=0
    else: under_run+=1; max_run=max(max_run,under_run)
print(f"\n  Eng uzoq 'suv ostida' (yangi cho'qqiga qaytmagan) davr: {max_run} oy")
# har yil ichida boshlab yil oxirigacha
print("\n  Har yil boshidan oxirigacha net (Yan->Dek):")
for y in range(2020,2026):
    ys=[mon[(y,m)] for m in range(1,13) if (y,m) in mon]
    print(f"     {y}: {sum(ys):+} net")
