"""Build on 2012-2020, then test on 2021 onwards. One strategy at a time, after costs, in R.

python3 backtest_long.py            full run (several minutes), writes "Backtest long.md"
A combo PASSES only if average R is positive in BOTH periods with 200+ trades in each and a
build-period t-stat of at least 3 (dozens of combos are tried). The test period must never be used to tune a strategy.
"""
import datetime as dt, os, statistics, sys
from concurrent.futures import ProcessPoolExecutor

import bot, history

SPLIT = dt.date(2021, 1, 1)
WINDOW = 20                      # earlier sessions a strategy can see


def run(combo):
    market, name = combo
    days = history.load(market)
    dates, trades = list(days), []
    for i in range(15, len(dates)):
        window = {market: {d: days[d] for d in dates[max(0, i - WINDOW):i + 1]}}
        # huge equity: sizing caps never drop a trade; R does not depend on size
        trades += bot.simulate(dates[i], [combo], window, 1e9)[0]
    return combo, [(dt.date.fromisoformat(t["date"]), t["r"]) for t in trades]


def measure(trades):
    r = [x for _, x in trades]
    if len(r) < 2:
        return {"n": len(r), "win": 0, "avg": 0.0, "pf": 0.0, "t": 0.0, "dd": 0.0, "years": "0/0"}
    loss = -sum(x for x in r if x < 0)
    eq = peak = dd = 0.0
    years = {}
    for d, x in trades:
        eq += x
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        years[d.year] = years.get(d.year, 0) + x
    sd = statistics.stdev(r)
    return {"n": len(r), "win": round(100 * sum(x > 0 for x in r) / len(r)), "avg": round(statistics.mean(r), 3),
            "pf": round(sum(x for x in r if x > 0) / loss, 2) if loss else 0.0,
            "t": round(statistics.mean(r) / sd * len(r) ** 0.5, 1) if sd else 0.0, "dd": round(dd),
            "years": f"{sum(v > 0 for v in years.values())}/{len(years)}"}


def split(trades):
    return measure([t for t in trades if t[0] < SPLIT]), measure([t for t in trades if t[0] >= SPLIT])


def passes(a, b):
    return a["n"] >= 200 and b["n"] >= 200 and a["avg"] > 0 and b["avg"] > 0 and a["t"] >= 3


def main():
    markets = list(history.SYMBOLS)
    names = sys.argv[1:] or list(bot.STRATEGIES)
    spans = {m: list(history.load(m)) for m in markets}
    with ProcessPoolExecutor() as pool:
        results = dict(pool.map(run, [(m, s) for m in markets for s in names]))
    rows = {k: split(v) for k, v in results.items()}
    order = sorted(rows, key=lambda k: -rows[k][0]["avg"])
    out = ["# Long backtest", "",
           "; ".join(f"{m}: {len(d)} sessions {d[0]} to {d[-1]}" for m, d in spans.items() if d) + ".",
           "CFD/spot proxy data (HistData), no volume (VWAP is the mean typical price), no news filter.",
           f"Costs: ${bot.COMMISSION} round trip + {bot.SLIP_TICKS} tick slippage each side. Build = before {SPLIT}, test = after.",
           "R = result divided by the money risked to the stop. t = average R over its standard error.",
           f"With {len(rows)} combos, a few will look good by luck.", "",
           "| combo | build n | win% | avgR | PF | t | test n | win% | avgR | PF | t | test drawdown R | good years | PASS |",
           "|" + "---|" * 14]
    for k in order:
        a, b = rows[k]
        out.append(f"| {':'.join(k)} | {a['n']} | {a['win']} | {a['avg']} | {a['pf']} | {a['t']} | {b['n']} | {b['win']} "
                   f"| {b['avg']} | {b['pf']} | {b['t']} | {b['dd']} | {a['years']} + {b['years']} | {'YES' if passes(a, b) else ''} |")
    good = [':'.join(k) for k in order if passes(*rows[k])]
    out += ["", f"Passed: {', '.join(good) or 'NONE'}."]
    text = "\n".join(out) + "\n"
    os.makedirs(bot.VAULT, exist_ok=True)
    for p in (os.path.join(bot.HERE, "backtest_long.md"), os.path.join(bot.VAULT, "Backtest long.md")):
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
