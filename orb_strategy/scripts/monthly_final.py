#!/usr/bin/env python3
"""Siljish bilan 11:00-14:00 — oylar kesimida (2020-2026)."""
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
bs,be=660,840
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
tr.sort(key=lambda x:x[0])
UZM=["","Yan","Fev","Mar","Apr","May","Iyn","Iyl","Avg","Sen","Okt","Noy","Dek"]
mon=defaultdict(lambda:[0,0])
for d,x in tr: mon[(d.year,d.month)][0 if x else 1]+=1
# jadval: qatorlar=oy, ustun=yil, qiymat = net (W-L)
print("Net savdo (Yutuq - Yutqaz) har oy uchun:\n")
hdr="  Oy  " + "".join(f"{y:>7}" for y in range(2020,2027))
print(hdr); print("  "+"-"*(len(hdr)-2))
for m in range(1,13):
    line=f"  {UZM[m]:<4}"
    for y in range(2020,2027):
        if (y,m) in mon:
            w,l=mon[(y,m)]; line+=f"{w-l:>+7}"
        else: line+="      ."
    print(line)
print("  "+"-"*(len(hdr)-2))
line="  JAMI"
for y in range(2020,2027):
    tot=sum((mon[(y,m)][0]-mon[(y,m)][1]) for m in range(1,13) if (y,m) in mon)
    line+=f"{tot:>+7}"
print(line)
# WR har yil
print("\n  WR%  ", end="")
for y in range(2020,2027):
    yt=[t for t in tr if t[0].year==y]; w=sum(1 for t in yt if t[1])
    print(f"{w/len(yt)*100:>6.1f}", end="")
print()
# eng yomon va eng yaxshi oy
allm={k:v[0]-v[1] for k,v in mon.items()}
worst=min(allm,key=allm.get); best=max(allm,key=allm.get)
posm=sum(1 for v in allm.values() if v>0)
print(f"\n  Jami {len(tr)} savdo | oy ijobiy {posm}/{len(allm)} ({posm/len(allm)*100:.0f}%)")
print(f"  Eng yaxshi oy: {best[0]}-{UZM[best[1]]} ({allm[best]:+} net)")
print(f"  Eng yomon oy:  {worst[0]}-{UZM[worst[1]]} ({allm[worst]:+} net)")
