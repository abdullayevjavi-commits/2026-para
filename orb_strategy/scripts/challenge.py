#!/usr/bin/env python3
"""
PROP CHALLENGE simulyatori.
Faza-1: +8% target, -10% fail. Faza-2: +5% target, -10% fail.
Har strategiya+RR+risk uchun: 6.5 yil ichida har nuqtadan boshlab pass% va necha kun.
"""
import csv, numpy as np
from datetime import datetime, timedelta, date
DATA="/projects/sandbox/EURUSD_M1_combined_2020-2026.csv"; HORIZON=40000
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
def challenge(tr,rr,risk,target,fail=-0.10):
    """Har start nuqtadan: +target yoki fail. pass%, median kun."""
    days=[t[0] for t in tr]; wins=[t[1] for t in tr]; n=len(tr)
    npass=0; nfail=0; ninc=0; daylist=[]
    up=1+target; dn=1+fail
    for i in range(n):
        eq=1.0; j=i
        while j<n:
            eq*= (1+risk*rr) if wins[j] else (1-risk)
            if eq>=up:
                npass+=1; daylist.append((days[j]-days[i]).days); break
            if eq<=dn:
                nfail+=1; break
            j+=1
        else:
            ninc+=1
    tot=npass+nfail
    pr=npass/tot*100 if tot else 0
    med=int(np.median(daylist)) if daylist else 0
    p90=int(np.percentile(daylist,90)) if daylist else 0
    return pr,med,p90,npass,nfail,ninc
def total_ret(tr,rr,risk):
    eq=1.0;peak=1.0;mdd=0
    for _,x in tr:
        eq*=(1+risk*rr) if x else (1-risk)
        peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    return (eq-1)*100,mdd*100
A=build(True); B=build(False)
CANDS=[
 ("SILJISH 11:00-14:00",A,660,840,1.0),
 ("SILJISHSIZ 16:30-18:30",B,990,1110,1.5),
 ("SILJISHSIZ 14:30-18:30",B,870,1110,2.0),
]
for nm,G,bs,be,rr in CANDS:
    tr=run(G,bs,be,rr)
    print("="*98)
    print(f"  {nm} | RR 1:{rr} | {len(tr)} savdo")
    print("="*98)
    print(f"  {'Risk':>6}{'Faza1 +8% pass%':>17}{'med kun':>9}{'90% kun':>9}{'Faza2 +5% pass%':>17}{'med kun':>9}{'6.5y total':>12}{'MaxDD':>8}")
    for risk in (0.005,0.0075,0.01,0.015,0.02,0.025):
        p1,m1,q1,_,_,_=challenge(tr,rr,risk,0.08)
        p2,m2,_,_,_,_=challenge(tr,rr,risk,0.05)
        tot,mdd=total_ret(tr,rr,risk)
        print(f"  {risk*100:>5.2f}%{p1:>16.0f}%{m1:>9}{q1:>9}{p2:>16.0f}%{m2:>9}{tot:>+11.0f}%{mdd:>+8.0f}%")
    print()
