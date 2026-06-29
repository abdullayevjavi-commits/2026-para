#!/usr/bin/env python3
"""Prop hisob (1% risk, compounding) — oylik kesim, MaxDD%."""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_combined.csv"; PIP=0.0001; HORIZON=30000; RP=0.01; START=100000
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
        est=datetime.strptime(row[0],"%Y-%m-%d %H:%M"); raw.append((est,float(row[2]),float(row[3])))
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
UZM=["","Yan","Fev","Mar","Apr","May","Iyn","Iyl","Avg","Sen","Okt","Noy","Dek"]
def rep(name,tr):
    n=len(tr); w=sum(1 for _,x in tr if x)
    bal=START; peak=START; maxdd=0.0; maxru=0.0; trough=START
    monW=defaultdict(lambda:[0,0]); monBal={}
    for day,x in tr:
        bal*= (1+RP) if x else (1-RP)
        peak=max(peak,bal); maxdd=min(maxdd,(bal-peak)/peak)
        trough=min(trough,bal); maxru=max(maxru,(bal-trough)/trough)
        monW[(day.year,day.month)][0 if x else 1]+=1
        monBal[(day.year,day.month)]=bal
    print("="*76); print(f"  {name}"); print("="*76)
    prev=START
    for y in (2024,2025,2026):
        line=f"  {y}:"; 
        for m in range(1,13):
            if (y,m) in monW:
                wn,ls=monW[(y,m)]; line+=f" {UZM[m]}({wn}/{ls})"
        # yil oxiri balans
        ks=[k for k in monBal if k[0]==y]
        ybal=monBal[max(ks)] if ks else prev
        print(line)
        print(f"        -> {y} oxiri balans: ${ybal:,.0f}")
        prev=ybal
    print(f"  Jami {n} savdo | WR {w/n*100:.1f}% (W{w}/L{n-w})")
    print(f"  YAKUNIY balans: ${bal:,.0f}  (daromad {(bal/START-1)*100:+.1f}%)")
    print(f"  MAX DRAWDOWN: {maxdd*100:.1f}%  (${-maxdd*peak:,.0f} atrofida)")
    print(f"  MAX RUN-UP:   +{maxru*100:.1f}%")
    print(f"  PROP 10% limit: {'OK, SIGADI ✓' if maxdd*100>-10 else 'BUZADI ✗'}\n")
A=build(True)
rep("19:30-22:30 (3 soat) — TAVSIYA (NY sessiya, siljish bilan)", run(A,1170,1350))
rep("19:30-23:00 (3.5 soat) — eng kichik drawdown", run(A,1170,1380))
