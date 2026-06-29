#!/usr/bin/env python3
"""$100k prop, har savdoga $1000 risk (1:1). Oylik P&L, max DD, max run-up."""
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
        raw.append((est,float(row[2]),float(row[3]),float(row[4])))

def build(dst):
    days=defaultdict(lambda:([],[],[]))
    for est,h,l,c in raw:
        g=est+timedelta(hours=10)
        if dst and is_eu_dst(g.date()): g+=timedelta(hours=1)
        mod=g.hour*60+g.minute; d=days[g.date()]
        d[0].append(mod); d[1].append(h); d[2].append(l)
    return {k:(np.array(m),np.array(h),np.array(l)) for k,(m,h,l) in days.items()}

def run(days,bs,be):
    tr=[]
    for day,(mod,hi,lo) in days.items():
        bm=(mod>=bs)&(mod<be)
        if bm.sum()<5: continue
        bh=hi[bm].max(); bl=lo[bm].min(); R=bh-bl
        if R<=0: continue
        am=mod>=be
        if am.sum()<2: continue
        ha=hi[am]; la=lo[am]
        up=ha>=bh; dn=la<=bl
        iu=up.argmax() if up.any() else 10**9
        idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        if iu<idn: long=True; tp=bh+R; sl=bl; k=iu
        else: long=False; tp=bl-R; sl=bh; k=idn
        hw=ha[k:]; lw=la[k:]
        if long: th=hw>=tp; sh=lw<=sl
        else: th=lw<=tp; sh=hw>=sl
        it=th.argmax() if th.any() else 10**9
        isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day, it<isl))
    return sorted(tr,key=lambda x:x[0])

def report(name, tr):
    print("="*78)
    print(f"  {name}")
    print(f"  Boshlang'ich balans: $100,000 | har savdoga risk: $1,000 (1:1)")
    print("="*78)
    # oylik
    mon=defaultdict(lambda:[0,0])
    for day,win in tr:
        mon[(day.year,day.month)][0 if win else 1]+=1
    print(f"  {'Oy':<9}{'Yutuq':>7}{'Yutqaz':>8}{'Net $':>11}{'Balans $':>13}")
    print("  "+"-"*46)
    bal=100000; eq=[0.0]
    UZM=["","Yan","Fev","Mar","Apr","May","Iyn","Iyl","Avg","Sen","Okt","Noy","Dek"]
    cur=0
    for y in (2024,2025,2026):
        ynet=0
        for m in range(1,13):
            if (y,m) not in mon: continue
            w,l=mon[(y,m)]; net=(w-l)*RISK; ynet+=net; bal+=net
            print(f"  {y} {UZM[m]:<4}{w:>7}{l:>8}{net:>+11,}{bal:>13,}")
        print(f"  {'  '+str(y)+' JAMI':<9}{'':>7}{'':>8}{ynet:>+11,}{bal:>13,}")
        print("  "+"-"*46)
    # equity ketma-ketlik (drawdown / run-up uchun)
    e=0
    for day,win in tr:
        e+= RISK if win else -RISK
        eq.append(e)
    eq=np.array(eq)
    # max drawdown (peak->trough)
    peak=np.maximum.accumulate(eq); dd=eq-peak; mdd=dd.min()
    # max run-up (trough->peak)
    trough=np.minimum.accumulate(eq); ru=eq-trough; mru=ru.max()
    final=eq[-1]
    nW=sum(1 for _,w in tr if w); nL=len(tr)-nW
    print(f"  Jami savdo: {len(tr)} | yutuq {nW} | yutqaz {nL} | WR {nW/len(tr)*100:.1f}%")
    print(f"  >>> MAX MINUS (drawdown): -${-mdd:,.0f}")
    print(f"  >>> MAX PLUS  (run-up):   +${mru:,.0f}")
    print(f"  >>> YAKUNIY natija: {final:+,.0f}$   -> balans ${100000+final:,.0f}")
    print(f"  >>> Daromad: {final/100000*100:+.1f}%  (29 oyda)")
    print()

dst=build(True); fix=build(False)
report("STRATEGIYA A — SILJISH BILAN (DST), oyna 11:30-14:00 (sessiya)", run(dst,690,840))
report("STRATEGIYA B — SILJISHSIZ (doimiy GMT+5), oyna 11:00-13:30", run(fix,660,810))
