#!/usr/bin/env python3
"""Tanlangan oynalar: yillik + DD + prop floor ($90k) + risk% scaling."""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_combined_2020-2026.csv"; PIP=0.0001; HORIZON=30000; START=100000
YEARS=list(range(2020,2027))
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
        dt=datetime.strptime(row[0],"%Y-%m-%d %H:%M"); raw.append((dt,float(row[1]),float(row[2])))
def build(dst):
    rows=[]
    for est,h,l in raw:
        g=est+timedelta(hours=10)
        if dst and is_eu_dst(g.date()): g+=timedelta(hours=1)
        rows.append((g,g.hour*60+g.minute,g.date(),h,l))
    rows.sort(key=lambda x:x[0])
    mod=np.array([r[1] for r in rows]); hi=np.array([r[3] for r in rows]); lo=np.array([r[4] for r in rows])
    sdate=[r[2] for r in rows]; bounds={}; s=0
    for i in range(1,len(sdate)+1):
        if i==len(sdate) or sdate[i]!=sdate[s]: bounds[sdate[s]]=(s,i); s=i
    return mod,hi,lo,bounds
def run(G,bs,be):
    mod,hi,lo,bounds=G; tr=[]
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
def curve(tr,rp):
    eq=START; peak=START; mdd=0.0; mineq=START
    for _,x in tr:
        eq*=(1+rp) if x else (1-rp)
        peak=max(peak,eq); mdd=min(mdd,(eq-peak)/peak); mineq=min(mineq,eq)
    return eq,mdd*100,mineq
def detail(name,tr):
    n=len(tr); w=sum(1 for _,x in tr if x)
    print("="*78); print(f"  {name}"); print("="*78)
    print(f"  {'Yil':<6}{'Savdo':>7}{'WR':>8}{'Net(W-L)':>10}{'Daromad@1%':>13}")
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if not yt: continue
        ww=sum(1 for t in yt if t[1]); ll=len(yt)-ww
        # yillik daromad 1% (compounding ichida emas, alohida ko'rsatkich)
        e=1.0
        for _,x in yt: e*=1.01 if x else 0.99
        print(f"  {y:<6}{len(yt):>7}{ww/len(yt)*100:>7.1f}%{ww-ll:>+10}{(e-1)*100:>+12.1f}%")
    mon=defaultdict(int)
    for d,x in tr: mon[(d.year,d.month)]+=1 if x else -1
    posm=sum(1 for v in mon.values() if v>0)
    print(f"  JAMI: {n} savdo | WR {w/n*100:.1f}% | oy ijobiy {posm}/{len(mon)} ({posm/len(mon)*100:.0f}%)")
    for rp in (0.01,0.005,0.003):
        eq,mdd,mineq=curve(tr,rp)
        floor_ok = mineq>=90000
        print(f"  risk {rp*100:.1f}%: yakuniy ${eq:,.0f} ({(eq/START-1)*100:+.0f}%) | MaxDD {mdd:.1f}% | eng past ${mineq:,.0f} | $90k floor: {'OK ✓' if floor_ok else 'BUZILADI ✗'}")
    print()
A=build(True); B=build(False)
detail("SILJISH BILAN — 11:00-14:00 (3 soat)", run(A,660,840))
detail("SILJISHSIZ — 16:30-18:30 (2 soat, eng yuqori daromad)", run(B,990,1110))
detail("SILJISHSIZ — 11:00-14:00 (3 soat)", run(B,660,840))
