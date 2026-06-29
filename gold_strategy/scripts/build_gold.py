#!/usr/bin/env python3
"""XAUUSD 2017-2026: xlsx (2017-23) + csv (2024-26) -> birlashgan (ts,high,low)."""
import csv, glob, pandas as pd, warnings
warnings.filterwarnings("ignore")
seen={}
# xlsx: 2017-2023 (repolar 17..23). col0=dt, col2=high, col3=low
for y,repo in [(2017,"17"),(2018,"18"),(2019,"19"),(2020,"20"),(2021,"21"),(2022,"22"),(2023,"23")]:
    fp=glob.glob(f"/projects/sandbox/{repo}/*.xlsx")[0]
    df=pd.read_excel(fp,header=None)
    for dt,h,l in zip(df[0],df[2],df[3]):
        ts=pd.Timestamp(dt).strftime("%Y%m%d%H%M")
        seen[ts]=(h,l)
    print(f"{y}: {len(df)} qator o'qildi")
# csv: 2024-2026 (repolar 24,25,26). SYM,ts,O,H,L,C,V
for repo in ["24","25","26"]:
    for fp in glob.glob(f"/projects/sandbox/{repo}/*.csv"):
        with open(fp) as f:
            c=0
            for row in csv.reader(f):
                if len(row)<6: continue
                seen[row[1]]=(float(row[3]),float(row[4])); c+=1
        print(f"{fp.split('/')[-1]}: {c} qator")
keys=sorted(seen)
with open("/projects/sandbox/XAUUSD_M1_ALL.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["ts","high","low"])
    for ts in keys: w.writerow([ts,seen[ts][0],seen[ts][1]])
print(f"\nJami unikal: {len(seen):,} bar | {keys[0]} -> {keys[-1]}")
