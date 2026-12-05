"""Blind replay viewer. python3 viewer.py  ->  viewer.html (one file, works offline). PAPER ONLY.

No look-ahead by construction: for bar k the engine is run on a data set that ENDS at bar k, and the
page only shows what that run produced. Later bars are not in the input.
"""
import datetime as dt, json, os, random

import backtest_long, bot, history

SEED, SAMPLES = 2026, 15           # fixed seed: the sample days are not hand-picked
HELD_OUT = dt.date(2021, 1, 1)     # noise_area is the only MNQ rule positive on data before this date


def hm(t):
    return f"{t:%H:%M}"


def blind(date, days, combos, events):
    """Run the engine once per bar on truncated data. Returns (steps, closed trades, number of runs)."""
    past = {d: v for d, v in days.items() if d < date}
    steps, seen_entry, seen_exit, closed = [], set(), 0, []
    for k in range(1, len(days[date]) + 1):
        cut = {"MNQ": {**past, date: days[date][:k]}}
        trades, pos = bot.simulate(date, combos, cut, bot.START_EQUITY, events, final=k == len(days[date]))
        assert trades[:len(closed)] == closed, f"{date} bar {k}: an earlier trade changed"
        for t in trades[len(closed):] + ([pos] if pos else []):
            key = (t["entry_time"], t["strategy"])
            if key not in seen_entry:
                seen_entry.add(key)
                steps.append({"k": k, "type": "entry", "time": t["entry_time"], "price": t["entry"], "dir": t["dir"],
                              "rule": t["strategy"], "stop": t["stop"], "target": t["target"], "qty": t["qty"]})
        for t in trades[len(closed):]:
            steps.append({"k": k, "type": "exit", "time": t["exit_time"], "price": t["exit"], "dir": t["dir"],
                          "rule": t["strategy"], "why": t["why"], "pnl": t["pnl"], "r": t["r"],
                          "from": t["entry_time"], "entry": t["entry"]})
        closed = trades
    whole, _ = bot.simulate(date, combos, {"MNQ": {**past, date: days[date]}}, bot.START_EQUITY, events)
    assert closed == whole, f"{date}: bar-by-bar result differs from the full-day run"
    return steps, closed, len(days[date])


def explain(step, bars, prior, orb):
    """One trade event in everyday words, using only candles up to the decision."""
    i = next(n for n, b in enumerate(bars) if hm(b[0]) == step["time"])
    seen, last = bars[:i], bars[i - 1]          # the decision is made on the candle before the fill
    close, at, long = last[4], hm(last[0]), step["dir"] > 0
    money = lambda v: f"{v:,.2f}"
    if step["type"] == "entry":
        verb = "BOUGHT, betting the price will rise," if long else "SOLD SHORT, betting the price will fall,"
        if step["rule"] == "orb15_1r":
            level = orb[0] if long else orb[1]
            why = (f"In the first 15 minutes the price stayed between {money(orb[1])} and {money(orb[0])}. "
                   f"The {at} candle was the first to finish {'above' if long else 'below'} that box, at {money(close)} "
                   f"({money(abs(close - level))} points past the edge). A break like that is the signal.")
        else:
            upper, lower = bot.noise_bounds(seen, prior)
            level = upper if long else lower
            why = (f"Every half hour the bot asks if the price has moved further than it usually has by this time of day. "
                   f"The {at} candle finished at {money(close)}, {'above' if long else 'below'} the usual limit of "
                   f"{money(level)} by {money(abs(close - level))} points.")
        goal = (f"Profit goal: {money(step['target'])}." if step["target"]
                else "No fixed profit goal: it stays in while the move holds.")
        return (f"The bot {verb} at {money(step['price'])}. {why} Safety exit (stop): {money(step['stop'])}. {goal}")
    result = f"{'Won' if step['pnl'] > 0 else 'Lost'} ${abs(step['pnl']):,.2f} on paper after fees."
    if step["why"] == "target":
        why = "The price reached the profit goal set when the trade opened, so the bot took the money."
    elif step["why"] == "stop":
        why = "The price went the wrong way and hit the safety exit, so the bot cut the loss."
    elif step["why"] == "end of day":
        why = "Neither the goal nor the safety exit was hit. The bot never holds overnight, so it closed at the end of the day."
    elif step["why"] == "news":
        why = "A major news release was due, so the bot got out first."
    else:
        why = (f"At the half-hour check the {at} candle had slipped back to {money(close)}, inside the line that "
               f"showed the move was still strong. The reason for the trade was gone, so it left.")
    return f"The bot closed the trade at {money(step['price'])}. {why} {result}"


def one_day(date, days, combos, events, **extra):
    bars = days[date]
    prior = [v for d, v in days.items() if d < date]
    steps, trades, runs = blind(date, days, combos, events)
    opening = [max(b[2] for b in bars[:3]), min(b[3] for b in bars[:3])]
    for n, step in enumerate(steps, 1):
        step["n"], step["say"] = n, explain(step, bars, prior, opening)
    band = None
    if any(s == "noise_area" for _, s in combos):
        band = [bot.noise_bounds(bars[:k], prior) for k in range(1, len(bars) + 1)]
    return {"date": str(date), "bars": [[hm(b[0]), *b[1:5]] for b in bars], "steps": steps, "band": band,
            "orb": [max(b[2] for b in bars[:3]), min(b[3] for b in bars[:3])]
            if any(s == "orb15_1r" for _, s in combos) else None,
            "rules": [s for _, s in combos], "runs": runs, "trades": len(trades),
            "r": round(sum(t["r"] for t in trades), 2), "pnl": round(sum(t["pnl"] for t in trades), 2), **extra}


def window(days, date, n=backtest_long.WINDOW):
    keys = list(days)
    i = keys.index(date)
    return {d: days[d] for d in keys[max(0, i - n):i + 1]}


def calendar_week(date=None):
    """The calendar saved for that day, else the newest one, and the days it covers."""
    files = sorted(f for f in os.listdir(bot.HERE) if f.startswith("calendar-"))
    name = f"calendar-{date}.json"
    path = os.path.join(bot.HERE, name if name in files else files[-1])
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    covered = {dt.datetime.fromisoformat(e["date"]).astimezone(bot.ET).date() for e in raw}
    high = [(dt.datetime.fromisoformat(e["date"]).astimezone(bot.ET), e["title"])
            for e in raw if e["country"] == "USD" and e["impact"] == "High"]
    fetched = dt.datetime.fromtimestamp(os.path.getmtime(path), bot.PT)
    return raw, covered, high, f"{fetched:%a %b %d, %H:%M PT}"


def week_days():
    covered = calendar_week()[1]
    live = bot.fetch_days(bot.MARKETS["MNQ"][0])
    out = []
    for date in sorted(d for d in covered if d in live):
        raw, _, high, fetched = calendar_week(date)
        events = [e for e in high if e[0].date() == date]
        scan = [[hm(t), e["country"], e["impact"], e["title"], e["country"] == "USD" and e["impact"] == "High"]
                for e in raw for t in [dt.datetime.fromisoformat(e["date"]).astimezone(bot.ET)] if t.date() == date]
        plan_path = os.path.join(bot.HERE, f"plan-{date}.json")
        combos, note, recorded = list(bot.ROSTER), "No plan was saved before this day, so code takes both rules.", False
        if os.path.exists(plan_path):
            with open(plan_path, encoding="utf-8") as f:
                plan = json.load(f)
            if not plan["late"]:
                combos, recorded = [tuple(p) for p in plan["pick"]], True
                note = f"Claude's plan, saved {plan['made']}, before the open: {plan['reason']}"
        day = one_day(date, window(live, date), combos, events, source="Real Nasdaq futures (NQ=F, Yahoo)",
                      kind="week", note=note, recorded=recorded,
                      calendar={"fetched": fetched, "total": len(raw), "scan": scan,
                                "rows": [[hm(t), n, *map(hm, bot.news_window((t, n)))] for t, n in events]})
        booked = [t for t in bot.ledger() if t["date"] == str(date)]
        if booked:     # the live record and the replay must agree
            day["live"] = round(sum(float(t["pnl"]) for t in booked), 2)
        out.append(day)
    return out


def sample_days():
    days = history.load("MNQ")
    keys = list(days)
    pool = [d for i, d in enumerate(keys) if d >= HELD_OUT and i >= backtest_long.WINDOW]
    return [one_day(d, window(days, d), [("MNQ", "noise_area")], [], source="Nasdaq CFD proxy (HistData)",
                    kind="sample", note="Rule chosen using only data before 2021. Claude is not used on past days, "
                    "because it may already know what happened.", recorded=False, calendar=None)
            for d in sorted(random.Random(SEED).sample(pool, SAMPLES))]


def scorecard():
    trades = [(d, r) for d, r in backtest_long.run(("MNQ", "noise_area"))[1] if d >= HELD_OUT]
    after = backtest_long.measure(trades)
    before = backtest_long.measure([t for t in backtest_long.run(("MNQ", "noise_area"))[1] if t[0] < HELD_OUT])
    total, curve = 0.0, []
    for d, r in trades:
        total += r
        curve.append([str(d), round(total, 2)])
    rs = [r for _, r in trades]
    return {"curve": curve, "n": after["n"], "win": after["win"], "avg": after["avg"], "total": round(total),
            "dd": after["dd"], "worst": min(rs), "before_avg": before["avg"], "before_t": before["t"]}


def main():
    data = {"days": week_days() + sample_days(), "score": scorecard(), "seed": SEED,
            "built": f"{dt.datetime.now(bot.PT):%Y-%m-%d %H:%M PT}"}
    with open(os.path.join(bot.HERE, "viewer_template.html"), encoding="utf-8") as f:
        page = f.read()
    blob = json.dumps(data).replace("</", "<\\/")       # calendar titles are outside text
    with open(os.path.join(bot.HERE, "viewer.html"), "w", encoding="utf-8") as f:
        f.write(page.replace("/*DATA*/null", blob))
    for d in data["days"]:
        print(d["kind"], d["date"], "trades", d["trades"], "R", d["r"], "pnl", d["pnl"], "live", d.get("live", "-"))
    print("engine runs on truncated data:", sum(d["runs"] for d in data["days"]))
    print({k: v for k, v in data["score"].items() if k != "curve"})


if __name__ == "__main__":
    main()
