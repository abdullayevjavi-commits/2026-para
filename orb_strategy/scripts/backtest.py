#!/usr/bin/env python3
"""
Opening Range Breakout backtest (EUR/USD M1).

Strategiya:
  - Quti: GMT+5 da BOX_START..BOX_END oralig'idagi high/low
  - R = box_high - box_low
  - BOX_END dan keyin birinchi buzilish tomoniga kirish
  - Long:  entry=box_high, TP=box_high+R, SL=box_low
  - Short: entry=box_low,  TP=box_low-R,  SL=box_high
  - 1:1 RR
Ma'lumot EST (UTC-5) da -> GMT+5 = EST + 10 soat.
"""
import csv
from datetime import datetime, timedelta, time as dtime

DATA = "/projects/sandbox/EURUSD_M1_combined.csv"
EST_TO_GMT5 = timedelta(hours=10)
PIP = 0.0001

BOX_START = dtime(5, 0)
BOX_END   = dtime(9, 0)   # quti shu vaqtgacha (qo'shib) hosil bo'ladi
# Buzilishni kuzatish: BOX_END dan keyin to kun oxirigacha (GMT+5)

# --- ma'lumotni o'qish, GMT+5 ga o'tkazish ---
bars = []
with open(DATA) as f:
    r = csv.reader(f)
    next(r)  # header
    for row in r:
        dt = datetime.strptime(row[0], "%Y-%m-%d %H:%M") + EST_TO_GMT5
        o, h, l, c = float(row[1]), float(row[2]), float(row[3]), float(row[4])
        bars.append((dt, o, h, l, c))

# --- timezone sanity check: haftalik ochilish kuni ---
# EST da bozor yakshanba 17:00 ochiladi. GMT+5 da bu dushanba 03:00.
from collections import Counter
weekday_start = Counter()
prev = None
for dt, *_ in bars:
    if prev is not None and (dt - prev) > timedelta(hours=12):
        weekday_start[dt.strftime("%A %H:%M")] += 1
    prev = dt
print("Haftalik ochilishlar (GMT+5, eng tez-tez):")
for k, v in weekday_start.most_common(3):
    print(f"   {k}  -> {v} marta")
print()

# --- kun bo'yicha guruhlash (GMT+5 sanasi) ---
from itertools import groupby
days = {}
for b in bars:
    days.setdefault(b[0].date(), []).append(b)

trades = []
no_breakout = 0
no_box = 0

for day, dbars in sorted(days.items()):
    box = [b for b in dbars if BOX_START <= b[0].time() <= BOX_END]
    if len(box) < 5:
        no_box += 1
        continue
    box_high = max(b[2] for b in box)
    box_low  = min(b[3] for b in box)
    R = box_high - box_low
    if R <= 0:
        no_box += 1
        continue

    after = [b for b in dbars if b[0].time() > BOX_END]
    after.sort(key=lambda x: x[0])

    # birinchi buzilishni topish
    direction = None
    entry_idx = None
    for i, b in enumerate(after):
        up = b[2] >= box_high
        dn = b[3] <= box_low
        if up and dn:
            direction = "AMB"   # bir barda ikkala tomon - aniqlanmagan
            entry_idx = i
            break
        if up:
            direction = "LONG"; entry_idx = i; break
        if dn:
            direction = "SHORT"; entry_idx = i; break

    if direction is None:
        no_breakout += 1
        continue
    if direction == "AMB":
        # ambiguous breakout barini ham hisobga olamiz lekin alohida
        trades.append(dict(day=day, dir="AMB", R=R, result="ambiguous", pips=0.0))
        continue

    if direction == "LONG":
        entry = box_high
        tp = box_high + R
        sl = box_low
    else:
        entry = box_low
        tp = box_low - R
        sl = box_high

    # buzilish baridan boshlab TP/SL ni kuzatish
    result = None
    for b in after[entry_idx:]:
        hi, lo = b[2], b[3]
        if direction == "LONG":
            hit_tp = hi >= tp
            hit_sl = lo <= sl
        else:
            hit_tp = lo <= tp
            hit_sl = hi >= sl
        if hit_tp and hit_sl:
            result = "loss"  # konservativ: bir barda ikkalasi -> zarar deb hisoblaymiz
            break
        if hit_tp:
            result = "win"; break
        if hit_sl:
            result = "loss"; break

    if result is None:
        # kun oxirigacha tegmadi -> ochiq, yopilishda baholaymiz
        last_close = after[-1][4]
        pips = (last_close - entry) / PIP * (1 if direction == "LONG" else -1)
        trades.append(dict(day=day, dir=direction, R=R, result="timeout", pips=pips))
    else:
        pips = (R / PIP) if result == "win" else -(R / PIP)
        trades.append(dict(day=day, dir=direction, R=R, result=result, pips=pips))

# --- natijalar ---
resolved = [t for t in trades if t["result"] in ("win", "loss")]
wins = [t for t in resolved if t["result"] == "win"]
losses = [t for t in resolved if t["result"] == "loss"]
timeouts = [t for t in trades if t["result"] == "timeout"]
ambs = [t for t in trades if t["result"] == "ambiguous"]

print("="*60)
print(f"BACKTEST: {BOX_START.strftime('%H:%M')}-{BOX_END.strftime('%H:%M')} GMT+5 quti, 1:1 RR")
print(f"Davr: {min(days)} ... {max(days)}")
print("="*60)
print(f"Jami savdo kunlari (quti hosil bo'lgan): {len(trades)+no_breakout}")
print(f"  Buzilish bo'lmagan kunlar:   {no_breakout}")
print(f"  Quti yo'q (data kam):        {no_box}")
print(f"  Ambiguous (1 barda 2 tomon): {len(ambs)}")
print(f"  Timeout (kun oxiri):         {len(timeouts)}")
print("-"*60)
n = len(resolved)
if n:
    wr = len(wins)/n*100
    print(f"Aniq yakunlangan savdolar:   {n}")
    print(f"  Yutuq (win):  {len(wins)}  ({wr:.1f}%)")
    print(f"  Yutqaz (loss):{len(losses)}  ({100-wr:.1f}%)")
    net = sum(t['pips'] for t in resolved)
    print(f"  Sof natija:   {net:+.0f} pips")
    print(f"  O'rtacha R:   {sum(t['R'] for t in resolved)/n/PIP:.1f} pips")
    print(f"  Break-even WR (1:1): 50.0%")
    print(f"  >>> Strategiya {'FOYDALI' if wr>50 else 'ZARARLI'} (spread hisobga olinmagan)")

# spread bilan: tipik EURUSD spread ~0.6 pip, har savdoda ~1.2 pip xarajat
SPREAD = 1.0
if n:
    net_sp = sum((t['pips'] - SPREAD) for t in resolved)
    print(f"\n  ~{SPREAD} pip spread bilan sof natija: {net_sp:+.0f} pips")
print("="*60)
