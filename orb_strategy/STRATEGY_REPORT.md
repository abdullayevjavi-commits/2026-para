# EUR/USD Opening Range Breakout (ORB) — To'liq Tahlil Hisoboti

**Ma'lumot:** EUR/USD M1 (1-daqiqalik), HistData, **2000–2026 (~26 yil, 8,872,488 bar)**
**Tahlil sanasi:** 2026-06

---

## 1. Strategiya mohiyati

Belgilangan vaqt oralig'ida narx "quti" (box/range) hosil qiladi. Quti tugagach, narx
qaysi tomonga **birinchi buzib o'tsa** — o'sha tomonga kiriladi (sessiya ochilishidagi
kuchli harakat ko'pincha davom etadi).

## 2. Aniq qoidalar

| Element | Qoida |
|---------|-------|
| Quti | Belgilangan oynadagi `box_high` (eng yuqori) va `box_low` (eng past) |
| Diapazon | `R = box_high - box_low` |
| Kirish | Quti tugagach, birinchi buzilgan tomonga (BUY yuqoriga / SELL pastga) |
| SL | Qutining qarama-qarshi tomoni (masofa = R) |
| TP | `RR * R` (RR = 1.5 yoki 2.0) |
| Savdolar | Kuniga 1 ta; TP/SL gacha ochiq (ko'p-kunlik); har kun yangi savdo |

## 3. Vaqt zonasi

- Ma'lumot: HistData = **EST (UTC-5, yoz vaqtisiz)**
- GMT+5 (Toshkent) ga o'tkazish: **+10 soat**
- **MUHIM:** 26 yillik tahlilda **siljishsiz (doimiy GMT+5) oynalar eng yaxshi** chiqdi.
  Mavsumiy (DST) o'zgartirish SHART EMAS.

## 4. Yakuniy optimal config (26 yil optimizatsiyasi)

### NORMAL (barqaror, prop-xavfsiz)
- **Oyna:** 11:30–13:30 GMT+5 (siljishsiz)
- **RR:** 1:1.5
- WR 43%, Calmar ~361 (eng yuqori), 21/27 yil ijobiy, 60% oy ijobiy

| Risk (so'nggi 11 yil) | MaxDD | CAGR/yil |
|------|-------|----------|
| 0.30% | -8.4% | +4.1% |
| 0.40% | -11.1% | +5.5% |
| 0.50% | -13.8% | +6.8% |

### AGRESSIV (maksimal o'sish)
- **Oyna:** 15:30–18:30 GMT+5 (siljishsiz, NY sessiya)
- **RR:** 1:2
- WR 36%, eng yuqori daromad, 22/27 yil ijobiy

| Risk (so'nggi 11 yil) | MaxDD | CAGR/yil |
|------|-------|----------|
| 0.30% | -15.7% | +6.9% |
| 0.50% | -24.9% | +11.5% |
| 0.75% | -35.2% | +17.2% |

## 5. Prop imtihoni (challenge) — risk fazaga qarab

| Faza | Risk | Izoh |
|------|------|------|
| Challenge (+8% / +5%) | 0.75% | Tez o'tish (~2-3 oy). Eval DD reset bo'ladi. |
| Funded — NORMAL | 0.30% | DD ~-8% (10% limitга zaxira), uzoq muddat omon |
| Funded — AGRESSIV | 0.25–0.30% | NY oynasi DD kattaroq, ehtiyot kerak |

## 6. Nozik tomonlar / ogohlantirishlar

1. **Vaqt zonasi #1 xato manbasi.** TradingView'ni UTC+5 ga qo'ying.
2. **Edge ingichka:** 1:1.5 da WR 43% (break-even 40%). Spread/komissiya muhim — demo'da tekshiring.
3. **Drawdown realligi:** 2.5 yil -9% ko'rsatgan edi, 26 yil esa haqiqiy rasmni berdi.
4. **Sabr:** edge yil davomida ko'rinadi, oyda emas. Uzoq "suv ostida" davrlar bo'ladi.
5. **Yuqori RR = past WR** (1:2 da ~37%, ketma-ket zararlarga tayyor bo'ling).
6. **Ko'proq pul** uchun riskni emas, **hisoblar sonini** oshiring (2-3 funded hisob).

## 7. Realistik xulosa

10% drawdown chegarasida realistik yillik daromad: **~4-6% (normal)** yoki
**~10-12% (agressiv, kattaroq DD bilan)**. 26 yil — barqaror, ishonchli edge,
lekin "tez boyish" emas. To'g'ri risk + sabr + bir nechta hisob = barqaror daromad.

---

## Skriptlar (scripts/ papkasi)

| Skript | Vazifasi |
|--------|----------|
| build_all.py | 2000-2026 datani birlashtirish |
| opt27.py | To'liq optimizatsiya (RR x oyna x rejim, 26 yil) |
| final27.py | Tanlangan config'lar uchun yakuniy hisob |
| recent.py | So'nggi davrlar bo'yicha realistik kutilma |
| challenge.py | Prop challenge simulyatori (+8%/-10%) |
| sim3y.py | 3 yillik ssenariy (0.4% vs 0.75%) |
| (boshqalar) | Oraliq tahlillar (scan, deep, prop, rolling, ...) |

## Ma'lumot fayllari (data/ papkasi)
- `EURUSD_M1_ALL.csv.gz` — 26 yillik birlashgan (gzip, ochilganda ~271MB)
- Format: `ts,high,low` (ts = YYYYMMDDHHMM, EST)
