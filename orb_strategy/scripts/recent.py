#!/usr/bin/env python3
"""So'nggi davrlar (2016-2026, 2020-2026) bo'yicha realroq kutilma + risk darajalari."""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_ALL.csv"; HORIZON=40000
def last_sunday(y,m):
    d=date(y,m,28)
    while d.month==m: d+=timedelta(days=1)
    d-=timedelta(days=1)
    while d.weekday()!=6: d-=timedelta(days=1)
    return d
def is_eu_dst(d): return last_sunday(d.year,3)<=d<last_sunday(d.year,10)
ts=[];hi=[];lo=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r: ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
hi=np.array(hi); lo=np.array(lo)
dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
arr=[]
for dt in dts:
    g=dt+timedelta(hours=10); arr.append((g,g.hour*60+g.minute,g.date()))
order=sorted(range(len(arr)),key=lambda i:arr[i][0])
mod=np.array([arr[i][1] for i in order]); H=hi[order]; L=lo[order]
sdate=[arr[i][2] for i in order]; bounds=[]; s=0
keys=[]
b={}
s=0
for i in range(1,len(sdate)+1):
    if i==len(sdate) or sdate[i]!=sdate[s]: b[sdate[s]]=(s,i); s=i
def run(bs,be,rr):
    tr=[]
    for day,(s,e) in b.items():
        dm=mod[s:e]; bm=(dm>=bs)&(dm<be)
        if bm.sum()<5: continue
        bh=H[s:e][bm].max(); bl=L[s:e][bm].min(); R=bh-bl
        if R<=0: continue
        pm=np.where(dm>=be)[0]
        if len(pm)<1: continue
        ph=H[s:e][pm]; pl=L[s:e][pm]; up=ph>=bh; dn=pl<=bl
        iu=up.argmax() if up.any() else 10**9; idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        if iu<idn: long=True;tp=bh+rr*R;sl=bl;gi=s+pm[iu]
        else: long=False;tp=bl-rr*R;sl=bh;gi=s+pm[idn]
        end=min(gi+HORIZON,len(H)); h=H[gi:end]; l=L[gi:end]
        if long: th=h>=tp; sh=l<=sl
        else: th=l<=tp; sh=h>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl))
    return sorted(tr,key=lambda x:x[0])
def stats(tr,rr,risk,y0,y1):
    sub=[t for t in tr if y0<=t[0].year<=y1]
    if not sub: return None
    n=len(sub); w=sum(1 for _,x in sub if x)
    eq=1.0;peak=1.0;mdd=0.0
    for _,x in sub:
        eq*=(1+risk*rr) if x else (1-risk)
        peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    ny=y1-y0+1
    cagr=((eq)**(1/ny)-1)*100
    return n,w/n*100,(eq-1)*100,mdd*100,cagr
CONF=[("NORMAL 11:30-13:30 RR1:1.5",690,810,1.5),
      ("AGRESSIV 15:30-18:30 RR1:2",930,1110,2.0)]
for nm,bs,be,rr in CONF:
    tr=run(bs,be,rr)
    print("="*78); print(f"  {nm}"); print("="*78)
    for (y0,y1,lbl) in [(2016,2026,"So'nggi 11 yil (2016-2026)"),(2020,2026,"So'nggi 6.5 yil (2020-2026)")]:
        print(f"  --- {lbl} ---")
        print(f"  {'Risk':>6}{'Daromad%':>11}{'MaxDD%':>9}{'CAGR/yil':>10}")
        for risk in (0.003,0.004,0.005,0.0075):
            r=stats(tr,rr,risk,y0,y1)
            if r: print(f"  {risk*100:>5.2f}%{r[2]:>+10.0f}%{r[3]:>+8.1f}%{r[4]:>+9.1f}%")
    print()
