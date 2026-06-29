#!/usr/bin/env python3
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_combined_2020-2026.csv"; HORIZON=40000; START=100000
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
    for row in r: raw.append((datetime.strptime(row[0],"%Y-%m-%d %H:%M"),float(row[1]),float(row[2])))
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
def run(G,bs,be,rr):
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
        if iu<idn: long=True; tp=bh+rr*R; sl=bl; gi=s+pm[iu]
        else: long=False; tp=bl-rr*R; sl=bh; gi=s+pm[idn]
        end=min(gi+HORIZON,len(hi)); H=hi[gi:end]; L=lo[gi:end]
        if long: th=H>=tp; sh=L<=sl
        else: th=L<=tp; sh=H>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl))
    return sorted(tr,key=lambda x:x[0])
def detail(name,tr,rr):
    n=len(tr); w=sum(1 for _,x in tr if x)
    print("="*80); print(f"  {name}  | RR 1:{rr}"); print("="*80)
    print(f"  {'Yil':<6}{'Savdo':>7}{'WR':>8}{'Daromad@1%':>13}")
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if not yt: continue
        ww=sum(1 for t in yt if t[1]); e=1.0
        for _,x in yt: e*=(1+0.01*rr) if x else 0.99
        print(f"  {y:<6}{len(yt):>7}{ww/len(yt)*100:>7.1f}%{(e-1)*100:>+12.0f}%")
    mon=defaultdict(float)
    for d,x in tr: mon[(d.year,d.month)]+=(0.01*rr) if x else -0.01
    posm=sum(1 for v in mon.values() if v>0)
    print(f"  JAMI: {n} savdo | WR {w/n*100:.1f}% | oy ijobiy {posm}/{len(mon)} ({posm/len(mon)*100:.0f}%)")
    for risk in (0.01,0.005,0.003):
        eq=START; peak=START; mdd=0.0; mineq=START
        for _,x in tr:
            eq*=(1+risk*rr) if x else (1-risk)
            peak=max(peak,eq); mdd=min(mdd,(eq-peak)/peak); mineq=min(mineq,eq)
        print(f"  risk {risk*100:.1f}%: yakuniy ${eq:,.0f} ({(eq/START-1)*100:+.0f}%) | MaxDD {mdd*100:.1f}% | eng past ${mineq:,.0f} | floor$90k: {'OK' if mineq>=90000 else 'BUZILADI ✗'}")
    print()
A=build(True); B=build(False)
detail("SILJISHSIZ 14:30-18:30 (4h) — eng yaxshi daromad/risk", run(B,870,1110,2.0),2.0)
detail("SILJISHSIZ 15:30-18:30 (3h) — balans (WR yuqoriroq)", run(B,930,1110,1.5),1.5)
detail("SILJISH BILAN 15:00-18:30 (3.5h) — floor eng xavfsiz", run(A,900,1110,2.0),2.0)
