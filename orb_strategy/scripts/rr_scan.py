#!/usr/bin/env python3
"""RR=1.0/1.5/2.0 sinovi. SL=R (qutining qarshi tomoni), TP=RR*R.
Barcha kriteriyalar: ko'p-kunlik, ikki rejim, 1% risk, har yil ijobiy, >=3h."""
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
def met(tr,rr):
    n=len(tr)
    if n<150: return None
    w=sum(1 for _,x in tr if x)
    eq=1.0; peak=1.0; mdd=0.0; mineq=1.0
    for _,x in tr:
        eq*=(1+0.01*rr) if x else 0.99
        peak=max(peak,eq); mdd=min(mdd,(eq-peak)/peak); mineq=min(mineq,eq)
    yr={}
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,x in yt: e*=(1+0.01*rr) if x else 0.99
            yr[y]=e-1
    mon=defaultdict(float); 
    for d,x in tr: mon[(d.year,d.month)]+= (0.01*rr) if x else -0.01
    posm=sum(1 for v in mon.values() if v>0)
    return dict(n=n,wr=w/n*100,ret=(eq-1)*100,mdd=mdd*100,mineq=mineq*START,
                allpos=all(v>0 for v in yr.values()),pos_pct=posm/len(mon)*100)
STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENS=[180,210,240,300,360]  # >=3 soat
for dst in (True,False):
    G=build(dst)
    name="SILJISH BILAN" if dst else "SILJISHSIZ"
    print("\n"+"#"*92); print(f"#  REJIM: {name}"); print("#"*92)
    for rr in (1.0,1.5,2.0):
        res=[]
        for bs in STARTS:
            for L in LENS:
                be=bs+L
                if be>=24*60: continue
                m=met(run(G,bs,be,rr),rr)
                if m: res.append((bs,L,m))
        # filtr: har yil ijobiy, WR break-even+ , floor saqlovchi
        bemin={1.0:50,1.5:40,2.0:33.3}[rr]
        ok=[x for x in res if x[2]['allpos'] and x[2]['wr']>=bemin+2]
        ok.sort(key=lambda x:-x[2]['ret'])
        print(f"\n  === RR 1:{rr} (break-even WR {bemin}%) — top 6 (har yil ijobiy) ===")
        print(f"  {'Oyna':<13}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Daromad%':>10}{'MaxDD%':>9}{'EngPast$':>10}{'Oy+%':>6}")
        for bs,L,m in (ok[:6] if ok else sorted(res,key=lambda x:-x[2]['ret'])[:6]):
            lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
            print(f"  {lab:<13}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['ret']:>+9.0f}%{m['mdd']:>+8.1f}%{m['mineq']:>10,.0f}{m['pos_pct']:>5.0f}%")
print("\nDONE")
