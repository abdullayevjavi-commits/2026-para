#!/usr/bin/env python3
"""XAUUSD Asia oynalari: RR 1:1 vs 1.5 vs 2.0 taqqoslash (intraday, 1% risk)."""
import csv, numpy as np
from datetime import datetime, timedelta
DATA="/projects/sandbox/XAUUSD_M1_ALL.csv"
ts=[];hi=[];lo=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r: ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
hi=np.array(hi); lo=np.array(lo)
dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
arr=[(dt+timedelta(hours=10)) for dt in dts]
order=sorted(range(len(arr)),key=lambda i:arr[i])
mod=np.array([arr[i].hour*60+arr[i].minute for i in order]); H=hi[order]; L=lo[order]
sd=[arr[i].date() for i in order]; b={}; s=0
for i in range(1,len(sd)+1):
    if i==len(sd) or sd[i]!=sd[s]: b[sd[s]]=(s,i); s=i
def run(bs,be,rr):
    tr=[]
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
        tr.append((day,rm,1 if it<isl else 0))
    return sorted(tr,key=lambda x:x[0])
def stats(tr,risk=0.01):
    n=len(tr); wr=sum(t[2] for t in tr)/n*100
    eq=1.0;peak=1.0;mdd=0.0
    for _,rm,_ in tr: eq*=(1+risk*rm);peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    yrr={}
    for y in range(2017,2027):
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,rm,_ in yt: e*=(1+risk*rm)
            yrr[y]=(e-1)*100
    rec=[yrr[y] for y in (2023,2024,2025,2026) if y in yrr]
    return wr,(eq-1)*100,mdd*100,np.median(rec),yrr
WINS=[("04:00-09:00 (5h)",240,540),("04:00-07:00 (3h)",240,420),("03:30-07:30 (4h)",210,450)]
for nm,bs,be in WINS:
    print("="*72); print(f"  XAUUSD {nm} | intraday 1% | RR taqqoslash"); print("="*72)
    for rr in (1.0,1.5,2.0):
        wr,ret,mdd,rm,yrr=stats(run(bs,be,rr))
        print(f"  RR 1:{rr} -> WR {wr:>4.0f}% | jami {ret:>+6.0f}% | MaxDD {mdd:>4.0f}% | recent median {rm:>+4.0f}%")
    # RR 1:1 yillik batafsil
    wr,ret,mdd,rm,yrr=stats(run(bs,be,1.0))
    print(f"  RR 1:1 yillik: "+" ".join(f"{y}:{v:+.0f}%" for y,v in yrr.items()))
    print()
