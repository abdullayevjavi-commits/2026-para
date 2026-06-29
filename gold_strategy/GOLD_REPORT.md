# XAUUSD (Oltin) ORB strategiyasi — Tahlil hisoboti

**Ma'lumot:** XAUUSD M1, 2017–2026 (~10 yil, 3,310,953 bar), HistData
**Rejim:** Intraday (kun-ichi yopish, news/gap-safe), siljishsiz GMT+5

## Asosiy topilma
Oltin EUR/USD'dan **ancha kuchli**, va **Asia sessiyasi (03:00–09:00 GMT+5)** oltin uchun eng yaxshi (EUR/USD'da Asia o'lik edi).

## Oyna uzunligi (2–6 soat) ta'siri (1% risk, intraday)
- **Qisqa (2–3h):** yuqori recent daromad (+45–47%) lekin katta DD (−40–44%)
- **Uzun (4–6h):** DD ancha past (−20–25%), barqaror — kapitalni xavfsizroq oshiradi

## Eng yaxshi configlar
| Config | RR | Jami% (10y) | MaxDD | 2024 | 2025 | 2026 |
|--------|-----|-------------|-------|------|------|------|
| **04:00–09:00 (5h)** | 1.5 | +446% | **−20%** | +38% | +38% | +36% |
| 03:30–07:30 (4h) | 1.25 | +614% | −25% | +45% | +57% | +30% |
| 04:00–07:00 (3h) | 1.75 | +381% | −40% | +54% | +54% | +40% |

## Tavsiya: 04:00–09:00 GMT+5, RR 1:1.5 (intraday)
- So'nggi 3 yil **barqaror +36–38%** (har biri) — pasayish yo'q
- MaxDD eng past (−20% @1%, ~−10% @0.5%)
- Asia sessiyasi → AQSh news'idan uzoq (news-safe)
- **9/10 yil ijobiy**

## Challenge (13% = 8%+5%) — 1% risk
- Step1 (+8%): 92% pass, ~76 kun
- Step2 (+5%): 93% pass, ~39 kun
- Avgustdan boshlab 13%: median ~197 kun (lekin tez yillarda ~88 kun)

## Reja
| Bosqich | Risk | Kutilma |
|---------|------|---------|
| Challenge | 1.0% | ~3-4 oyda 13% |
| Funded | 0.5% | DD ~−10%, yiliga ~+17–18% barqaror |

## Qoidalar
- Oyna: 04:00–09:00 GMT+5 quti (box_high/box_low)
- 09:00 dan keyin birinchi buzilishga kirish; SL = qarama-qarshi tomon; TP = 1.5R
- Intraday (kun oxiri yopish), kuniga 1 savdo, risk 0.5–1%

## Skriptlar
build_gold.py (birlashtirish), gold_scan.py, gold_deep.py, gold_detail.py, gold_challenge.py
## Data
XAUUSD_M1_ALL.csv.gz (gzip, ochilganda ~100MB), format: ts,high,low (ts=YYYYMMDDHHMM, EST)
