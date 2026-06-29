#!/usr/bin/env python3
"""2000-2026 hamma EUR/USD M1 ni birlashtirish (dedup, tartiblangan)."""
import csv, glob
FILES=[]
for y in range(2000,2020):
    FILES+=glob.glob(f"/projects/sandbox/{y}/*.csv")
FILES+=glob.glob("/projects/sandbox/2020-eurusd/*.csv")
FILES+=glob.glob("/projects/sandbox/2021-eurusd/*.csv")
FILES+=glob.glob("/projects/sandbox/2022-eurusd/*.csv")
FILES+=glob.glob("/projects/sandbox/2023-eurusd/*.csv")
FILES+=glob.glob("/projects/sandbox/paraaa/*.csv")
FILES+=glob.glob("/projects/sandbox/para-2025/*.csv")
FILES+=glob.glob("/projects/sandbox/2026-para/*.csv")
FILES+=glob.glob("/projects/sandbox/paralar/*.csv")
print(f"{len(FILES)} fayl o'qilyapti...")
seen={}
for fp in FILES:
    with open(fp) as f:
        for row in csv.reader(f):
            if len(row)<6: continue
            seen[row[1]]=(row[3],row[4])  # ts -> (high, low)
print(f"Unikal bar: {len(seen):,}")
keys=sorted(seen)
with open("/projects/sandbox/EURUSD_M1_ALL.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["ts","high","low"])
    for ts in keys: w.writerow([ts,seen[ts][0],seen[ts][1]])
print(f"Yozildi: {keys[0]} -> {keys[-1]}")
