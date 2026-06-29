#!/usr/bin/env python3
"""NORMAL va AGRESSIV config uchun yakuniy hisobot (26 yil)."""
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
ts=[];hi=[];lo=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r: ts.append(row[0]); hi.append(float(row[1])); lo.append(float(row[2]))
hi=np.array(hi); lo=np.array(lo)
dts=[datetime.strptime(t,"%Y%m%d%H%M") for t in ts]
def build(dst):
    arr=[]
    for dt in dts:
        g=dt+timedelta(hours=10)
        if dst and is_eu_dst(g.date()): g+=timedelta(hours=1)
        arr.append((g,g.hour*60+g.minute,g.date()))
    order=sorted(range(len(arr)),key=lambda i:arr[i][0])
    mod=np.array([arr[i][1] for i in order]); H=hi[order]; L=lo[order]
    sdate=[arr[i][2] for i in order]; bounds={}; s=0
    for i in range(1,len(sdate)+1):
        if i==len(sdate) or sdate[i]!=sdate[s]: bounds[sdate[s]]=(s,i); s=i
    return mod,H,L,bounds
def run(G,bs,be,rr):
    mod,H,L,bounds=G; tr=[]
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
        if iu<idn: long=True;tp=bh+rr*R;sl=bl;gi=s+pm[iu]
        else: long=False;tp=bl-rr*R;sl=bh;gi=s+pm[idn]
        end=min(gi+HORIZON,len(H)); h=H[gi:end]; l=L[gi:end]
        if long: th=h>=tp; sh=l<=sl
        else: th=l<=tp; sh=h>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl))
    return sorted(tr,key=lambda x:x[0])
def curve(tr,rr,risk):
    eq=1.0;peak=1.0;mdd=0.0
    for _,x in tr:
        eq*=(1+risk*rr) if x else (1-risk)
        peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    return (eq-1)*100, mdd*100
def opt_risk(tr,rr,target):
    best=0.001
    for ri in range(1,30):
        r=ri/1000; _,m=curve(tr,rr,r)
        if m>=target: best=r
    return best
def challenge(tr,rr,risk,target=0.08,fail=-0.10):
    wins=[t[1] for t in tr]; days=[t[0] for t in tr]; n=len(tr)
    np_=0;nf=0;dl=[]
    for i in range(n):
        eq=1.0;j=i
        while j<n:
            eq*=(1+risk*rr) if wins[j] else (1-risk)
            if eq>=1+target: np_+=1; dl.append((days[j]-days[i]).days); break
            if eq<=1+fail: nf+=1; break
            j+=1
        else: break
    tot=np_+nf
    return (np_/tot*100 if tot else 0), (int(np.median(dl)) if dl else 0)
def report(title,G,bs,be,rr,target_dd):
    tr=run(G,bs,be,rr); n=len(tr); w=sum(1 for _,x in tr if x)
    risk=opt_risk(tr,rr,target_dd); ret,mdd=curve(tr,rr,risk)
    yrs={}
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,x in yt: e*=(1+risk*rr) if x else (1-risk)
            yrs[y]=(e-1)*100
    yp=sum(1 for v in yrs.values() if v>0)
    mon=defaultdict(float)
    for d,x in tr: mon[(d.year,d.month)]+=(risk*rr) if x else -risk
    posm=sum(1 for v in mon.values() if v>0)
    # geometrik o'rtacha yillik
    nyears=len(yrs); cagr=((1+ret/100)**(1/nyears)-1)*100
    p8,d8=challenge(tr,rr,risk)
    print("="*84)
    print(f"  {title}")
    print("="*84)
    print(f"  Oyna {bs//60:02d}:{bs%60:02d}-{be//60:02d}:{be%60:02d} | RR 1:{rr} | RISK {risk*100:.2f}% | {n} savdo | WR {w/n*100:.1f}%")
    print(f"  26 yil: jami {ret:+,.0f}% | MaxDD {mdd:.1f}% | CAGR (yillik) ~{cagr:.1f}% | yil ijobiy {yp}/{len(yrs)} | oy+ {posm/len(mon)*100:.0f}%")
    print(f"  Challenge +8%: {p8:.0f}% pass, median {d8} kun")
    # oxirgi 10 yil
    print("  Oxirgi 10 yil daromad (chosen risk):")
    line="    "
    for y in range(2017,2027):
        if y in yrs: line+=f"{y}:{yrs[y]:+.0f}%  "
    print(line)
    # eng yomon yillar
    worst=sorted(yrs.items(),key=lambda x:x[1])[:4]
    print("  Eng yomon 4 yil: "+", ".join(f"{y}:{v:+.0f}%" for y,v in worst))
    print()
def L_(be,bs): return f"{be//60:02d}:{be%60:02d}"
B=build(False)
report("NORMAL — barqaror, prop-xavfsiz (MaxDD ~-8%)", B, 690,810, 1.5, -8.0)
report("AGRESSIV — maksimal o'sish (MaxDD ~-18%)", B, 930,1110, 2.0, -18.0)
report("AGRESSIV-prop (MaxDD ~-9%)", B, 930,1110, 2.0, -9.0)
