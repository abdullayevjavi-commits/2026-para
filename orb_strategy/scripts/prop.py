#!/usr/bin/env python3
"""
PROP qoidasi: har savdo 1% risk (1:1), MAX DRAWDOWN < 10% (aks holda yonadi).
Compounding model: har savdo equity *(1.01 yutuq / 0.99 yutqaziq).
Faqat <10% drawdown + har 3 yil ijobiy oynalarni topamiz.
"""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict
DATA="/projects/sandbox/EURUSD_M1_combined.csv"; PIP=0.0001; HORIZON=30000; RISKPCT=0.01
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
def met(tr):
    n=len(tr)
    if n<80: return None
    w=sum(1 for _,x in tr if x)
    eq=1.0; peak=1.0; maxdd=0.0
    for _,x in tr:
        eq*=(1+RISKPCT) if x else (1-RISKPCT)
        peak=max(peak,eq); maxdd=min(maxdd,(eq-peak)/peak)
    yr={}
    for y in (2024,2025,2026):
        yt=[t for t in tr if t[0].year==y]
        if yt: yr[y]=(sum(1 for t in yt if t[1])-(len(yt)-sum(1 for t in yt if t[1])))
    mon=defaultdict(int)
    for d,x in tr: mon[(d.year,d.month)]+= 1 if x else -1
    posm=sum(1 for v in mon.values() if v>0)
    return dict(n=n,wr=w/n*100,ret=(eq-1)*100,maxdd=maxdd*100,
                allpos=all(v>0 for v in yr.values()),pos_pct=posm/len(mon)*100,
                final=eq*100000)
STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENS=[120,150,180,210,240,300,360]
for dst in (False,True):
    G=build(dst); res=[]
    for bs in STARTS:
        for L in LENS:
            be=bs+L
            if be>=24*60: continue
            m=met(run(G,bs,be))
            if m: res.append((bs,L,m))
    # PROP filtri: drawdown < 10%, har 3 yil ijobiy
    ok=[x for x in res if x[2]['maxdd']>-10.0 and x[2]['allpos'] and x[2]['wr']>=52]
    ok.sort(key=lambda x:-x[2]['ret'])
    name="SILJISHSIZ (GMT+5)" if not dst else "DST (siljish bilan)"
    print("="*94)
    print(f"REJIM: {name} — PROP mos (MaxDD<10%, har 3 yil+, 1% risk)")
    print("="*94)
    print(f"{'Oyna':<13}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Daromad%':>10}{'MaxDD%':>9}{'Balans$':>11}{'Oy+%':>7}")
    print("-"*94)
    if not ok:
        print("  (Hech bir oyna 10% drawdownga sig'madi — eng kichik DD lilar:)")
        res.sort(key=lambda x:x[2]['maxdd'],reverse=True)
        ok=res[:8]
    for bs,L,m in ok[:12]:
        lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
        print(f"{lab:<13}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['ret']:>+9.1f}%{m['maxdd']:>+8.1f}%{m['final']:>11,.0f}{m['pos_pct']:>6.0f}%")
    print()
