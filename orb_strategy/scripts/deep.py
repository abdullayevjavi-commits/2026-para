#!/usr/bin/env python3
"""
Chuqur ORB skaner (EUR/USD M1, 1:1 RR).
- 30-daqiqalik aniqlik: start 00:00..21:00, length 2.0..6.0h
- Ikki rejim: DST-tuzatilgan / doimiy GMT+5
- Metrikalar: WR, net(spread), profit factor, max drawdown, oylik/yillik barqarorlik
Ma'lumot EST(UTC-5) -> GMT+5 = +10h. Yozda (Yevropa DST) sessiya +1h.
"""
import csv, numpy as np
from datetime import datetime, timedelta, date
from collections import defaultdict

DATA="/projects/sandbox/EURUSD_M1_combined.csv"
PIP=0.0001
SPREAD=1.0

def last_sunday(y,m):
    d=date(y,m,28)
    while d.month==m: d+=timedelta(days=1)
    d-=timedelta(days=1)
    while d.weekday()!=6: d-=timedelta(days=1)
    return d
def is_eu_dst(d):
    return last_sunday(d.year,3)<=d<last_sunday(d.year,10)

raw=[]
with open(DATA) as f:
    r=csv.reader(f); next(r)
    for row in r:
        est=datetime.strptime(row[0],"%Y-%m-%d %H:%M")
        raw.append((est,float(row[2]),float(row[3]),float(row[4])))  # est, high, low, close

def build(dst):
    days=defaultdict(lambda:([],[],[],[]))  # mod, hi, lo, close
    for est,h,l,c in raw:
        g=est+timedelta(hours=10)
        if dst and is_eu_dst(g.date()): g=g+timedelta(hours=1)
        mod=g.hour*60+g.minute
        d=days[g.date()]
        d[0].append(mod); d[1].append(h); d[2].append(l); d[3].append(c)
    out={}
    for k,(m,h,l,c) in days.items():
        out[k]=(np.array(m),np.array(h),np.array(l),np.array(c))
    return out

def run(days,bs,be):
    """bs,be daqiqada. Har savdo: (day, win(bool), R_pips)."""
    trades=[]
    for day,(mod,hi,lo,cl) in days.items():
        bm=(mod>=bs)&(mod<be)
        if bm.sum()<5: continue
        bh=hi[bm].max(); bl=lo[bm].min(); R=bh-bl
        if R<=0: continue
        am=mod>=be
        if am.sum()<2: continue
        ha=hi[am]; la=lo[am]
        up=ha>=bh; dn=la<=bl
        iu=up.argmax() if up.any() else 10**9
        idn=dn.argmax() if dn.any() else 10**9
        if iu==idn: continue            # ambiguous
        if iu<idn: long=True; tp=bh+R; sl=bl; k=iu
        else: long=False; tp=bl-R; sl=bh; k=idn
        hw=ha[k:]; lw=la[k:]
        if long: th=hw>=tp; sh=lw<=sl
        else: th=lw<=tp; sh=hw>=sl
        it=th.argmax() if th.any() else 10**9
        isl=sh.argmax() if sh.any() else 10**9
        if it==10**9 and isl==10**9: continue   # timeout
        win = it<isl                              # teng bo'lsa loss
        trades.append((day,win,R/PIP))
    return trades

def metrics(tr):
    n=len(tr)
    if n<60: return None
    wins=[t for t in tr if t[1]]
    w=len(wins)
    net=sum((t[2] if t[1] else -t[2]) for t in tr)
    net_sp=sum((t[2]-SPREAD if t[1] else -t[2]-SPREAD) for t in tr)
    gw=sum(t[2] for t in tr if t[1]); gl=sum(t[2] for t in tr if not t[1])
    pf=gw/gl if gl>0 else 99
    # equity & drawdown (spread bilan), kun tartibida
    tr_sorted=sorted(tr,key=lambda x:x[0])
    eq=0; peak=0; mdd=0
    for t in tr_sorted:
        eq+= (t[2]-SPREAD) if t[1] else (-t[2]-SPREAD)
        peak=max(peak,eq); mdd=min(mdd,eq-peak)
    mon=defaultdict(float)
    for t in tr: mon[(t[0].year,t[0].month)]+= (t[2]-SPREAD) if t[1] else (-t[2]-SPREAD)
    months=len(mon); pos=sum(1 for v in mon.values() if v>0)
    yr={}
    for y in (2024,2025,2026):
        yt=[t for t in tr if t[0].year==y]
        if yt: yr[y]=(len(yt),sum(1 for t in yt if t[1])/len(yt)*100,
                      sum((t[2] if t[1] else -t[2]) for t in yt))
    return dict(n=n,wr=w/n*100,net=net,net_sp=net_sp,pf=pf,mdd=mdd,
                avgR=sum(t[2] for t in tr)/n,months=months,pos=pos,
                pos_pct=pos/months*100,worst=min(mon.values()),
                exp=net_sp/n,yr=yr,allyr_pos=all(v[2]>0 for v in yr.values()))

STARTS=[h*60+m for h in range(0,22) for m in (0,30)]
LENGTHS=[120,150,180,210,240,300,360]

for dst in (True,False):
    days=build(dst)
    res=[]
    for bs in STARTS:
        for L in LENGTHS:
            be=bs+L
            if be>=24*60: continue
            m=metrics(run(days,bs,be))
            if m: res.append((bs,L,m))
    res.sort(key=lambda x:-x[2]['net_sp'])
    name="DST-TUZATILGAN (yozda +1s)" if dst else "DOIMIY GMT+5 (siljishsiz)"
    print("="*100)
    print(f"REJIM: {name}  —  eng foydali 10 oyna (spreadli net bo'yicha)")
    print("="*100)
    print(f"{'Oyna(GMT+5/sess)':<18}{'Uzn':>5}{'Savdo':>7}{'WR':>7}{'Net':>8}{'+Spr':>8}{'PF':>6}{'MaxDD':>8}{'Oy+%':>7}{'3yil+':>6}")
    print("-"*100)
    for bs,L,m in res[:10]:
        lab=f"{bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}"
        print(f"{lab:<18}{L/60:>4.1f}h{m['n']:>7}{m['wr']:>6.1f}%{m['net']:>+8.0f}{m['net_sp']:>+8.0f}"
              f"{m['pf']:>6.2f}{m['mdd']:>+8.0f}{m['pos_pct']:>6.0f}%{'HA' if m['allyr_pos'] else 'yoq':>6}")
    # eng yaxshi batafsil
    bs,L,m=res[0]
    print("-"*100)
    print(f"ENG FOYDALI: {bs//60:02d}:{bs%60:02d}-{(bs+L)//60:02d}:{(bs+L)%60:02d}  (uzunlik {L/60:.1f}h)")
    print(f"  Jami {m['n']} savdo | WR {m['wr']:.2f}% | net {m['net']:+.0f}p (spreadsiz), {m['net_sp']:+.0f}p (1pip spread)")
    print(f"  Profit factor {m['pf']:.2f} | Max drawdown {m['mdd']:+.0f}p | Expectancy {m['exp']:+.2f}p/savdo")
    print(f"  Oylik: {m['pos']}/{m['months']} ijobiy ({m['pos_pct']:.0f}%), eng yomon oy {m['worst']:+.0f}p | O'rt R {m['avgR']:.1f}p")
    for y,(n,wr,nt) in m['yr'].items():
        print(f"     {y}: {n} savdo, WR {wr:.1f}%, {nt:+.0f}p")
    print()
