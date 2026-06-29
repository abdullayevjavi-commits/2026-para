#!/usr/bin/env python3
"""
ORB skaner + DST (qish/yoz) tuzatish + oylik barqarorlik.
- Ma'lumot EST(UTC-5) -> GMT+5 = +10h (doimiy).
- DST rejimida: yozda (Yevropa DST) oyna 1 soat suriladi (session clock),
  shunda London ochilishi yil bo'yi bir xil "sessiya soati"ga tushadi.
- 1:1 RR. Faqat buzilgan tomon.
"""
import csv
from datetime import datetime, timedelta, date, time as dtime
from collections import defaultdict

DATA = "/projects/sandbox/EURUSD_M1_combined.csv"
PIP = 0.0001
SPREAD = 1.0

def last_sunday(year, month):
    d = date(year, month, 31)
    while d.month != month:
        d = date(year, month, d.day-1)
    # d = oxirgi kun; oxirgi yakshanbani top
    while d.weekday() != 6:
        d -= timedelta(days=1)
    return d

def is_eu_dst(d):
    # Yevropa DST: mart oxirgi yakshanbasi -> oktyabr oxirgi yakshanbasi
    start = last_sunday(d.year, 3)
    end = last_sunday(d.year, 10)
    return start <= d < end

# ma'lumotni o'qib, ikki xil "soat"ni hisoblaymiz
raw = []
with open(DATA) as f:
    r = csv.reader(f); next(r)
    for row in r:
        est = datetime.strptime(row[0], "%Y-%m-%d %H:%M")
        raw.append((est, float(row[1]), float(row[2]), float(row[3]), float(row[4])))

def build_days(dst_adjust):
    days = defaultdict(list)
    for est,o,h,l,c in raw:
        gmt5 = est + timedelta(hours=10)
        if dst_adjust and is_eu_dst(gmt5.date()):
            sess = gmt5 + timedelta(hours=1)   # yozda 1 soat surish
        else:
            sess = gmt5
        days[sess.date()].append((sess,o,h,l,c))
    for d in days: days[d].sort(key=lambda x:x[0])
    return days

def run(days, start_h, length):
    end_h = start_h + length
    if end_h > 24: return []
    trades=[]
    for day,db in days.items():
        box=[b for b in db if start_h<=b[0].hour<end_h]
        after=[b for b in db if b[0].hour>=end_h]
        if len(box)<5 or not after: continue
        bh=max(b[2] for b in box); bl=min(b[3] for b in box)
        R=bh-bl
        if R<=0: continue
        direction=None;idx=None;tp=sl=None
        for i,b in enumerate(after):
            up=b[2]>=bh; dn=b[3]<=bl
            if up and dn: idx=-1; break
            if up: direction="L"; tp=bh+R; sl=bl; idx=i; break
            if dn: direction="S"; tp=bl-R; sl=bh; idx=i; break
        if direction is None or idx is None or idx<0: continue
        res=None
        for b in after[idx:]:
            if direction=="L": htp=b[2]>=tp; hsl=b[3]<=sl
            else: htp=b[3]<=tp; hsl=b[2]>=sl
            if htp and hsl: res="loss"; break
            if htp: res="win"; break
            if hsl: res="loss"; break
        if res is None: continue
        pips=(R/PIP) if res=="win" else -(R/PIP)
        trades.append((day,res,pips,R/PIP))
    return trades

def metrics(trades):
    n=len(trades)
    if n<50: return None
    w=sum(1 for t in trades if t[1]=="win")
    net=sum(t[2] for t in trades)
    net_sp=sum((t[2]-SPREAD if t[1]=="win" else t[2]-SPREAD) for t in trades)
    # oylik
    mon=defaultdict(float)
    for day,res,pips,R in trades:
        mon[(day.year,day.month)] += pips - SPREAD
    months=len(mon); pos=sum(1 for v in mon.values() if v>0)
    worst=min(mon.values()); 
    # yillik WR
    yr={}
    for y in (2024,2025,2026):
        yt=[t for t in trades if t[0].year==y]
        if yt: yr[y]=(len(yt), sum(1 for t in yt if t[1]=="win")/len(yt)*100, sum(x[2] for x in yt))
    return dict(n=n, wr=w/n*100, net=net, net_sp=net_sp, avgR=sum(t[3] for t in trades)/n,
                months=months, pos=pos, pos_pct=pos/months*100, worst=worst, yr=yr)

for dst in (True, False):
    days=build_days(dst)
    label="DST-TUZATILGAN (yozda 1s surish)" if dst else "DOIMIY GMT+5 (siljishsiz)"
    print("="*84)
    print(f"REJIM: {label}")
    print("="*84)
    print(f"{'Oyna':<13}{'Uzn':>4}{'Savdo':>7}{'WR':>7}{'NetPip':>9}{'+Spr':>8}{'Oy+%':>7}{'Eng yomon oy':>13}")
    print("-"*84)
    results=[]
    for start in range(0,22):
        for length in (2,3,4,5,6):
            if start+length>24: continue
            m=metrics(run(days,start,length))
            if m: results.append((start,length,m))
    # saralash: WR>=52, har 3 yil ijobiy, oylik 60%+ -> net bo'yicha
    def good(m):
        return m['wr']>=52 and all(v[2]>0 for v in m['yr'].values()) and m['pos_pct']>=58
    results.sort(key=lambda x:-x[2]['net_sp'])
    shown=0
    for start,length,m in results:
        if not good(m): continue
        print(f"{start:02d}:00-{start+length:02d}:00{'':1}{length:>4}{m['n']:>7}{m['wr']:>6.1f}%"
              f"{m['net']:>+9.0f}{m['net_sp']:>+8.0f}{m['pos_pct']:>6.0f}%{m['worst']:>12.0f}p")
        shown+=1
        if shown>=8: break
    if shown==0:
        print("  (mezonlarga to'liq mos oyna yo'q, eng yaxshi 5 tasi:)")
        for start,length,m in results[:5]:
            print(f"{start:02d}:00-{start+length:02d}:00{'':1}{length:>4}{m['n']:>7}{m['wr']:>6.1f}%"
                  f"{m['net']:>+9.0f}{m['net_sp']:>+8.0f}{m['pos_pct']:>6.0f}%{m['worst']:>12.0f}p")
    print()

# Eng yaxshi DST oynani batafsil
print("="*84)
print("ENG YAXSHI OYNANING YILLIK TAFSILOTI (DST-tuzatilgan)")
print("="*84)
days=build_days(True)
results=[]
for start in range(0,22):
    for length in (3,4,5):
        if start+length>24: continue
        m=metrics(run(days,start,length))
        if m and m['wr']>=52 and all(v[2]>0 for v in m['yr'].values()) and m['pos_pct']>=58:
            results.append((start,length,m))
results.sort(key=lambda x:-x[2]['net_sp'])
if results:
    s,l,m=results[0]
    print(f"OYNA: {s:02d}:00-{s+l:02d}:00 (sessiya soati), uzunlik {l}s")
    print(f"Jami: {m['n']} savdo, WR {m['wr']:.1f}%, {m['net']:+.0f} pip (spreadsiz), {m['net_sp']:+.0f} pip (1pip spread)")
    print(f"Oylik: {m['pos']}/{m['months']} oy ijobiy ({m['pos_pct']:.0f}%), eng yomon oy {m['worst']:+.0f} pip")
    for y,(n,wr,net) in m['yr'].items():
        print(f"   {y}: {n} savdo, WR {wr:.1f}%, {net:+.0f} pip")
