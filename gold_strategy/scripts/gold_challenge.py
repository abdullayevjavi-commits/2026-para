#!/usr/bin/env python3
"""XAUUSD top configlar uchun challenge 13% (8%+5%) pass + Avgust start."""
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
        tr.append((day,rm))
    return sorted(tr,key=lambda x:x[0])
def challenge(tr,risk,target,fail=-0.10):
    days=[t[0] for t in tr]; rms=[t[1] for t in tr]; n=len(tr); npa=0;nf=0;dl=[]
    for i in range(n):
        eq=1.0;j=i
        while j<n:
            eq*=(1+risk*rms[j])
            if eq>=1+target: npa+=1; dl.append((days[j]-days[i]).days); break
            if eq<=1+fail: nf+=1; break
            j+=1
        else: break
    tot=npa+nf
    return (npa/tot*100 if tot else 0),(int(np.median(dl)) if dl else 0)
def aug_start(tr,risk):
    """Avgust 1 dan boshlab, 13% (kumulyativ) ga necha kunda yetadi (oxirgi yillar)."""
    res=[]
    for Y in range(2020,2026):
        st=datetime(Y,8,1).date(); sub=[t for t in tr if t[0]>=st]
        eq=1.0
        for d,rm in sub:
            eq*=(1+risk*rm)
            if eq>=1.13: res.append((d-st).days); break
    return res
CFG=[("Asia 04:00-09:00 (5h)",240,540,1.5),
     ("Asia 03:30-07:30 (4h)",210,450,1.25),
     ("Asia 04:00-07:00 (3h)",240,420,1.75)]
for nm,bs,be,rr in CFG:
    tr=run(bs,be,rr)
    print("="*72); print(f"  {nm} | RR 1:{rr} | {len(tr)} savdo"); print("="*72)
    for risk in (0.0075,0.01):
        p8,d8=challenge(tr,risk,0.08); p5,d5=challenge(tr,risk,0.05); p13,d13=challenge(tr,risk,0.13)
        print(f"  risk {risk*100:.2f}%: Step1(+8%) {p8:.0f}% ~{d8}kun | Step2(+5%) {p5:.0f}% ~{d5}kun | jami13% ~{d13}kun")
    ar=aug_start(tr,0.01)
    print(f"  AVGUSTdan boshlab 13% ga yetish (2020-2025): {[f'{d}kun' for d in ar]}  median {int(np.median(ar)) if ar else 0} kun")
    print()
