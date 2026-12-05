# paper-futures

A **paper-only** system that tests simple intraday futures rules and shows where they fail.
There is no broker connection and no real money. **No rule here has passed the long test.**

Live replay and write-up: https://srijansaha.vercel.app/paper-futures.html

## What it does
- Reads high-impact USD news (Forex Factory weekly feed) and blocks trading around releases.
- Asks Claude once a day which of two frozen rules run. Code decides every entry and exit.
- Replays each day from closed 5-minute candles, with fees and slippage.
- Backtests 14 years, three session windows (Asia, London, New York) and a 2026-only search.
- Builds a bar-by-bar replay page in which the engine only ever sees past candles.

## Where it is going
The idea is a system that keeps score of its rules, drops the failing ones and learns from its losses.
Built so far: loss reasons in daily review notes, and automatic dropping of a candidate rule that is not in profit
after 50+ new paper trades. Not built: changing rules from those reasons, or finding replacements.

## Results, stated plainly
- 30 market and rule pairs on 2012-2026: none passed (`backtest_long.md`).
- 90 combinations by session: none passed.
- 720 rules on 2026 for a 60%+ win rate: 80 looked good Jan-Aug, 8 held afterwards, with tiny edges (`highwin.md`).

## Files
| file | what it is |
|---|---|
| `bot.py` | engine, strategies and the daily run |
| `sessions.py` | session windows, review notes, scheduled entry point |
| `highwin.py` | 2026 search and forward tracking |
| `viewer.py`, `viewer_template.html` | replay page builder |
| `history.py`, `backtest_long.py` | long history download and test |
| `noise_area.pine` | TradingView view of one rule |

## Run
Python 3.11 or newer, standard library only (Windows also needs `pip install tzdata`).

    python3 test_bot.py && python3 test_sessions.py && python3 highwin.py test
    python3 history.py download        # data is not included here
    python3 backtest_long.py
    python3 sessions.py download && python3 sessions.py backtest
    python3 sessions.py run            # one paper tick, meant to run every 5 minutes
    python3 viewer.py                  # after the downloads and a first run

Notes are written to an Obsidian vault named in `vault.txt`, or to `vault/` beside the code.
`install_windows.ps1` schedules `bot.py` only.

Market and calendar data belong to their providers and are not included.
