#!/usr/bin/env python3
"""
TO'LIQ TAHLIL 2020-2026 (~6.5 yil).
- Ko'p-kunlik ORB, 1:1, faqat buzilgan tomon
- EST(UTC-5) -> GMT+5 = +10h; DST rejimida yozda sessiya +1h
- PROP: 1% risk (compounding), MAX DD < 10%, har yil ijobiy
- 30-daqiqalik skaner, uzunlik 2-6h, ikki rejim
"""
import csv, glob, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict

PIP=0.0001; HORIZON=30000; RP=0.01; START=100000
YEARS=list(range(2020,2027))

FILES=(glob.glob("/projects/sandbox/2020-eurusd/*.csv")+glob.glob("/projects/sandbox/2021-eurusd/*.csv")
      +glob.glob("/projects/sandbox/2022-eurusd/*.csv")+glob.glob("/projects/sandbox/2023-eurusd/*.csv")
      +glob.glob("/projects/sandbox/paraaa/*.csv")+glob.glob("/projects/sandbox/para-2025/*.csv")
      +glob.glob("/projects/sandbox/2026-para/*.csv")+glob.glob("/projects/sandbox/paralar/*.csv"))

def last_sunday(y,m):
    d=date(y,m,28)
    while d.month==m: d+=timedelta(days=1)
    d-=timedelta(days=1)
    while d.weekday()!=6: d-=timedelta(days=1)
    return d
def is_eu_dst(d): return last_sunday(d.year,3)<=d<last_sunday(d.year,10)

# o'qish + dedup
seen={}
for fp in FILES:
    with open(fp) as f:
        for row in csv.reader(f):
            if len(row)<6: continue
            ts=row[1]
            seen[ts]=(float(row[3]),float(row[4]))  # high, low (idx 3,4 in MS format)
# MS format: SYM,TS,OPEN,HIGH,LOW,CLOSE,VOL -> high=row[3], low=row[4]
raw=[]
for ts in sorted(seen):
    est=datetime.strptime(ts,"%Y%m%d%H%M"); h,l=seen[ts]
    raw.append((est,h,l))
print(f"Birlashgan: {len(raw):,} bar | {raw[0][0]} ... {raw[-1][0]}")

# combined fayl yozish
with open("/projects/sandbox/EURUSD_M1_combined_2020-2026.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["datetime","high","low"])
    for est,h,l in raw: w.writerow([est.strftime("%Y-%m-%d %H:%M"),h,l])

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

def run(G,bs,be):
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
        if iu<idn: long=True;tp=bh+R;sl=bl;gi=s+pm[iu]
        else: long=False;tp=bl-R;sl=bh;gi=s+pm[idn]
        end=min(gi+HORIZON,len(hi)); H=hi[gi:end]; L=lo[gi:end]
        if long: th=H>=tp; sh=L<=sl
        else: th=L<=tp; sh=H>=sl
        it=th.argmax() if th.any() else 10**9; isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue
        tr.append((day,it<isl))
    return sorted(tr,key=lambda x:x[0])

def met(tr):
    n=len(tr)
    if n<120: return None
    w=sum(1 for _,x in tr if x)
    eq=1.0; peak=1.0; maxdd=0.0; trough=1.0; maxru=0.0
    for _,x in tr:
        eq*=(1+RP) if x else (1-RP)
        peak=max(peak,eq); maxdd=min(maxdd,(eq-peak)/peak)
        trough=min(trough,eq); maxru=max(maxru,(eq-trough)/trough)
    yr={}
    for y in YEARS:
        yt=[t for t in tr if t[0].year==y]
        if yt: yr[y]=(sum(1 for t in yt if t[1])-(len(yt)-sum(1 for t in yt if t[1])))
    mon=defaultdict(int)
    for d,x in tr: mon[(d.year,d.month)]+= 1 if x else -1
    posm=sum(1 for v in mon.values() if v>0)
    return dict(n=n,wr=w/n*100,ret=(eq-1)*100,maxdd=maxdd*100,maxru=maxru*100,
                allpos=all(v>0 for v in yr.values()),pos_pct=posm/len(mon)*100,yr=yr)

STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENS=[120,150,180,210,240,300,360]
results={}
for dst in (True,False):
    G=build(dst); res=[]
    for bs in STARTS:
        for L in LENS:
            be=bs+L
            if be>=24*60: continue
            m=met(run(G,bs,be))
            if m: res.append((bs,L,m))
    results[dst]=(G,res)
    ok=[x for x in res if x[2]['maxdd']>-10.0 and x[2]['allpos'] and x[2]['wr']>=52]
    ok.sort(key=lambda x:-x[2]['ret'])
    name="DST (SILJISH BILAN)" if dst else "SILJISHSIZ (doimiy GMT+5)"
    print("\n"+"="*98)
    print(f"REJIM: {name} — PROP mos (MaxDD<10%, har 7 yil+, WR>=52, 1% risk)")
    print("="*98)
    print(f"{'Oyna':<13}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Daromad%':>10}{'MaxDD%':>9}{'Oy+%':>7}")
    print("-"*98)
    if not ok:
        print("  (10% DD + har yil+ ga sig'adigan oyna yo'q. Eng kichik DD bilan, har yil+ lar:)")
        cand=[x for x in res if x[2]['allpos'] and x[2]['wr']>=52]
        cand.sort(key=lambda x:x[2]['maxdd'],reverse=True)
        ok=cand[:8] if cand else sorted(res,key=lambda x:x[2]['maxdd'],reverse=True)[:8]
    for bs,L,m in ok[:12]:
        lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
        print(f"{lab:<13}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['ret']:>+9.1f}%{m['maxdd']:>+8.1f}%{m['pos_pct']:>6.0f}%")
print("\nDONE")
