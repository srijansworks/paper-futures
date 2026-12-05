"""Long intraday history from HistData (free; CFD/spot proxies for MNQ, MES, MGC; no volume, no Russell).

python3 history.py download     writes history/<market>_<period>.csv (5-minute, regular session, ET)

Only numbers parsed from the downloaded zip are written to disk; nothing downloaded is executed.
"""
import csv, datetime as dt, glob, http.cookiejar, io, os, re, sys, time, urllib.parse, urllib.request, zipfile
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "history")
SYMBOLS = {"MNQ": "nsxusd", "MES": "spxusd", "MGC": "xauusd"}
ET = ZoneInfo("America/New_York")


def to_5m(lines):
    """1-minute 'YYYYMMDD HHMMSS;o;h;l;c;v' lines to {ET 5-minute start: [o, h, l, c, n]} in 09:30-15:55."""
    bars = {}
    for line in lines:
        stamp, o, h, l, c, _ = line.split(";")
        t = dt.datetime.strptime(stamp, "%Y%m%d %H%M%S").replace(tzinfo=ET)      # New York local time (checked against live data)
        if not dt.time(9, 30) <= t.time() < dt.time(15, 55):
            continue
        key = t.replace(minute=t.minute - t.minute % 5, second=0)
        o, h, l, c = float(o), float(h), float(l), float(c)
        b = bars.get(key)
        if b is None:
            bars[key] = [o, h, l, c, 1]
        else:
            b[1], b[2], b[3], b[4] = max(b[1], h), min(b[2], l), c, b[4] + 1
    return bars


def fetch_zip(symbol, year, month=None):
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", "Mozilla/5.0")]
    page = (f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{symbol}/{year}"
            + (f"/{month}" if month else ""))
    html = op.open(page, timeout=60).read().decode("utf-8", "replace")
    form = {}
    for k in ("tk", "date", "datemonth", "platform", "timeframe", "fxpair"):
        m = re.search(r'id="%s" value="([^"]*)"' % k, html)
        if not m:
            raise ValueError("no download form")
        form[k] = m.group(1)
    req = urllib.request.Request("https://www.histdata.com/get.php", urllib.parse.urlencode(form).encode(),
                                 {"Referer": page, "Content-Type": "application/x-www-form-urlencoded"})
    z = zipfile.ZipFile(io.BytesIO(op.open(req, timeout=180).read()))
    name = next(n for n in z.namelist() if n.endswith(".csv"))
    return z.read(name).decode("ascii").splitlines()


def download(first=2012):
    os.makedirs(OUT, exist_ok=True)
    now = dt.date.today()
    periods = [(y, None) for y in range(first, now.year)] + [(now.year, m) for m in range(1, now.month + 1)]
    for market, symbol in SYMBOLS.items():
        for year, month in periods:
            path = os.path.join(OUT, f"{market}_{year}{f'{month:02d}' if month else ''}.csv")
            if os.path.exists(path):
                continue
            try:
                bars = to_5m(fetch_zip(symbol, year, month))
            except Exception as e:
                print(market, year, month or "", "unavailable:", type(e).__name__, e, flush=True)
                continue
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([t.isoformat(), *b] for t, b in sorted(bars.items()))
            print(market, year, month or "", len(bars), "bars", flush=True)
            time.sleep(1)


def load(market):
    """{date: [(datetime, o, h, l, c, v)]}, full sessions only. v is 1: VWAP becomes the mean typical price."""
    days = {}
    for path in sorted(glob.glob(os.path.join(OUT, f"{market}_*.csv"))):
        with open(path, encoding="utf-8") as f:
            for t, o, h, l, c, _ in csv.reader(f):
                t = dt.datetime.fromisoformat(t).astimezone(ET)
                days.setdefault(t.date(), {})[t] = (t, float(o), float(h), float(l), float(c), 1)
    return {d: [b for _, b in sorted(v.items())] for d, v in sorted(days.items())
            if len(v) >= 70 and min(v).time() == dt.time(9, 30)}


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    else:
        sample = to_5m(["20230103 093000;1;2;0.5;1.5;0", "20230103 093100;1.5;3;1;2.5;0", "20230103 083000;7;7;7;7;0",
                        "20230703 093000;9;9;9;9;0"])
        keys = sorted(sample)
        assert keys[0].time() == dt.time(9, 30) and sample[keys[0]] == [1, 3, 0.5, 2.5, 2], sample
        assert len(keys) == 2 and keys[1].time() == dt.time(9, 30), keys       # same clock in summer
        print("history self-check ok")
