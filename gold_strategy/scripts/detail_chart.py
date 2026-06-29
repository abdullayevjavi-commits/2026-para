#!/usr/bin/env python3
"""3 ta eng yaxshi Asia oltin strategiyasi: 10y + Avg-Dek + grafik."""
import csv, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import datetime, timedelta, date
def load(path):
    ts=[];hi=[];lo=[]
    with open(path) as f:
        r=csv.reader(f); next(r)
        for row in r:
            if row[0]<"2017": continue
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
G=load("/projects/sandbox/XAUUSD_M1_ALL.csv")
STR=[("A: 06:00-09:00 RR1.5",360,540,1.5,"#1f77b4"),
     ("B: 08:30-10:30 RR2.0",510,630,2.0,"#d62728"),
     ("C: 05:30-07:30 RR1.25",330,450,1.25,"#2ca02c")]
RISK=0.01
fig,(ax1,ax2)=plt.subplots(2,1,figsize=(13,11))
print("="*86)
print("  3 STRATEGIYA | $10,000 | risk 1% | OLTIN Asia (NY YO'Q) | 2017-2026")
print("="*86)
yearly_data={}
for nm,bs,be,rr,col in STR:
    tr=run(G,bs,be,rr)
    # equity curve
    dts=[t[0] for t in tr]; eq=10000.0; curve=[]
    peak=eq; mdd=0
    for d,rm in tr:
        eq*=(1+RISK*rm); curve.append(eq); peak=max(peak,eq); mdd=min(mdd,(eq-peak)/peak)
    ax1.plot(dts,curve,label=nm,color=col,lw=1.3)
    # yearly
    yr={}
    for y in range(2017,2027):
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,rm in yt: e*=(1+RISK*rm)
            yr[y]=(e-1)*100
    yearly_data[nm]=yr
    # aug-dec
    ad=[]
    for Y in range(2017,2026):
        sub=[t for t in tr if date(Y,8,1)<=t[0]<=date(Y,12,31)]
        e=10000.0
        for _,rm in sub: e*=(1+RISK*rm)
        ad.append(e-10000)
    print(f"\n{nm} | {len(tr)} savdo | yakuniy ${curve[-1]:,.0f} | MaxDD {mdd*100:.0f}%")
    print(f"  Yillik: "+" ".join(f"{y}:{v:+.0f}%" for y,v in yr.items()))
    print(f"  Avg-Dek profit ($10k): "+" ".join(f"{2017+i}:{p:+.0f}$" for i,p in enumerate(ad))+f" | o'rt {np.mean(ad):+.0f}$")
ax1.set_title("Balans o'sishi ($10,000 dan, risk 1%, log) - Oltin Asia strategiyalari",fontsize=12)
ax1.set_yscale("log"); ax1.legend(loc="upper left"); ax1.grid(True,alpha=0.3); ax1.set_ylabel("Balans ($)")
# yillik bar chart
import numpy as np
yrs=list(range(2017,2027)); x=np.arange(len(yrs)); w=0.27
for i,(nm,bs,be,rr,col) in enumerate(STR):
    vals=[yearly_data[nm].get(y,0) for y in yrs]
    ax2.bar(x+(i-1)*w,vals,w,label=nm,color=col)
ax2.set_xticks(x); ax2.set_xticklabels(yrs); ax2.axhline(0,color="k",lw=0.8)
ax2.set_title("Yillik daromad % (risk 1%)",fontsize=12); ax2.legend(); ax2.grid(True,alpha=0.3); ax2.set_ylabel("%")
plt.tight_layout()
plt.savefig("/projects/sandbox/gold_strategies_chart.png",dpi=110)
print("\nGrafik saqlandi: gold_strategies_chart.png")
