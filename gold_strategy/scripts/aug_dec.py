#!/usr/bin/env python3
"""$10k prop, Avgust 1 - Dekabr 31, har strategiya, yillar 2021-2025."""
import csv, numpy as np
from datetime import datetime, timedelta, date
def load(path):
    ts=[];hi=[];lo=[]
    with open(path) as f:
        r=csv.reader(f); next(r)
        for row in r:
            if row[0]<"2021": continue
            ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
    hi=np.array(hi); lo=np.array(lo)
    dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
    arr=[(dt+timedelta(hours=10)) for dt in dts]
    order=sorted(range(len(arr)),key=lambda i:arr[i])
    mod=np.array([arr[i].hour*60+arr[i].minute for i in order]); H=hi[order]; L=lo[order]
    sd=[arr[i].date() for i in order]; b={}; s=0
    for i in range(1,len(sd)+1):
        if i==len(sd) or sd[i]!=sd[s]: b[sd[s]]=(s,i); s=i
    return mod,H,L,b
def run(G,bs,be,rr):
    mod,H,L,b=G; tr=[]
    for day,(s,e) in b.items():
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
def augdec(tr,risk,Y):
    sub=[t for t in tr if date(Y,8,1)<=t[0]<=date(Y,12,31)]
    eq=10000.0;peak=eq;mdd=0.0
    for _,rm in sub:
        eq*=(1+risk*rm);peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    return eq-10000, mdd*100
GOLD=load("/projects/sandbox/XAUUSD_M1_ALL.csv")
EUR=load("/projects/sandbox/EURUSD_M1_ALL.csv")
STRATS=[("#1 Oltin 03:30-07:30 RR1:1",GOLD,210,450,1.0),
        ("#2 Oltin 04:00-09:00 RR1.5",GOLD,240,540,1.5),
        ("#3 EUR/USD 16:00-18:30 RR1.5",EUR,960,1110,1.5)]
for risk in (0.01,0.005):
    print("="*82)
    print(f"  $10,000 PROP | AVGUST 1 -> DEKABR 31 | risk {risk*100:.1f}% | profit ($)")
    print("="*82)
    print(f"  {'Strategiya':<30}{'2021':>9}{'2022':>9}{'2023':>9}{'2024':>9}{'2025':>9}{'O‘rtacha':>10}")
    for nm,G,bs,be,rr in STRATS:
        tr=run(G,bs,be,rr)
        profs=[]
        line=f"  {nm:<30}"
        for Y in range(2021,2026):
            p,_=augdec(tr,risk,Y); profs.append(p)
            line+=f"{p:>+8.0f}$"
        line+=f"{np.mean(profs):>+9.0f}$"
        print(line)
    print()
