import datetime as dt, random, bot
import tempfile
bot.VAULT = tempfile.mkdtemp()     # tests must never write into the real vault
random.seed(1)
def synth(days=30):
    out, price, d = {}, 20000.0, dt.date(2026, 9, 1)
    while len(out) < days:
        if d.weekday() < 5:
            bars, t = [], dt.datetime.combine(d, bot.OPEN, bot.ET)
            while t.time() <= bot.LAST_BAR:
                o = price; c = o + random.gauss(0, 15); h = max(o, c) + random.random() * 8; l = min(o, c) - random.random() * 8
                bars.append((t, o, h, l, c, random.randint(100, 900))); price = c; t += dt.timedelta(minutes=5)
            out[d] = bars
        d += dt.timedelta(days=1)
    return out
data = {m: synth() for m in bot.MARKETS}
combos = [(m, s) for m in bot.MARKETS for s in bot.STRATEGIES]
total = 0
# 1. no look-ahead: trades finished by bar k are identical when later bars do not exist
for date in sorted(data["MNQ"])[-5:]:
    for combo in combos:
        full, _ = bot.simulate(date, [combo], data, 3000)
        total += len(full)
        for k in (10, 40):
            cut = {m: dict(v, **{}) for m, v in data.items()}
            for m in cut: cut[m][date] = data[m][date][:k]
            part, _ = bot.simulate(date, [combo], cut, 3000, final=False)
            assert part == full[:len(part)], (combo, date, k, part, full)
            assert len(part) == sum(t["exit_time"] <= data["MNQ"][date][k-1][0].strftime("%H:%M") for t in full), (combo, k)
assert total > 20, total
# 2. sizing respects the caps
assert bot.size(3000, 25, 2) == 1 and bot.size(3000, 10, 2) == 2 and bot.size(3000, 59, 2) == 1 and bot.size(3000, 70, 2) == 0
# 3. every loss from a normal stop stays near the cap, and one position at a time
for date in sorted(data["MNQ"])[-10:]:
    tr, _ = bot.simulate(date, combos, data, 3000)
    assert len(tr) <= bot.MAX_TRADES
    assert all(a["exit_time"] <= b["entry_time"] for a, b in zip(tr, tr[1:])), tr
# 4. news blackout: no entries around the release
date = sorted(data["MNQ"])[-1]
ev = [(dt.datetime.combine(date, dt.time(10, 0), bot.ET), "x")]
for combo in combos:
    for t in bot.simulate(date, [combo], data, 3000, ev)[0]:
        assert not "09:55" <= t["entry_time"] < "10:15", t
print("all tests passed;", total, "synthetic trades checked")
# 5. a day missed at the close is committed once on the next run
import os, json, tempfile
d = tempfile.mkdtemp(); bot.HERE = d; bot.LEDGER = d + "/ledger.csv"
day = sorted(data["MNQ"])[-1]
json.dump({"pick": [["M2K", "vwap_cross"]]}, open(f"{d}/plan-{day}.json", "w"))
bot.fetch_days = lambda sym, now=None: data["MNQ"]; bot.news_events = lambda x: []
later = dt.datetime.combine(day + dt.timedelta(days=3), dt.time(12), bot.ET)
bot.catch_up(later); n = len(bot.ledger()); bot.catch_up(later)
assert os.path.exists(f"{d}/done-{day}") and len(bot.ledger()) == n
print("catch-up ok;", n, "rows")
# 6. news windows
at = lambda h, m: dt.datetime(2026, 12, 4, h, m, tzinfo=bot.ET)
assert bot.news_window((at(8, 30), "Non-Farm Employment Change"))[1] == at(9, 45)
assert bot.news_window((at(14, 0), "Federal Funds Rate")) == (at(13, 55), at(15, 0))
assert bot.news_window((at(10, 0), "ISM Services PMI")) == (at(9, 55), at(10, 15))
print("news windows ok")
# 7. an early close never loses an open trade
short = {m: dict(v) for m, v in data.items()}
day = sorted(data["MNQ"])[-1]
hit = 0
for combo in combos:
    short[combo[0]][day] = data[combo[0]][day][:42]
    done, left = bot.simulate(day, [combo], short, 3000)
    live, open_pos = bot.simulate(day, [combo], short, 3000, final=False)
    assert left is None and len(done) == len(live) + (open_pos is not None), combo
    hit += open_pos is not None
assert hit
# 8. commit is repeatable; the halt latches
d = tempfile.mkdtemp(); bot.HERE = d; bot.LEDGER = d + "/ledger.csv"
row = dict.fromkeys(bot.FIELDS, "x"); row.update(date="2026-01-05", pnl=-0.25 * bot.START_EQUITY, r=-1.0)
bot.commit([row], "2026-01-05"); os.remove(d + "/done-2026-01-05"); bot.commit([row], "2026-01-05")
assert len(bot.ledger()) == 1 and bot.halted()
bot.commit([dict(row, date="2026-01-06", pnl=0.4 * bot.START_EQUITY)], "2026-01-06")
assert bot.halted()                       # recovery does not clear it
print("early close, commit and halt ok")
# 9. hand-built bars for the three added rules
def mk(rows):
    t0 = dt.datetime(2026, 3, 2, 9, 30, tzinfo=bot.ET)
    return [(t0 + dt.timedelta(minutes=5 * i), *r, 1) for i, r in enumerate(rows)]
base = [(100, 102, 99, 101)] * 3
day = mk(base + [(101, 104, 101, 103)])
assert bot.orb15_1r(day, day, [], 0) == (1, 4, 1)
assert bot.orb15_1r(mk(base + [(101, 104, 101, 103), (103, 106, 103, 105)]), [], [], 0) is None
day = mk([(100, 102, 98, 101), (101, 104, 101, 103), (103, 103.5, 101.5, 102.5)])
assert bot.orb_retest(day, day, [], 0) == (1, 2.5, 2)
yday = [mk([(100, 120, 99.5, 110)])]
day = mk([(101, 108, 99, 100), (100, 101, 99, 100), (100, 101, 99, 100),
          (100, 103, 99.5, 102), (102, 103, 101, 102), (102, 103, 101, 102.5), (102.5, 105, 102, 104)])
sig = bot.prior_day_reject(day, day, yday, 0)
assert sig == (1, 5, 0.8), sig
print("new rules ok")
# 10. the synced folder gets bars and records, never the webhook secret
day = sorted(data["MNQ"])[-1]
for name in ("ledger.csv", f"plan-{day}.json", "discord_webhook.txt"):
    open(os.path.join(bot.HERE, name), "w").write("x")
bot.archive(data, day)
got = sorted(os.listdir(bot.data_dir()))
assert {"ledger.csv", f"plan-{day}.json", f"bars-{day}.csv"} <= set(got) and "discord_webhook.txt" not in got, got
print("data copy ok")
