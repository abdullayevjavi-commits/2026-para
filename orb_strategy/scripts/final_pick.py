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
def yr_ret(tr,rr,risk):
    out={}
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,x in yt: e*=(1+risk*rr) if x else (1-risk)
            out[y]=(e-1)*100
    return out
def full(tr,rr,risk):
    eq=START;peak=START;mdd=0.0
    for _,x in tr:
        eq*=(1+risk*rr) if x else (1-risk)
        peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    return eq,mdd*100
def opt_risk(tr,rr,target=-7.5):
    best=0.001
    for ri in range(1,21):
        r=ri/1000; _,m=full(tr,rr,r)
        if m>=target: best=r
    return best
def show(name,G,bs,be,rr):
    tr=run(G,bs,be,rr); n=len(tr); w=sum(1 for _,x in tr if x)
    mon=defaultdict(float)
    for d,x in tr: mon[(d.year,d.month)]+=(0.01*rr) if x else -0.01
    posm=sum(1 for v in mon.values() if v>0)
    print("="*78); print(f"  {name}  | RR 1:{rr}"); print("="*78)
    print(f"  WR {w/n*100:.1f}% | {n} savdo | oy ijobiy {posm}/{len(mon)} ({posm/len(mon)*100:.0f}%)")
    r1=yr_ret(tr,rr,0.01)
    print("  Yillik @1%: " + "  ".join(f"{y}:{v:+.0f}%" for y,v in r1.items()))
    e1,m1=full(tr,rr,0.01); print(f"  @1%:  ${e1:,.0f} ({(e1/START-1)*100:+.0f}%), MaxDD {m1:.1f}%")
    ro=opt_risk(tr,rr); eo,mo=full(tr,rr,ro); rro=yr_ret(tr,rr,ro)
    print(f"  >>> OPTIMAL RISK {ro*100:.1f}% (prop ~-7.5% DD): ${eo:,.0f} ({(eo/START-1)*100:+.0f}%), MaxDD {mo:.1f}%")
    print("      Yillik @"+f"{ro*100:.1f}%: " + "  ".join(f"{y}:{v:+.1f}%" for y,v in rro.items()))
    print()
A=build(True); B=build(False)
show("NOMZOD 1: SILJISHSIZ 16:30-18:30 (eng kuchli/Calmar)",B,990,1110,1.5)
show("NOMZOD 2: SILJISH BILAN 11:00-14:00 (har yil eng barqaror)",A,660,840,1.0)
