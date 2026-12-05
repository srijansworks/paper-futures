import csv, datetime as dt, json, os, random, tempfile
import bot, sessions

bot.VAULT = tempfile.mkdtemp()                    # tests never write into the real vault
bot.HERE = tempfile.mkdtemp()
bot.LEDGER = os.path.join(bot.HERE, "ledger.csv")
sessions.ask = lambda prompt: "stub review"


def et(*a):
    return dt.datetime(*a, tzinfo=bot.ET)


# window mapping: Sunday evening is Monday's Asia session; Friday evening and off-hours are dropped
assert sessions.moved(et(2026, 12, 6, 19, 0), "asia") == et(2026, 12, 7, 9, 30)
assert sessions.moved(et(2026, 12, 7, 3, 0), "london") == et(2026, 12, 7, 9, 30)
assert sessions.moved(et(2026, 12, 4, 19, 0), "asia") is None
assert sessions.moved(et(2026, 12, 7, 9, 30), "london") is None
assert sessions.clock(dt.date(2026, 12, 7), "09:30", "asia") == "19:00"
line = list(sessions.shift_lines(["20261206 190000;1;2;0;1;0"], sessions.SESSIONS["asia"]))
assert line == ["20261207 093000;1;2;0;1;0"], line
assert not sessions.ended(dt.date(2026, 12, 7), "london", et(2026, 12, 7, 9, 0))
assert sessions.ended(dt.date(2026, 12, 7), "london", et(2026, 12, 7, 9, 45))

# autopsy words
bars = [(et(2026, 12, 7, 9, 35), 100, 112, 99, 90, 1)]
t = {"entry_time": "09:35", "exit_time": "09:35", "entry": 100, "dir": 1, "stop_pts": 10, "r": -1, "why": "stop"}
assert sessions.autopsy(t, bars).startswith("was up 1.2R")
assert sessions.autopsy(dict(t, dir=-1), bars) == "stopped out almost at once"

# a whole forward day: trades once, one review note, no duplicates on the next run
random.seed(3)
day, price, data = dt.date(2026, 12, 7), 20000.0, {}
dates = [d for d in (dt.date(2026, 11, 9) + dt.timedelta(i) for i in range(29)) if d.weekday() < 5]
for s in sessions.SESSIONS:
    data[s] = {}
    for m in sessions.history.SYMBOLS:
        data[s][m] = {}
        for d in dates:
            bars, w = [], dt.datetime.combine(d, bot.OPEN, bot.ET)
            while w.time() <= bot.LAST_BAR:
                o, c = price, price + random.gauss(0, 15)
                bars.append((w, o, max(o, c) + 4, min(o, c) - 4, c, 100))
                price, w = c, w + dt.timedelta(minutes=5)
            data[s][m][d] = bars
sessions.fetch = lambda now: data
bot.news_events = lambda d: []
json.dump({s: [["MNQ", "vwap_cross"]] for s in sessions.SESSIONS}, open(sessions.here("sessions_watch.json"), "w"))
sessions.tick(et(2026, 12, 7, 18, 0))
n = len(sessions.session_ledger())
sessions.tick(et(2026, 12, 7, 18, 5))
assert n > 0 and len(sessions.session_ledger()) == n, n
note = open(os.path.join(bot.VAULT, "05 Reviews", "2026-12-07.md"), encoding="utf-8").read()
assert "stub review" in note and note.count("| sessions |") == n, note
assert os.path.exists(os.path.join(bot.VAULT, "00 Sessions.md"))
print("session tests passed;", n, "synthetic trades")
