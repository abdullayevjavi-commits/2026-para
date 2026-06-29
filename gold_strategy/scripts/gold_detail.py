#!/usr/bin/env python3
"""XAUUSD eng yaxshi oynalar - yillik + risk darajalari + prop sizing."""
import csv, numpy as np
from datetime import datetime, timedelta, date
DATA="/projects/sandbox/XAUUSD_M1_ALL.csv"
ts=[];hi=[];lo=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r: ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
hi=np.array(hi); lo=np.array(lo)
dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
arr=[(dt+timedelta(hours=10)) for dt in dts]   # siljishsiz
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
def detail(nm,bs,be,rr):
    tr=run(bs,be,rr); n=len(tr); wr=sum(t[2] for t in tr)/n*100
    print("="*70); print(f"  {nm} | RR 1:{rr} | {n} savdo | WR {wr:.0f}%"); print("="*70)
    print(f"  {'Yil':<6}{'@0.5%':>9}{'@0.75%':>9}{'@1.0%':>9}")
    for y in range(2017,2027):
        yt=[t for t in tr if t[0].year==y]
        if not yt: continue
        out=f"  {y:<6}"
        for risk in (0.005,0.0075,0.01):
            e=1.0
            for _,rm,_ in yt: e*=(1+risk*rm)
            out+=f"{(e-1)*100:>+8.0f}%"
        print(out)
    for risk in (0.005,0.0075,0.01):
        eq=1.0;peak=1.0;mdd=0.0
        for _,rm,_ in tr: eq*=(1+risk*rm);peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
        rec=[]
        for y in range(2022,2027):
            yt=[t for t in tr if t[0].year==y]
            if yt:
                e=1.0
                for _,rm,_ in yt: e*=(1+risk*rm)
                rec.append((e-1)*100)
        print(f"  @{risk*100:.2f}%: jami {(eq-1)*100:+.0f}% | MaxDD {mdd*100:.0f}% | recent median {np.median(rec):+.0f}%")
    print()
detail("NY: 16:30-18:30",990,1110,2.0)
detail("Asia-London: 04:00-09:00",240,540,1.5)
detail("Asia: 04:00-07:00",240,420,2.0)
