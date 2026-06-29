#!/usr/bin/env python3
"""Vaqt oynalarini skanerlash + range/trend tahlili (ORB, 1:1 RR, GMT+5)."""
import csv
from datetime import datetime, timedelta, time as dtime

DATA = "/projects/sandbox/EURUSD_M1_combined.csv"
PIP = 0.0001
EST_TO_GMT5 = timedelta(hours=10)

bars = []
with open(DATA) as f:
    r = csv.reader(f); next(r)
    for row in r:
        dt = datetime.strptime(row[0], "%Y-%m-%d %H:%M") + EST_TO_GMT5
        bars.append((dt, float(row[1]), float(row[2]), float(row[3]), float(row[4])))

days = {}
for b in bars:
    days.setdefault(b[0].date(), []).append(b)
for d in days:
    days[d].sort(key=lambda x: x[0])

def run(box_start_h, box_len_h, collect=False):
    bs = dtime(box_start_h, 0)
    be_h = (box_start_h + box_len_h) % 24
    trades = []
    for day, dbars in days.items():
        if be_h > box_start_h:
            box = [b for b in dbars if box_start_h <= b[0].hour < be_h]
            after = [b for b in dbars if b[0].hour >= be_h]
        else:
            continue
        if len(box) < 5:
            continue
        bh = max(b[2] for b in box); bl = min(b[3] for b in box)
        R = bh - bl
        if R <= 0:
            continue
        direction = entry = tp = sl = None; idx = None
        for i, b in enumerate(after):
            up = b[2] >= bh; dn = b[3] <= bl
            if up and dn:
                idx = -1; break
            if up:
                direction="LONG"; entry=bh; tp=bh+R; sl=bl; idx=i; break
            if dn:
                direction="SHORT"; entry=bl; tp=bl-R; sl=bh; idx=i; break
        if direction is None or idx is None or idx < 0:
            continue
        result = None
        for b in after[idx:]:
            if direction=="LONG":
                htp=b[2]>=tp; hsl=b[3]<=sl
            else:
                htp=b[3]<=tp; hsl=b[2]>=sl
            if htp and hsl: result="loss"; break
            if htp: result="win"; break
            if hsl: result="loss"; break
        if result is None:
            continue
        pips = (R/PIP) if result=="win" else -(R/PIP)
        trades.append(dict(day=day, dir=direction, R=R/PIP, result=result, pips=pips))
    return trades

def summ(trades):
    n=len(trades)
    if not n: return None
    w=sum(1 for t in trades if t["result"]=="win")
    net=sum(t["pips"] for t in trades)
    return dict(n=n, wr=w/n*100, net=net, avgR=sum(t["R"] for t in trades)/n)

print("="*72)
print("VAQT OYNALARINI SKANERLASH (GMT+5, 1:1 RR, spreadsiz)")
print("="*72)
print(f"{'Oyna (GMT+5)':<16}{'Savdo':>7}{'WinRate':>9}{'Sof pips':>11}{'O‘rt R':>9}")
print("-"*72)
best=[]
for start in range(0,21):
    for length in (3,4,5):
        if start+length>24: continue
        t=run(start,length)
        s=summ(t)
        if s and s["n"]>=100:
            label=f"{start:02d}:00-{(start+length)%24:02d}:00"
            best.append((s["net"], label, s))
best.sort(reverse=True)
for net,label,s in best[:12]:
    print(f"{label:<16}{s['n']:>7}{s['wr']:>8.1f}%{s['net']:>+11.0f}{s['avgR']:>9.1f}")
print("   ... (eng yomon 3) ...")
for net,label,s in best[-3:]:
    print(f"{label:<16}{s['n']:>7}{s['wr']:>8.1f}%{s['net']:>+11.0f}{s['avgR']:>9.1f}")

# --- 5-9 oynasi: range vs trend (R hajmi bo'yicha) ---
print("\n"+"="*72)
print("5-9 GMT+5 OYNASI: quti kattaligi (R) bo'yicha breakdown")
print("(gipoteza: kichik R = tor range -> yaxshiroqmi?)")
print("="*72)
t59=run(5,4)
buckets=[(0,10),(10,15),(15,20),(20,30),(30,1000)]
print(f"{'R (pips)':<14}{'Savdo':>7}{'WinRate':>9}{'Sof pips':>11}")
print("-"*48)
for lo,hi in buckets:
    sub=[x for x in t59 if lo<=x["R"]<hi]
    s=summ(sub)
    if s:
        lab=f"{lo}-{hi if hi<1000 else '+'}"
        print(f"{lab:<14}{s['n']:>7}{s['wr']:>8.1f}%{s['net']:>+11.0f}")

# Long vs Short
print("\n5-9 oynasi: yo'nalish bo'yicha")
for d in ("LONG","SHORT"):
    s=summ([x for x in t59 if x["dir"]==d])
    if s: print(f"  {d:<6}: {s['n']} savdo, WR {s['wr']:.1f}%, {s['net']:+.0f} pips")

# Yillar bo'yicha (eng yaxshi oyna)
print("\n"+"="*72)
best_label=best[0][1]; bs=int(best_label[:2]); bl=int(best_label[6:8])
blen=(bl-bs)%24 or (bl+24-bs)
print(f"ENG YAXSHI OYNA {best_label}: yillar bo'yicha")
print("="*72)
tb=run(bs, blen)
for y in (2024,2025,2026):
    s=summ([x for x in tb if x["day"].year==y])
    if s: print(f"  {y}: {s['n']} savdo, WR {s['wr']:.1f}%, {s['net']:+.0f} pips")
