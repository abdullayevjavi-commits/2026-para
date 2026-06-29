#!/usr/bin/env python3
"""
TO'G'RILANGAN ORB: savdo TP/SL'gacha kunlar oshib ketsa ham ochiq qoladi.
Har kun o'z diapazoni bo'yicha yangi savdo (overlapping ruxsat).
1:1 RR, har savdoga $1000 risk.
"""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict

DATA="/projects/sandbox/EURUSD_M1_combined.csv"; PIP=0.0001; RISK=1000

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
    for row in r:
        est=datetime.strptime(row[0],"%Y-%m-%d %H:%M")
        raw.append((est,float(row[2]),float(row[3])))  # est, high, low

def build_global(dst):
    rows=[]
    for est,h,l in raw:
        g=est+timedelta(hours=10)
        if dst and is_eu_dst(g.date()): g+=timedelta(hours=1)
        rows.append((g, g.hour*60+g.minute, g.date(), h, l))
    rows.sort(key=lambda x:x[0])
    mod=np.array([r[1] for r in rows])
    sdate=[r[2] for r in rows]
    hi=np.array([r[3] for r in rows]); lo=np.array([r[4] for r in rows])
    # kun chegaralari (sdate o'zgargan joy)
    bounds={}
    start=0
    for i in range(1,len(sdate)+1):
        if i==len(sdate) or sdate[i]!=sdate[start]:
            bounds[sdate[start]]=(start,i); start=i
    return mod,sdate,hi,lo,bounds

def run(dst,bs,be):
    mod,sdate,hi,lo,bounds=build_global(dst)
    N=len(hi)
    trades=[]; unresolved=0
    for day,(s,e) in sorted(bounds.items()):
        dmod=mod[s:e]
        bm=(dmod>=bs)&(dmod<be)
        if bm.sum()<5: continue
        bh=hi[s:e][bm].max(); bl=lo[s:e][bm].min(); R=bh-bl
        if R<=0: continue
        # kun ichida box'dan keyin birinchi breakout
        pm=np.where(dmod>=be)[0]
        if len(pm)<1: continue
        ph=hi[s:e][pm]; pl=lo[s:e][pm]
        up=ph>=bh; dn=pl<=bl
        iu=up.argmax() if up.any() else 10**9
        idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        if iu<idn: long=True; tp=bh+R; sl=bl; gi=s+pm[iu]
        else: long=False; tp=bl-R; sl=bh; gi=s+pm[idn]
        # gi dan boshlab GLOBAL forward (kunlar oshsa ham) TP/SL
        H=hi[gi:]; L=lo[gi:]
        if long: th=H>=tp; sh=L<=sl
        else: th=L<=tp; sh=H>=sl
        it=th.argmax() if th.any() else 10**9
        isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9:
            unresolved+=1; continue
        trades.append((day, it<isl))   # teng -> loss
    return sorted(trades,key=lambda x:x[0]), unresolved

def stats(name,tr,unres):
    n=len(tr); w=sum(1 for _,x in tr if x)
    print("="*70)
    print(f"  {name}")
    print("="*70)
    print(f"  Jami savdo: {n} | yutuq {w} | yutqaz {n-w} | WR {w/n*100:.1f}% | yopilmagan {unres}")
    # dollar
    eq=np.cumsum([RISK if x else -RISK for _,x in tr]); eq=np.concatenate([[0],eq])
    peak=np.maximum.accumulate(eq); mdd=(eq-peak).min()
    trough=np.minimum.accumulate(eq); mru=(eq-trough).max()
    print(f"  YAKUNIY: {eq[-1]:+,.0f}$  -> balans ${100000+eq[-1]:,.0f}  ({eq[-1]/1000:+.0f}% agar $1k risk)")
    print(f"  MAX MINUS (drawdown): -${-mdd:,.0f}")
    print(f"  MAX PLUS  (run-up):   +${mru:,.0f}")
    # oylik
    mon=defaultdict(lambda:[0,0])
    for day,x in tr: mon[(day.year,day.month)][0 if x else 1]+=1
    UZM=["","Yan","Fev","Mar","Apr","May","Iyn","Iyl","Avg","Sen","Okt","Noy","Dek"]
    print("  --- oylik ($) ---")
    for y in (2024,2025,2026):
        line=f"  {y}: "
        yt=0
        for m in range(1,13):
            if (y,m) in mon:
                ww,ll=mon[(y,m)]; net=(ww-ll)*RISK; yt+=net
                line+=f"{UZM[m]}{net//1000:+d}k "
        print(line+f" | JAMI {yt:+,}$")
    print()

for dst,(bs,be),lbl in [(True,(690,840),"A: SILJISH BILAN 11:30-14:00 (sessiya)"),
                         (False,(660,810),"B: SILJISHSIZ 11:00-13:30 (GMT+5)")]:
    tr,unres=run(dst,bs,be)
    stats(lbl,tr,unres)
