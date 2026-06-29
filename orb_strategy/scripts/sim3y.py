#!/usr/bin/env python3
"""3 yillik ikki ssenariy: 0.4% (xavfsiz) vs 0.75% (yonish bilan).
Model: $100k, oylik foyda yechib olinadi, $90k floor=yonish, yonsa +$550 & 3oy downtime."""
import csv, numpy as np
from datetime import datetime, timedelta, date
DATA="/projects/sandbox/EURUSD_M1_combined_2020-2026.csv"; HORIZON=40000
ACC=100000.0; FLOOR=90000.0; COST=550.0; RR=1.5; DOWNTIME=90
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
# SILJISHSIZ 16:30-18:30
rows=[]
for est,h,l in raw:
    g=est+timedelta(hours=10); rows.append((g,g.hour*60+g.minute,g.date(),h,l))
rows.sort(key=lambda x:x[0])
mod=np.array([r[1] for r in rows]); hi=np.array([r[3] for r in rows]); lo=np.array([r[4] for r in rows])
sdate=[r[2] for r in rows]; bounds={}; s=0
for i in range(1,len(sdate)+1):
    if i==len(sdate) or sdate[i]!=sdate[s]: bounds[sdate[s]]=(s,i); s=i
bs,be=990,1110; tr=[]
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
    if iu<idn: long=True; tp=bh+RR*R; sl=bl; gi=s+pm[iu]
    else: long=False; tp=bl-RR*R; sl=bh; gi=s+pm[idn]
    end=min(gi+HORIZON,len(hi)); H=hi[gi:end]; L=lo[gi:end]
    if long: th=H>=tp; sh=L<=sl
    else: th=L<=tp; sh=H>=sl
    it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
    if it==10**9 and isl==10**9: continue
    tr.append((day,it<isl))
tr.sort(key=lambda x:x[0])

def sim(window_trades, risk):
    banked=0.0; eq=ACC; blow=0; cur=None; down_until=None
    for day,win in window_trades:
        if down_until and day<down_until: continue
        if down_until and day>=down_until: down_until=None; eq=ACC; cur=None
        if cur is None: cur=(day.year,day.month)
        if (day.year,day.month)!=cur:
            if eq>ACC: banked+=eq-ACC; eq=ACC
            cur=(day.year,day.month)
        eq*= (1+risk*RR) if win else (1-risk)
        if eq<=FLOOR:
            blow+=1; banked-=COST; eq=ACC; cur=None
            down_until=day+timedelta(days=DOWNTIME)
    if eq>ACC: banked+=eq-ACC
    return banked, blow

# 3 yillik oynalar
starts=[date(2020,1,1),date(2021,1,1),date(2022,1,1),date(2023,5,1)]
print("="*86)
print("  3 YILLIK SSENARIYLAR — 16:30-18:30, RR 1:1.5  ($100k, oylik withdrawal, 100% split)")
print("="*86)
for st in starts:
    en=date(st.year+3,st.month,28) if st.month!=5 else date(st.year+3,5,31)
    wt=[t for t in tr if st<=t[0]<en]
    if len(wt)<300: 
        # oxirgi to'liq 3 yil bo'lmasligi mumkin -> mavjudini ol
        pass
    b04,bl04=sim(wt,0.004)
    b075,bl075=sim(wt,0.0075)
    lbl=f"{st.year}-{en.year}"
    print(f"\n  Davr {lbl} ({len(wt)} savdo):")
    print(f"    Ssenariy 1 (0.4%):  jami +${b04:,.0f}  | yongan prop: {bl04}")
    print(f"    Ssenariy 2 (0.75%): jami +${b075:,.0f}  | yongan prop: {bl075}")
# o'rtacha
import statistics
res04=[];res075=[];bl04l=[];bl075l=[]
for st in starts:
    en=date(st.year+3,st.month,28) if st.month!=5 else date(st.year+3,5,31)
    wt=[t for t in tr if st<=t[0]<en]
    b,bl=sim(wt,0.004); res04.append(b); bl04l.append(bl)
    b,bl=sim(wt,0.0075); res075.append(b); bl075l.append(bl)
print("\n"+"="*86)
print(f"  O'RTACHA (3 yil):")
print(f"    Ssenariy 1 (0.4%):  +${statistics.mean(res04):,.0f} | o'rtacha yongan: {statistics.mean(bl04l):.1f}")
print(f"    Ssenariy 2 (0.75%): +${statistics.mean(res075):,.0f} | o'rtacha yongan: {statistics.mean(bl075l):.1f}")
print("  (Eslatma: real payout ~80% -> yuqoridagini 0.8 ga ko'paytiring)")
