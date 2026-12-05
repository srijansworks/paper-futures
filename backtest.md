# Backtest

50 sessions, 2026-09-24 to 2026-12-03. Costs: $1.5 round trip + 1 tick slippage each side. No news filter (no historical calendar).
Earlier = first 30 sessions. Recent = last 20. A real edge should be positive in BOTH.

| combo | earlier n | earlier $ | earlier avgR | recent n | recent $ | recent avgR | recent drawdown $ |
|---|---|---|---|---|---|---|---|
| MGC:orb5 | 29 | +2007 | 0.78 | 20 | +1122 | 0.06 | 683 |
| M2K:prior_day_reject | 2 | +122 | 0.51 | 2 | -137 | -0.43 | 173 |
| M2K:orb_retest | 17 | +443 | 0.35 | 9 | +416 | 0.51 | 235 |
| MGC:rest_of_day | 29 | +454 | 0.19 | 19 | -1001 | -0.26 | 1001 |
| MGC:orb_retest | 13 | -398 | 0.12 | 13 | +1903 | 0.65 | 472 |
| MGC:last30 | 29 | +271 | 0.11 | 19 | -471 | -0.17 | 540 |
| MES:supertrend | 48 | +360 | 0.08 | 25 | -95 | -0.08 | 1075 |
| MES:orb15_1r | 29 | +93 | 0.04 | 20 | +0 | -0.02 | 1278 |
| MGC:orb15 | 29 | +61 | 0.04 | 20 | +1974 | 0.26 | 1596 |
| MNQ:prior_day_reject | 1 | +8 | 0.03 | 1 | +36 | 0.12 | 0 |
| MNQ:supertrend | 41 | -1124 | 0.03 | 23 | +88 | -0.0 | 2521 |
| MES:orb_retest | 23 | -16 | 0.02 | 10 | -356 | -0.14 | 878 |
| MNQ:vwap_cross | 46 | +816 | 0.01 | 33 | +1051 | 0.05 | 1001 |
| MGC:supertrend | 43 | +415 | -0.0 | 24 | -180 | 0.02 | 1602 |
| M2K:supertrend | 42 | -534 | -0.03 | 25 | +1612 | 0.29 | 605 |
| MES:orb15 | 29 | -509 | -0.05 | 20 | +1192 | 0.16 | 1089 |
| MNQ:orb5 | 28 | +312 | -0.07 | 20 | +354 | -0.01 | 3940 |
| MGC:vwap_cross | 51 | -888 | -0.09 | 30 | -486 | -0.13 | 1258 |
| MGC:prior_day_reject | 4 | -72 | -0.1 | 1 | +66 | 0.2 | 0 |
| MES:vwap_cross | 48 | -679 | -0.12 | 31 | +1534 | 0.11 | 691 |
| M2K:noise_area | 17 | -387 | -0.13 | 19 | +1261 | 0.49 | 408 |
| MGC:orb15_1r | 29 | -1278 | -0.13 | 20 | +966 | 0.13 | 1596 |
| M2K:vwap_cross | 41 | -366 | -0.17 | 24 | +299 | 0.05 | 314 |
| M2K:orb15 | 28 | -995 | -0.19 | 18 | +2235 | 0.51 | 429 |
| M2K:orb15_1r | 29 | -974 | -0.2 | 19 | +1330 | 0.29 | 429 |
| MNQ:orb15_1r | 29 | -2516 | -0.21 | 18 | -848 | -0.11 | 1326 |
| MES:last30 | 29 | -843 | -0.25 | 19 | -810 | -0.39 | 905 |
| MES:rest_of_day | 29 | -544 | -0.26 | 19 | -1200 | -0.52 | 1295 |
| MNQ:rest_of_day | 29 | -677 | -0.27 | 19 | -1776 | -0.27 | 2078 |
| MNQ:orb15 | 28 | -2950 | -0.29 | 18 | -135 | -0.05 | 1026 |
| M2K:orb5 | 29 | -997 | -0.3 | 20 | -169 | -0.18 | 511 |
| M2K:last30 | 29 | -265 | -0.3 | 19 | -434 | -0.47 | 434 |
| MES:orb5 | 29 | -390 | -0.35 | 20 | +2936 | 0.48 | 2046 |
| MGC:noise_area | 23 | -1946 | -0.38 | 14 | +1367 | 0.28 | 1051 |
| MNQ:orb_retest | 18 | -2297 | -0.39 | 11 | -1175 | -0.19 | 2360 |
| MNQ:last30 | 29 | -1662 | -0.39 | 19 | -1257 | -0.17 | 1559 |
| MNQ:noise_area | 21 | -2812 | -0.4 | 16 | +2427 | 0.2 | 1268 |
| MES:noise_area | 22 | -1801 | -0.45 | 13 | +3987 | 0.85 | 401 |
| M2K:rest_of_day | 29 | -562 | -0.45 | 19 | -320 | -0.39 | 320 |
| MES:prior_day_reject | 1 | -216 | -1.03 | 0 | +0 | 0.0 | 0 |

Positive in both periods: 6 of 40.
The 5 best in the earlier period made $-29 combined in the recent period.
