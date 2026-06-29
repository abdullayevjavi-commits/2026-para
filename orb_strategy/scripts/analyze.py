#!/usr/bin/env python3
"""EUR/USD M1 ma'lumotlarini birlashtirish va tahlil qilish."""
import csv, glob, os
from datetime import datetime

FILES = sorted(
    glob.glob("/projects/sandbox/paraaa/*.csv")
    + glob.glob("/projects/sandbox/para-2025/*.csv")
    + glob.glob("/projects/sandbox/paralar/*.csv")
    + glob.glob("/projects/sandbox/2026-para/*.csv")
)

rows = []
for fp in FILES:
    with open(fp) as f:
        for line in csv.reader(f):
            if len(line) < 6:
                continue
            sym, ts, o, h, l, c, *_ = line
            dt = datetime.strptime(ts, "%Y%m%d%H%M")
            rows.append((dt, float(o), float(h), float(l), float(c)))

# Vaqt bo'yicha tartiblash + dublikatlarni olib tashlash
rows.sort(key=lambda r: r[0])
dedup = {}
for r in rows:
    dedup[r[0]] = r
rows = [dedup[k] for k in sorted(dedup)]

# Birlashgan faylni yozish
out = "/projects/sandbox/EURUSD_M1_combined.csv"
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["datetime", "open", "high", "low", "close"])
    for dt, o, h, l, c in rows:
        w.writerow([dt.strftime("%Y-%m-%d %H:%M"), o, h, l, c])

print(f"Birlashtirildi: {len(rows):,} qator -> {out}\n")
print(f"Davr: {rows[0][0]} ... {rows[-1][0]}\n")

# Yillik statistika
def stats(year):
    yr = [r for r in rows if r[0].year == year]
    if not yr:
        return None
    days = len({r[0].date() for r in yr})
    closes = [r[4] for r in yr]
    highs = [r[2] for r in yr]
    lows = [r[3] for r in yr]
    first_open = yr[0][1]
    last_close = yr[-1][4]
    chg = (last_close - first_open) / first_open * 100
    # kunlik diapazon (volatillik) o'rtachasi
    by_day = {}
    for r in yr:
        d = r[0].date()
        by_day.setdefault(d, []).append(r)
    ranges = []
    for d, bars in by_day.items():
        hi = max(b[2] for b in bars)
        lo = min(b[3] for b in bars)
        ranges.append((hi - lo) * 10000)  # pip
    avg_range = sum(ranges) / len(ranges)
    return dict(
        year=year, days=days, bars=len(yr),
        first_open=first_open, last_close=last_close, chg=chg,
        hi=max(highs), lo=min(lows),
        avg_close=sum(closes) / len(closes),
        avg_day_range=avg_range,
    )

print("=" * 78)
print(f"{'Yil':<6}{'Kun':>5}{'Barlar':>9}{'Yil ochilish':>14}{'Yil yopilish':>14}{'Oʻzgarish%':>12}{'Min':>9}{'Max':>9}{'Kunlik pip':>12}")
print("=" * 78)
for y in (2024, 2025, 2026):
    s = stats(y)
    if not s:
        continue
    print(f"{s['year']:<6}{s['days']:>5}{s['bars']:>9,}{s['first_open']:>14.5f}"
          f"{s['last_close']:>14.5f}{s['chg']:>11.2f}%{s['lo']:>9.4f}{s['hi']:>9.4f}{s['avg_day_range']:>11.0f}p")
print("=" * 78)
