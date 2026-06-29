#!/usr/bin/env python3
"""EUR + Oltin: faqat Asia/London (NY YO'Q), intraday, top profit (2017-2026)."""
import csv, numpy as np
from datetime import datetime, timedelta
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
def met(tr,risk=0.01):
    n=len(tr)
    if n<1000: return None
    eq=1.0;peak=1.0;mdd=0.0
    for _,rm in tr: eq*=(1+risk*rm);peak=max(peak,eq);mdd=min(mdd,(eq-peak)/peak)
    yrr={}
    for y in range(2017,2027):
        yt=[t for t in tr if t[0].year==y]
        if yt:
            e=1.0
            for _,rm in yt: e*=(1+risk*rm)
            yrr[y]=(e-1)*100
    rec=[yrr[y] for y in (2022,2023,2024,2025,2026) if y in yrr]
    return dict(ret=(eq-1)*100,mdd=mdd*100,recmed=np.median(rec),y26=yrr.get(2026,0),
                yp=sum(1 for v in yrr.values() if v>0),ya=len(yrr))
# Asia/London: start 03:00-13:00, end <= 16:00 (NY 18:30 dan oldin)
STARTS=[h*60+m for h in range(3,14) for m in (0,30)]
LENS=[120,180,240,300,360]
RRS=[1.0,1.25,1.5,2.0]
for label,path in [("OLTIN","/projects/sandbox/XAUUSD_M1_ALL.csv"),("EUR/USD","/projects/sandbox/EURUSD_M1_ALL.csv")]:
    G=load(path); rows=[]
    for rr in RRS:
        for bs in STARTS:
            for L in LENS:
                be=bs+L
                if be>960: continue   # 16:00 dan oshmasin (NY news yo'q)
                m=met(run(G,bs,be,rr))
                if m and m['y26']>0: rows.append((rr,bs,L,m))
    rows.sort(key=lambda x:-x[3]['ret'])
    print(f"\n{'='*96}\n  {label} | Asia/London (NY YO'Q) | intraday 1% | TOP profit (2017-2026), 2026 musbat\n{'='*96}")
    print(f"  {'RR':>5}{'Oyna':>14}{'Uzn':>5}{'10y jami':>10}{'MaxDD':>8}{'RecMed':>8}{'2026':>7}{'Yil+':>7}")
    for rr,bs,L,m in rows[:8]:
        lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
        print(f"  {rr:>5}{lab:>14}{L/60:>4.1f}h{m['ret']:>+9.0f}%{m['mdd']:>+7.0f}%{m['recmed']:>+7.0f}%{m['y26']:>+6.0f}%{m['yp']:>3}/{m['ya']:<2}")
print("\nDONE")
