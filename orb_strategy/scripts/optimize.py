#!/usr/bin/env python3
"""ENG KUCHLI strategiyani topish: RR + oyna + risk% optimizatsiya.
Mezon: HAR 7 YIL IJOBIY + eng yuqori Calmar (daromad/|MaxDD|) + prop xavfsiz."""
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
def metr(tr,rr,risk=0.01):
    n=len(tr)
    if n<200: return None
    w=sum(1 for _,x in tr if x)
    eq=1.0;peak=1.0;mdd=0.0;mineq=1.0
    for _,x in tr:
        eq*=(1+risk*rr) if x else (1-risk)
        peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak);mineq=min(mineq,eq)
    yr={}
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,x in yt: e*=(1+risk*rr) if x else (1-risk)
            yr[y]=e-1
    mon=defaultdict(float)
    for d,x in tr: mon[(d.year,d.month)]+=(risk*rr) if x else -risk
    posm=sum(1 for v in mon.values() if v>0)
    return dict(n=n,wr=w/n*100,ret=(eq-1)*100,mdd=mdd*100,allpos=all(v>0 for v in yr.values()),
                pos_pct=posm/len(mon)*100,minyr=min(yr.values())*100,yr=yr)
STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENS=[120,180,240,300,360]
RRS=[1.0,1.25,1.5,1.75,2.0]
allc=[]
for dst in (True,False):
    G=build(dst)
    for rr in RRS:
        for bs in STARTS:
            for L in LENS:
                be=bs+L
                if be>=24*60: continue
                tr=run(G,bs,be,rr)
                m=metr(tr,rr,0.01)
                if m and m['allpos'] and m['wr']>= ({1.0:50,1.25:44.4,1.5:40,1.75:36.4,2.0:33.3}[rr]+3):
                    allc.append((dst,rr,bs,L,m,tr))
# Calmar bo'yicha saralash
allc.sort(key=lambda x:-(x[4]['ret']/abs(x[4]['mdd'])))
print("="*104)
print("HAR 7 YIL IJOBIY strategiyalar — Calmar (daromad/MaxDD) bo'yicha TOP (1% risk)")
print("="*104)
print(f"{'Rejim':<10}{'RR':>5}{'Oyna':>14}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Daromad%':>10}{'MaxDD%':>9}{'Calmar':>8}{'Eng yomon yil':>14}{'Oy+%':>6}")
print("-"*104)
for dst,rr,bs,L,m,tr in allc[:15]:
    lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
    nm="SILJISH" if dst else "SILJISHSIZ"
    print(f"{nm:<10}{rr:>5}{lab:>14}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['ret']:>+9.0f}%{m['mdd']:>+8.1f}%{m['ret']/abs(m['mdd']):>8.1f}{m['minyr']:>+13.1f}%{m['pos_pct']:>5.0f}%")
# Eng yaxshini tanlab, optimal risk topish (MaxDD ~ -7% bo'lsin, 10% ga zaxira)
print("\n"+"="*104)
print("G'OLIB STRATEGIYA + OPTIMAL RISK (MaxDD ~ -7% bo'ladigan, 10% limitга zaxira bilan)")
print("="*104)
dst,rr,bs,L,m,tr=allc[0]
lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
nm="SILJISH BILAN" if dst else "SILJISHSIZ"
print(f"  Rejim: {nm} | RR 1:{rr} | Oyna: {lab} ({L/60:.1f}h) | WR {m['wr']:.1f}% | har 7 yil ijobiy")
# optimal risk: eng katta risk, MaxDD >= -7.5%
best_r=0.001
for ri in range(1,21):
    r=ri/1000
    mm=metr(tr,rr,r)
    if mm['mdd']>=-7.5: best_r=r
mm=metr(tr,rr,best_r)
print(f"  >>> OPTIMAL RISK: {best_r*100:.1f}% har savdoga")
print(f"  >>> {best_r*100:.1f}% riskда: yakuniy ${START*(1+mm['ret']/100):,.0f} ({mm['ret']:+.0f}%) | MaxDD {mm['mdd']:.1f}%")
print(f"  Yillik daromad ({best_r*100:.1f}% risk):")
for y,v in mm['yr'].items():
    print(f"     {y}: {v*100:+.1f}%")
