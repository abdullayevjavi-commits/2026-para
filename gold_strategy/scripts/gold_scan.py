#!/usr/bin/env python3
"""XAUUSD intraday ORB skaner: barcha sessiyalar, RR 1/1.5/2, 1% risk, ikki rejim."""
import csv, numpy as np
from datetime import datetime, timedelta, date
DATA="/projects/sandbox/XAUUSD_M1_ALL.csv"; RISK=0.01
ts=[];hi=[];lo=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r: ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
hi=np.array(hi); lo=np.array(lo)
dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
def ls(y,m):
    d=date(y,m,28)
    while d.month==m: d+=timedelta(days=1)
    d-=timedelta(days=1)
    while d.weekday()!=6: d-=timedelta(days=1)
    return d
def isdst(d): return ls(d.year,3)<=d<ls(d.year,10)
def build(dst):
    arr=[]
    for dt in dts:
        g=dt+timedelta(hours=10)
        if dst and isdst(g.date()): g+=timedelta(hours=1)
        arr.append((g,g.hour*60+g.minute,g.date()))
    order=sorted(range(len(arr)),key=lambda i:arr[i][0])
    mod=np.array([arr[i][1] for i in order]); H=hi[order]; L=lo[order]
    sd=[arr[i][2] for i in order]; bnd={}; s=0
    for i in range(1,len(sd)+1):
        if i==len(sd) or sd[i]!=sd[s]: bnd[sd[s]]=(s,i); s=i
    return mod,H,L,bnd
def run(G,bs,be,rr):
    mod,H,L,bnd=G; tr=[]
    for day,(s,e) in bnd.items():
        dm=mod[s:e]; bm=(dm>=bs)&(dm<be)
        if bm.sum()<5: continue
        bh=H[s:e][bm].max(); bl=L[s:e][bm].min(); R=bh-bl
        if R<=0: continue
        pm=np.where(dm>=be)[0]
        if len(pm)<2: continue
        ph=H[s:e][pm]; pl=L[s:e][pm]; up=ph>=bh; dn=pl<=bl
        iu=up.argmax() if up.any() else 10**9; idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        long=iu<idn; k=iu if long else idn
        if long: tp=bh+rr*R; sl=bl; entry=bh
        else: tp=bl-rr*R; sl=bh; entry=bl
        hh=ph[k:]; ll=pl[k:]
        if long: th=hh>=tp; sh=ll<=sl
        else: th=ll<=tp; sh=hh>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it<isl: rm=rr
        elif isl<it: rm=-1.0
        else:
            mid=(hh[-1]+ll[-1])/2; rm=(mid-entry)/R if long else (entry-mid)/R; rm=max(-1,min(rr,rm))
        tr.append((day,rm))
    return sorted(tr,key=lambda x:x[0])
def met(tr,risk):
    n=len(tr)
    if n<1000: return None
    eq=1.0;peak=1.0;mdd=0.0
    for _,rm in tr: eq*=(1+risk*rm);peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    yp=0;ya=0;recent=[]
    for y in range(2017,2027):
        yt=[t for t in tr if t[0].year==y]
        if yt:
            ya+=1;e=1.0
            for _,rm in yt: e*=(1+risk*rm)
            if e>1: yp+=1
            if y>=2022: recent.append((e-1)*100)
    return (eq-1)*100,mdd*100,yp,ya,(np.median(recent) if recent else 0)
STARTS=[h*60+m for h in range(0,23) for m in (0,30)]
LENS=[120,180,240,300]
for dst in (False,True):
    G=build(dst); name="SILJISHSIZ" if not dst else "SILJISH"
    rows=[]
    for rr in (1.0,1.5,2.0):
        for bs in STARTS:
            for L in LENS:
                be=bs+L
                if be>=24*60: continue
                m=met(run(G,bs,be,rr),RISK)
                if m: rows.append((rr,bs,L,m))
    rows.sort(key=lambda x:-x[3][4])  # recent median bo'yicha
    print(f"\n{'='*96}\n  XAUUSD {name} INTRADAY | 1% risk | TOP (so'nggi yillar 2022-2026 median bo'yicha)\n{'='*96}")
    print(f"  {'RR':>5}{'Oyna':>14}{'Uzn':>5}{'Jami%':>9}{'MaxDD%':>9}{'Yil+':>7}{'RecentMed':>11}")
    for rr,bs,L,(ret,mdd,yp,ya,rm) in rows[:10]:
        lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
        print(f"  {rr:>5}{lab:>14}{L/60:>4.1f}h{ret:>+8.0f}%{mdd:>+8.0f}%{yp:>3}/{ya:<2}{rm:>+10.0f}%")
print("\nDONE")
