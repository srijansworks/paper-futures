"""Search 2026 only for rules with a 60%+ win rate AND profit after costs. PAPER ONLY.

python3 highwin.py        search Jan-Aug 2026, check the survivors once on Sep 2026 onward
python3 highwin.py test   no-look-ahead check of every rule family
python3 highwin.py forward  new paper trades of the frozen survivors (also run by sessions.py)

Rules plug into bot.simulate, so fills and costs are the same as the main record.
Win rate is set mostly by the target: a 0.4R target needs about 71% winners just to break even before costs.
"""
import datetime as dt, itertools, json, os, random, sys, tempfile
from concurrent.futures import ProcessPoolExecutor

import backtest_long, bot, history

START, CHECK = dt.date(2026, 1, 1), dt.date(2026, 9, 1)
MIN_SEARCH, MIN_CHECK, WIN = 40, 15, 60
STOPS, TARGETS = (1.0, 2.0, 3.0), (0.4, 0.6, 0.8, 1.0)       # stop in ATR, target in multiples of the stop


# ---------- signal families: return direction (+1, -1) or None at a bar close ----------
def vwap_fade(day, hist, prior, p):
    c, o, v, a = day[-1][4], day[-1][1], bot.vwap(day), bot.atr(hist)
    if len(day) < 6 or abs(c - v) < p * a:
        return None
    d = -1 if c > v else 1
    return d if (c - o) * d > 0 else None            # the candle has already turned back


def gap_fill(day, hist, prior, p):
    if len(day) != 1 or not prior:
        return None
    gap = day[0][1] - prior[-1][-1][4]
    a = bot.atr(hist)
    return (-1 if gap > 0 else 1) if p * a < abs(gap) < (p + 6) * a else None


def rsi_pullback(day, hist, prior, p):
    if len(day) < 8:
        return None
    moves = [day[i][4] - day[i - 1][4] for i in (-2, -1)]
    total = sum(map(abs, moves))
    if not total:
        return None
    rsi, up = 100 * sum(m for m in moves if m > 0) / total, day[-1][4] > bot.vwap(day)
    return 1 if up and rsi <= p else -1 if not up and rsi >= 100 - p else None


def band_fade(day, hist, prior, p):
    closes = [b[4] for b in hist[-20:]]
    if len(closes) < 20 or len(day) < 3:
        return None
    mean = sum(closes) / 20
    sd = (sum((x - mean) ** 2 for x in closes) / 20) ** 0.5
    c = day[-1][4]
    return -1 if c > mean + p * sd else 1 if c < mean - p * sd else None


def range_break(day, hist, prior, p):
    n = int(p)
    if len(day) <= n or day[-1][0].time() > dt.time(12, 0):
        return None
    hi, lo = max(b[2] for b in day[:n]), min(b[3] for b in day[:n])
    c, before = day[-1][4], day[-2][4]
    return 1 if c > hi >= before else -1 if c < lo <= before else None


def noise_break(day, hist, prior, p):
    if len(day) % 6:
        return None
    b = bot.noise_bounds(day, prior)
    if not b:
        return None
    c, extra = day[-1][4], p * bot.atr(hist)
    return 1 if c > b[0] + extra else -1 if c < b[1] - extra else None


def streak_fade(day, hist, prior, p):
    n = int(p)
    if len(day) < n:
        return None
    colors = {(b[4] > b[1]) - (b[4] < b[1]) for b in day[-n:]}
    return -colors.pop() or None if len(colors) == 1 else None


def failed_break(day, hist, prior, p):
    """Pokes past yesterday's high or low by p ATR, then closes back inside."""
    if not prior or len(day) < 2:
        return None
    hi, lo = max(b[2] for b in prior[-1]), min(b[3] for b in prior[-1])
    _, _, h, l, c, _ = day[-1]
    a = bot.atr(hist)
    return -1 if h > hi + p * a and c < hi else 1 if l < lo - p * a and c > lo else None


def trend_pullback(day, hist, prior, p):
    if len(day) < 12:
        return None
    a, v = bot.atr(hist), bot.vwap(day)
    move = day[-1][4] - day[0][1]
    d = 1 if move > p * a else -1 if move < -p * a else None
    if d is None:
        return None
    _, o, h, l, c, _ = day[-1]
    touched = l <= v if d == 1 else h >= v
    return d if touched and (c - v) * d > 0 and (c - o) * d > 0 else None


def hour_trend(day, hist, prior, p):
    if len(day) != 12:                                # 10:30 only
        return None
    move = day[-1][4] - day[0][1]
    return (1 if move > 0 else -1) if abs(move) > p * bot.atr(hist) else None


FAMILIES = {vwap_fade: (2.0, 3.5), gap_fill: (0.5, 2.0), rsi_pullback: (5, 25), band_fade: (2.0, 2.5),
            range_break: (3, 6), noise_break: (0.0, 1.0), streak_fade: (3, 5), failed_break: (0.0, 0.5),
            trend_pullback: (2.0, 5.0), hour_trend: (1.0, 4.0)}
RULES = [(m, f.__name__, p, s, t) for m in history.SYMBOLS for f, ps in FAMILIES.items()
         for p, s, t in itertools.product(ps, STOPS, TARGETS)]


def register(name, param, stop, target):
    """Wrap a family as a bot strategy under a temporary name."""
    family = globals()[name]
    key = f"{name}|{param}|{stop}|{target}"

    def signal(day, hist, prior, traded):
        if traded >= 2 or day[-1][0].time() >= dt.time(15, 0):
            return None
        d = family(day, hist, prior, param)
        return (d, stop * bot.atr(hist), target) if d else None

    bot.STRATEGIES[key] = signal
    return key


_DATA = {}


def load(market):
    """2026 sessions: HistData proxy, then real futures from Yahoo for days after the proxy ends."""
    if market not in _DATA:
        days = {d: v for d, v in history.load(market).items() if d >= dt.date(2025, 12, 1)}
        path = os.path.join(bot.HERE, f"recent_{market}.csv")
        if os.path.exists(path):
            last = max(days)
            with open(path, encoding="utf-8") as f:
                for line in f:
                    t, *ohlc = line.strip().split(",")
                    t = dt.datetime.fromisoformat(t)
                    if t.date() > last:
                        days.setdefault(t.date(), []).append((t, *map(float, ohlc), 1))
        _DATA[market] = dict(sorted((d, v) for d, v in days.items() if len(v) >= 70))
    return _DATA[market]


def save_recent():
    for m in history.SYMBOLS:
        with open(os.path.join(bot.HERE, f"recent_{m}.csv"), "w", encoding="utf-8") as f:
            for _, bars in sorted(bot.fetch_days(bot.MARKETS[m][0]).items()):
                f.writelines(f"{b[0].isoformat()},{b[1]},{b[2]},{b[3]},{b[4]}\n" for b in bars)


def run(rule, cost=1):
    """Trades (date, R) for one rule over 2026."""
    market, name, param, stop, target = rule
    key = register(name, param, stop, target)
    base = bot.COMMISSION, bot.SLIP_TICKS
    bot.COMMISSION, bot.SLIP_TICKS = base[0] * cost, base[1] * cost
    days = load(market)
    dates, out = list(days), []
    for i, d in enumerate(dates):
        if d < START or i < 5:
            continue
        window = {market: {x: days[x] for x in dates[max(0, i - backtest_long.WINDOW):i + 1]}}
        out += [(d, t["r"]) for t in bot.simulate(d, [(market, key)], window, 1e9)[0]]
    bot.COMMISSION, bot.SLIP_TICKS = base
    return out


def measure(trades):
    return backtest_long.measure(trades)


def good(stats, n):
    return stats["n"] >= n and stats["win"] >= WIN and stats["avg"] > 0


def label(rule):
    m, name, p, s, t = rule
    return f"{m} | {name} {p} | {s} ATR | {t}R"


def main():
    save_recent()
    with ProcessPoolExecutor() as pool:
        results = dict(zip(RULES, pool.map(run, RULES, chunksize=4)))
    search = {k: measure([t for t in v if t[0] < CHECK]) for k, v in results.items()}
    picked = sorted((k for k in RULES if good(search[k], MIN_SEARCH)), key=lambda k: -search[k]["t"])
    check = {k: measure([t for t in results[k] if t[0] >= CHECK]) for k in picked}
    held = [k for k in picked if good(check[k], MIN_CHECK)]
    double = {k: measure(run(k, 2)) for k in held}
    high_win = sum(s["win"] >= WIN and s["n"] >= MIN_SEARCH for s in search.values())
    dates = list(load("MNQ"))
    head = ["| market | rule | stop | target | Jan-Aug n | win% | avgR | t | Sep+ n | win% | avgR | all-year avgR, double costs |",
            "|" + "---|" * 12]

    def row(k):
        a, b = search[k], check[k]
        d = double.get(k, {}).get("avg", "")
        return f"| {label(k)} | {a['n']} | {a['win']} | {a['avg']} | {a['t']} | {b['n']} | {b['win']} | {b['avg']} | {d} |"

    out = ["# High win rate search, 2026 only", "", "PAPER ONLY. A search over one year, so treat every row as unproven.",
           f"Data to {dates[-1]}. {len(RULES)} rules tried. Costs included. One ATR = average 5-minute candle range.", "",
           f"- {high_win} rules won {WIN}%+ in Jan-Aug.",
           f"- {len(picked)} of them also made money.",
           f"- {len(held)} still won {WIN}%+ and made money from September.",
           f"- Share of picked rules that held up: {round(100 * len(held) / len(picked)) if picked else 0}%.", "",
           "## Held up", "", *head, *([row(k) for k in held] or ["| none |" + " |" * 11]), "",
           "## Looked good Jan-Aug, then failed", "", *head,
           *[row(k) for k in picked if k not in held][:25]]
    frozen = os.path.join(bot.HERE, "highwin_picks.json")
    if held and not os.path.exists(frozen):          # frozen once, so later searches cannot swap them
        with open(frozen, "w", encoding="utf-8") as f:
            json.dump(held, f)
    text = "\n".join(out) + "\n"
    os.makedirs(bot.VAULT, exist_ok=True)
    for p in (os.path.join(bot.HERE, "highwin.md"), os.path.join(bot.VAULT, "High win rate 2026.md")):
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


FORWARD = dt.date(2026, 12, 7)


DROP_AFTER = 50


def drop_point(rs):
    """Trade number at which a rule is dropped: first time, from DROP_AFTER trades on, that it is not in profit."""
    return next((i for i, total in enumerate(itertools.accumulate(rs), 1) if i >= DROP_AFTER and total <= 0), None)


def forward(days_by_market=None):
    """Only days from FORWARD on. Recomputed each time from closed bars, so nothing can be edited afterwards.
    shortcut: the free feed keeps about 60 days; store the trades before the forward test is that old."""
    path = os.path.join(bot.HERE, "highwin_picks.json")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        picks = [tuple(r) for r in json.load(f)]
    gone_path = os.path.join(bot.HERE, "highwin_dropped.json")      # a dropped rule never comes back by itself
    gone = {}
    if os.path.exists(gone_path):
        with open(gone_path, encoding="utf-8") as f:
            gone = json.load(f)
    data = days_by_market or {m: bot.fetch_days(bot.MARKETS[m][0]) for m in {r[0] for r in picks}}
    out = ["# High win rate rules: new trades only", "", f"PAPER ONLY. Counting from {FORWARD}. No news filter. "
           "Chosen from a 2026 search, so only this table is evidence.",
           f"A rule is dropped once it has {DROP_AFTER}+ trades and is not in profit.", "",
           "| market | rule | stop | target | trades | win% | avgR | total R | status |", "|" + "---|" * 9]
    for market, name, param, stop, target in picks:
        key = register(name, param, stop, target)
        days = {d: [(*b[:5], 1) for b in v] for d, v in data[market].items()}   # same no-volume form as the search
        dates, rs = list(days), []
        for i, d in enumerate(dates):
            if d < FORWARD:
                continue
            window = {market: {x: days[x] for x in dates[max(0, i - backtest_long.WINDOW):i + 1]}}
            final = i < len(dates) - 1 or days[d][-1][0].time() >= bot.LAST_BAR
            rs += [t["r"] for t in bot.simulate(d, [(market, key)], window, 1e9, final=final)[0]]
        name_ = label((market, name, param, stop, target))
        if name_ not in gone and drop_point(rs):
            gone[name_] = rs[:drop_point(rs)]
        status = "DROPPED" if name_ in gone else "testing"
        rs = gone.get(name_, rs)
        n = len(rs)
        out.append(f"| {label((market, name, param, stop, target))} | {n} | "
                   f"{round(100 * sum(r > 0 for r in rs) / n) if n else '-'} | {round(sum(rs) / n, 3) if n else '-'} | "
                   f"{round(sum(rs), 2)} | {status} |")
    with open(gone_path, "w", encoding="utf-8") as f:
        json.dump(gone, f)
    os.makedirs(bot.VAULT, exist_ok=True)
    with open(os.path.join(bot.VAULT, "High win rate forward.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def test():
    """Trades finished by bar k must be identical when later bars do not exist."""
    random.seed(5)
    days, price, d = {}, 20000.0, dt.date(2026, 3, 2)
    while len(days) < 30:
        if d.weekday() < 5:
            bars, t = [], dt.datetime.combine(d, bot.OPEN, bot.ET)
            price += random.gauss(0, 60)
            while t.time() <= bot.LAST_BAR:
                o, c = price, price + random.gauss(0, 15)
                bars.append((t, o, max(o, c) + random.random() * 8, min(o, c) - random.random() * 8, c, 1))
                price, t = c, t + dt.timedelta(minutes=5)
            days[d] = bars
        d += dt.timedelta(days=1)
    total = {}
    for f, params in FAMILIES.items():
        key = register(f.__name__, params[0], 2.0, 0.6)
        for date in list(days)[-12:]:
            full = bot.simulate(date, [("MNQ", key)], {"MNQ": days}, 1e9)[0]
            for k in (13, 45):
                cut = {"MNQ": {**{x: v for x, v in days.items() if x < date}, date: days[date][:k]}}
                part = bot.simulate(date, [("MNQ", key)], cut, 1e9, final=False)[0]
                assert part == full[:len(part)], (f.__name__, date, k)
            total[f.__name__] = total.get(f.__name__, 0) + len(full)
    assert sum(total.values()) > 50, total
    # forward table: counts only days from FORWARD, written from a frozen pick list
    global FORWARD
    bot.HERE, bot.VAULT, FORWARD = tempfile.mkdtemp(), tempfile.mkdtemp(), list(days)[-3]
    with open(os.path.join(bot.HERE, "highwin_picks.json"), "w") as f:
        json.dump([["MNQ", "streak_fade", 3, 2.0, 0.6]], f)
    forward({"MNQ": days})
    note = open(os.path.join(bot.VAULT, "High win rate forward.md")).read()
    n = int(note.splitlines()[-1].split("|")[5])
    assert 0 < n <= 6 and note.splitlines()[-1].endswith("testing |"), note
    assert drop_point([-1.0] * 60) == 50 and drop_point([1.0] * 60) is None and drop_point([-1.0] * 49) is None
    assert drop_point([1.0] * 50 + [-1.0] * 60) == 100
    global DROP_AFTER
    DROP_AFTER = 1
    with open(os.path.join(bot.HERE, "highwin_picks.json"), "w") as f:
        json.dump([["MNQ", "streak_fade", 3, 2.0, 0.6], ["MNQ", "streak_fade", 3, 3.0, 0.4]], f)
    with open(os.path.join(bot.HERE, "highwin_dropped.json"), "w") as f:
        json.dump({label(("MNQ", "streak_fade", 3, 2.0, 0.6)): [-1.0]}, f)
    forward({"MNQ": days})                              # a dropped rule keeps its record and stays dropped
    note = open(os.path.join(bot.VAULT, "High win rate forward.md")).read()
    assert "| 1 | 0 | -1.0 | -1.0 | DROPPED |" in note, note
    print("no look-ahead ok", total)


if __name__ == "__main__":
    {"test": test, "forward": forward}.get((sys.argv[1:] or [""])[0], main)()
