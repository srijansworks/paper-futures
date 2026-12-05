# High win rate search, 2026 only

PAPER ONLY. A search over one year, so treat every row as unproven.
Data to 2026-12-04. 720 rules tried. Costs included. One ATR = average 5-minute candle range.

- 258 rules won 60%+ in Jan-Aug.
- 80 of them also made money.
- 8 still won 60%+ and made money from September.
- Share of picked rules that held up: 10%.

## Held up

| market | rule | stop | target | Jan-Aug n | win% | avgR | t | Sep+ n | win% | avgR | all-year avgR, double costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MNQ | rsi_pullback 5 | 1.0 ATR | 0.6R | 302 | 68 | 0.066 | 1.5 | 122 | 64 | 0.004 | 0.02 |
| MNQ | vwap_fade 2.0 | 2.0 ATR | 0.4R | 251 | 73 | 0.018 | 0.5 | 95 | 73 | 0.002 | -0.005 |
| MNQ | rsi_pullback 5 | 2.0 ATR | 0.6R | 291 | 63 | 0.018 | 0.4 | 113 | 63 | 0.033 | 0.007 |
| MNQ | gap_fill 2.0 | 2.0 ATR | 0.6R | 107 | 64 | 0.006 | 0.1 | 49 | 61 | 0.004 | -0.018 |
| MES | noise_break 1.0 | 3.0 ATR | 0.6R | 105 | 63 | 0.007 | 0.1 | 45 | 64 | 0.04 | -0.034 |
| MGC | vwap_fade 3.5 | 1.0 ATR | 0.6R | 111 | 66 | 0.004 | 0.1 | 53 | 68 | 0.023 | -0.081 |
| MGC | streak_fade 5 | 2.0 ATR | 0.4R | 232 | 72 | 0.002 | 0.1 | 98 | 74 | 0.025 | -0.015 |
| MGC | streak_fade 3 | 3.0 ATR | 0.6R | 299 | 60 | 0.001 | 0.0 | 113 | 60 | 0.033 | -0.004 |

## Looked good Jan-Aug, then failed

| market | rule | stop | target | Jan-Aug n | win% | avgR | t | Sep+ n | win% | avgR | all-year avgR, double costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MNQ | rsi_pullback 25 | 1.0 ATR | 0.8R | 302 | 63 | 0.114 | 2.3 | 122 | 50 | -0.118 |  |
| MNQ | rsi_pullback 25 | 1.0 ATR | 0.6R | 302 | 70 | 0.094 | 2.2 | 122 | 61 | -0.034 |  |
| MGC | streak_fade 3 | 2.0 ATR | 0.6R | 328 | 67 | 0.072 | 1.8 | 127 | 54 | -0.136 |  |
| MNQ | rsi_pullback 5 | 1.0 ATR | 0.8R | 302 | 60 | 0.064 | 1.3 | 122 | 51 | -0.105 |  |
| MES | range_break 6 | 3.0 ATR | 0.4R | 172 | 73 | 0.054 | 1.3 | 68 | 69 | -0.009 |  |
| MGC | streak_fade 3 | 3.0 ATR | 0.4R | 315 | 73 | 0.04 | 1.2 | 120 | 65 | -0.027 |  |
| MNQ | rsi_pullback 25 | 1.0 ATR | 0.4R | 302 | 75 | 0.039 | 1.1 | 122 | 66 | -0.1 |  |
| MNQ | trend_pullback 2.0 | 1.0 ATR | 0.6R | 137 | 69 | 0.069 | 1.1 | 65 | 57 | -0.114 |  |
| MNQ | trend_pullback 2.0 | 2.0 ATR | 0.4R | 125 | 76 | 0.058 | 1.1 | 58 | 62 | -0.146 |  |
| MES | range_break 6 | 2.0 ATR | 0.6R | 180 | 67 | 0.058 | 1.1 | 73 | 62 | -0.038 |  |
| MGC | range_break 6 | 3.0 ATR | 0.4R | 181 | 69 | 0.046 | 1.1 | 73 | 52 | -0.219 |  |
| MNQ | trend_pullback 2.0 | 1.0 ATR | 0.8R | 134 | 61 | 0.072 | 1.0 | 62 | 52 | -0.096 |  |
| MNQ | trend_pullback 2.0 | 3.0 ATR | 0.6R | 101 | 62 | 0.068 | 1.0 | 44 | 52 | -0.109 |  |
| MNQ | trend_pullback 5.0 | 1.0 ATR | 0.8R | 56 | 64 | 0.121 | 1.0 | 23 | 35 | -0.405 |  |
| MGC | streak_fade 3 | 1.0 ATR | 0.8R | 332 | 60 | 0.047 | 1.0 | 132 | 50 | -0.137 |  |
| MNQ | trend_pullback 2.0 | 1.0 ATR | 0.4R | 138 | 77 | 0.046 | 0.9 | 66 | 61 | -0.175 |  |
| MNQ | trend_pullback 5.0 | 1.0 ATR | 0.6R | 57 | 70 | 0.087 | 0.9 | 24 | 38 | -0.43 |  |
| MNQ | hour_trend 1.0 | 1.0 ATR | 0.6R | 102 | 68 | 0.068 | 0.9 | 43 | 56 | -0.122 |  |
| MGC | vwap_fade 3.5 | 3.0 ATR | 0.6R | 88 | 62 | 0.062 | 0.9 | 39 | 49 | -0.11 |  |
| MGC | failed_break 0.0 | 3.0 ATR | 0.6R | 104 | 65 | 0.064 | 0.9 | 45 | 53 | -0.042 |  |
| MES | range_break 3 | 3.0 ATR | 0.6R | 184 | 62 | 0.042 | 0.8 | 74 | 58 | -0.034 |  |
| MES | range_break 6 | 2.0 ATR | 0.4R | 193 | 75 | 0.035 | 0.8 | 77 | 68 | -0.068 |  |
| MGC | vwap_fade 2.0 | 3.0 ATR | 0.6R | 222 | 62 | 0.039 | 0.8 | 94 | 56 | -0.023 |  |
| MGC | range_break 6 | 2.0 ATR | 0.6R | 193 | 63 | 0.042 | 0.8 | 75 | 49 | -0.203 |  |
| MGC | streak_fade 3 | 1.0 ATR | 0.6R | 332 | 66 | 0.032 | 0.8 | 132 | 59 | -0.091 |  |
