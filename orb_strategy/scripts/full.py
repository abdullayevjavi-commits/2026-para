#!/usr/bin/env python3
"""
TO'LIQ tahlil: ko'p-kunlik ORB (savdo TP/SL'gacha ochiq), har kun yangi savdo.
- 30-daqiqalik skaner, uzunlik 2..6h, ikki rejim (DST / siljishsiz)
- Har savdoga $1000 (1:1) -> dollar metrikalari
- Eng yaxshi oyna har rejimda + oylik kesim + max minus/plus
"""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict

DATA="/projects/sandbox/EURUSD_M1_combined.csv"; PIP=0.0001; RISK=1000
HORIZON=30000  # oldinga max qidiruv (bar), savdo deyarli har doim shu ichida yopiladi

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
    for row in r:
        est=datetime.strptime(row[0],"%Y-%m-%d %H:%M")
        raw.append((est,float(row[2]),float(row[3])))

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
        if i==len(sdate) or sdate[i]!=sdate[s]:
            bounds[sdate[s]]=(s,i); s=i
    return mod,hi,lo,bounds

def run(G,bs,be):
    mod,hi,lo,bounds=G; tr=[]
    for day,(s,e) in bounds.items():
        dm=mod[s:e]; bm=(dm>=bs)&(dm<be)
        if bm.sum()<5: continue
        bh=hi[s:e][bm].max(); bl=lo[s:e][bm].min(); R=bh-bl
        if R<=0: continue
        pm=np.where(dm>=be)[0]
        if len(pm)<1: continue
        ph=hi[s:e][pm]; pl=lo[s:e][pm]
        up=ph>=bh; dn=pl<=bl
        iu=up.argmax() if up.any() else 10**9
        idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue
        if iu<idn: long=True; tp=bh+R; sl=bl; gi=s+pm[iu]
        else: long=False; tp=bl-R; sl=bh; gi=s+pm[idn]
        end=min(gi+HORIZON,len(hi))
        H=hi[gi:end]; L=lo[gi:end]
        if long: th=H>=tp; sh=L<=sl
        else: th=L<=tp; sh=H>=sl
        it=th.argmax() if th.any() else 10**9
        isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl,R/PIP))
    return sorted(tr,key=lambda x:x[0])

def met(tr):
    n=len(tr)
    if n<80: return None
    w=sum(1 for t in tr if t[1])
    netW=(w-(n-w))  # win-loss (savdo birligi)
    net_usd=netW*RISK
    eq=np.cumsum([RISK if t[1] else -RISK for t in tr]); eq=np.concatenate([[0],eq])
    mdd=(eq-np.maximum.accumulate(eq)).min()
    mru=(eq-np.minimum.accumulate(eq)).max()
    mon=defaultdict(int)
    for t in tr: mon[(t[0].year,t[0].month)]+= 1 if t[1] else -1
    months=len(mon); pos=sum(1 for v in mon.values() if v>0)
    yr={}
    for y in (2024,2025,2026):
        yt=[t for t in tr if t[0].year==y]
        if yt: yr[y]=(len(yt),sum(1 for t in yt if t[1])/len(yt)*100,(sum(1 if t[1] else -1 for t in yt))*RISK)
    return dict(n=n,wr=w/n*100,usd=net_usd,mdd=mdd,mru=mru,months=months,pos=pos,
                pos_pct=pos/months*100,yr=yr,allpos=all(v[2]>0 for v in yr.values()),
                worst=min(mon.values())*RISK)

STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENS=[120,150,180,210,240,300,360]
UZM=["","Yan","Fev","Mar","Apr","May","Iyn","Iyl","Avg","Sen","Okt","Noy","Dek"]

best={}
for dst in (True,False):
    G=build(dst); res=[]
    for bs in STARTS:
        for L in LENS:
            be=bs+L
            if be>=24*60: continue
            m=met(run(G,bs,be))
            if m: res.append((bs,L,m))
    res.sort(key=lambda x:-x[2]['usd'])
    name="DST (siljish bilan)" if dst else "SILJISHSIZ (doimiy GMT+5)"
    print("="*96)
    print(f"REJIM: {name} — eng foydali 10 oyna ($1000/savdo)")
    print("="*96)
    print(f"{'Oyna':<14}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Yakuniy$':>10}{'MaxMinus':>10}{'MaxPlus':>10}{'Oy+%':>7}{'3yil+':>6}")
    print("-"*96)
    for bs,L,m in res[:10]:
        lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
        print(f"{lab:<14}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['usd']:>+10,}{m['mdd']:>+10,}{m['mru']:>+10,}{m['pos_pct']:>6.0f}%{'HA' if m['allpos'] else 'yoq':>6}")
    # robust eng yaxshi (har 3 yil ijobiy)
    robust=[x for x in res if x[2]['allpos'] and x[2]['wr']>=52 and x[2]['pos_pct']>=58]
    pick=robust[0] if robust else res[0]
    best[dst]=(G,pick)
    print()

print("\n"+"#"*96)
print("#  PUL HISOBI: $100,000 prop, har savdoga $1,000 (1:1) — eng yaxshi (barqaror) oyna")
print("#"*96)
for dst in (True,False):
    G,(bs,L,m)=best[dst]
    tr=run(G,bs,bs+L)
    name="A — DST (siljish bilan)" if dst else "B — SILJISHSIZ"
    lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
    print("\n"+"="*70)
    print(f"  {name}  |  oyna {lab} ({L/60:.1f}h)")
    print("="*70)
    mon=defaultdict(lambda:[0,0])
    for day,win,_ in tr: mon[(day.year,day.month)][0 if win else 1]+=1
    for y in (2024,2025,2026):
        line=f"  {y}:"; yt=0
        for mm in range(1,13):
            if (y,mm) in mon:
                wn,ls=mon[(y,mm)]; net=(wn-ls)*RISK; yt+=net
                line+=f" {UZM[mm]}{net//1000:+d}"
        print(line+f"   | JAMI {yt:+,}$")
    print(f"  ---> Jami {m['n']} savdo, WR {m['wr']:.1f}%")
    print(f"  ---> YAKUNIY: {m['usd']:+,}$  (balans ${100000+m['usd']:,})")
    print(f"  ---> MAX MINUS (drawdown): -${-m['mdd']:,}")
    print(f"  ---> MAX PLUS  (run-up):   +${m['mru']:,}")
    print(f"  ---> yillik: " + " | ".join(f"{y}:{v[2]:+,}$ (WR{v[1]:.0f}%)" for y,v in m['yr'].items()))
