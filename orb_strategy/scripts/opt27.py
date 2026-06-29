#!/usr/bin/env python3
"""26 yillik optimizatsiya: RR x oyna x rejim. Entry bir marta, RR alohida resolve."""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_ALL.csv"; HORIZON=40000
YEARS=list(range(2000,2027))
def last_sunday(y,m):
    d=date(y,m,28)
    while d.month==m: d+=timedelta(days=1)
    d-=timedelta(days=1)
    while d.weekday()!=6: d-=timedelta(days=1)
    return d
def is_eu_dst(d): return last_sunday(d.year,3)<=d<last_sunday(d.year,10)
print("o'qilyapti...")
ts=[]; hi=[]; lo=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r:
        ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
hi=np.array(hi); lo=np.array(lo)
dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
print(f"{len(hi):,} bar")
def build(dst):
    arr=[]
    for i,dt in enumerate(dts):
        g=dt+timedelta(hours=10)
        if dst and is_eu_dst(g.date()): g+=timedelta(hours=1)
        arr.append((g, g.hour*60+g.minute, g.date()))
    order=sorted(range(len(arr)), key=lambda i:arr[i][0])
    mod=np.array([arr[i][1] for i in order]); H=hi[order]; L=lo[order]
    sdate=[arr[i][2] for i in order]
    bounds={}; s=0
    for i in range(1,len(sdate)+1):
        if i==len(sdate) or sdate[i]!=sdate[s]: bounds[sdate[s]]=(s,i); s=i
    return mod,H,L,bounds
def entries(G,bs,be):
    mod,H,L,bounds=G; out=[]
    for day,(s,e) in bounds.items():
        dm=mod[s:e]; bm=(dm>=bs)&(dm<be)
        if bm.sum()<5: continue
        bh=H[s:e][bm].max(); bl=L[s:e][bm].min(); R=bh-bl
        if R<=0: continue
        pm=np.where(dm>=be)[0]
        if len(pm)<1: continue
        ph=H[s:e][pm]; pl=L[s:e][pm]; up=ph>=bh; dn=pl<=bl
        iu=up.argmax() if up.any() else 10**9; idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        if iu<idn: out.append((day,True,bh,bl,R,s+pm[iu]))
        else: out.append((day,False,bh,bl,R,s+pm[idn]))
    return out
def resolve(G,ents,rr):
    mod,H,L,bounds=G; tr=[]
    for day,long,bh,bl,R,gi in ents:
        if long: tp=bh+rr*R; sl=bl
        else: tp=bl-rr*R; sl=bh
        end=min(gi+HORIZON,len(H)); h=H[gi:end]; l=L[gi:end]
        if long: th=h>=tp; sh=l<=sl
        else: th=l<=tp; sh=h>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl))
    return sorted(tr,key=lambda x:x[0])
def met(tr,rr,risk=0.01):
    n=len(tr)
    if n<400: return None
    w=sum(1 for _,x in tr if x)
    eq=1.0;peak=1.0;mdd=0.0
    for _,x in tr:
        eq*=(1+risk*rr) if x else (1-risk)
        peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    yp=0; yt_all=0
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if yt:
            yt_all+=1; e=1.0
            for _,x in yt: e*=(1+risk*rr) if x else (1-risk)
            if e>1: yp+=1
    mon=defaultdict(float)
    for d,x in tr: mon[(d.year,d.month)]+=(risk*rr) if x else -risk
    posm=sum(1 for v in mon.values() if v>0)
    return dict(n=n,wr=w/n*100,ret=(eq-1)*100,mdd=mdd*100,calmar=(eq-1)*100/abs(mdd*100) if mdd<0 else 0,
                yp=yp,yt=yt_all,pos_pct=posm/len(mon)*100)
STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENS=[120,180,240,300,360]
for dst in (True,False):
    G=build(dst)
    name="SILJISH BILAN" if dst else "SILJISHSIZ"
    cache={}
    for rr in (1.0,1.5,2.0):
        res=[]
        for bs in STARTS:
            for L in LENS:
                be=bs+L
                if be>=24*60: continue
                if (bs,be) not in cache: cache[(bs,be)]=entries(G,bs,be)
                m=met(resolve(G,cache[(bs,be)],rr),rr)
                if m: res.append((bs,L,m))
        res.sort(key=lambda x:-x[2]['ret'])
        print(f"\n{'='*104}\n  {name} | RR 1:{rr} | TOP daromad bo'yicha\n{'='*104}")
        print(f"  {'Oyna':<13}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Daromad%':>11}{'MaxDD%':>9}{'Calmar':>8}{'Yil+':>8}{'Oy+%':>6}")
        for bs,L,m in res[:6]:
            lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
            print(f"  {lab:<13}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['ret']:>+10.0f}%{m['mdd']:>+8.1f}%{m['calmar']:>8.1f}{m['yp']:>4}/{m['yt']:<3}{m['pos_pct']:>5.0f}%")
        # eng yuqori Calmar
        res.sort(key=lambda x:-x[2]['calmar'])
        print(f"  -- eng yuqori Calmar:")
        for bs,L,m in res[:3]:
            lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
            print(f"  {lab:<13}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['ret']:>+10.0f}%{m['mdd']:>+8.1f}%{m['calmar']:>8.1f}{m['yp']:>4}/{m['yt']:<3}{m['pos_pct']:>5.0f}%")
print("\nDONE")
