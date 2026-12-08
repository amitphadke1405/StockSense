# updater.py - brings the raw price files up to the latest completed trading day
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

RAW_DIR = Path("data/raw")
UNIVERSE_FILE = Path("config/universe.txt")
INDEX = "^NSEI"
PRICE_COLUMNS = ["Open", "High", "Low", "Close", "Adj Close"]

def drop_blank(df):
    return df.dropna(subset=PRICE_COLUMNS)

def file_name(symbol):
    return symbol.replace("^", "").replace(".", "_").replace("&", "_") + ".parquet"


def get_symbols():
    stocks = [s.strip() for s in UNIVERSE_FILE.read_text().splitlines() if s.strip()]
    return [f"{s}.NS" for s in stocks] + [INDEX]


def last_done_day():
    # india time = utc + 5:30
    now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    day = now.date()
    # market closes 3:30 pm, wait till 4 pm so the last candle is final
    if now.hour < 16:
        day = day - timedelta(days=1)
    return pd.Timestamp(day)


def download(symbol, start, end):
    # yfinance treats the end date as exclusive, so adding one day
    df = yf.Ticker(symbol).history(start=start, end=end + pd.Timedelta(days=1),auto_adjust=False)
    if df.empty:
        return df
    df.index = df.index.tz_localize(None).normalize()
    df.index.name = "date"
    return drop_blank(df)


def prices_changed(old_row, new_row):
    # Close changes on splits/bonus, Adj Close changes on dividends too
    for col in ["Close", "Adj Close"]:
        if col in old_row.index and col in new_row.index:
            if abs(new_row[col] / old_row[col] - 1) > 0.001:
                return True
    return False


def rows_ok(new, last_close):
    prices = new[["Open", "High", "Low", "Close"]]
    if (prices <= 0).any().any():
        return False
    if (new["High"] < new["Low"]).any():
        return False
    closes = pd.concat([pd.Series([last_close]), new["Close"]], ignore_index=True)
    jumps = closes.pct_change().abs().dropna()
    return bool((jumps < 0.40).all())


def redo_full(symbol, path, first_day, cutoff):
    # old history is stale, fetch everything again from the same first day
    full = download(symbol, first_day, cutoff)
    if full.empty:
        return "FAILED: full download was empty"
    full.to_parquet(path)
    return f"re-downloaded full history ({len(full)} rows)"


def update_one(symbol):
    path = RAW_DIR / file_name(symbol)
    if not path.exists():
        return "MISSING: run download_data.py first"

    old = pd.read_parquet(path)
    cutoff = last_done_day()
    last = old.index.max()
    if last >= cutoff:
        return "already up to date"

    # start from the last stored day so one row overlaps for the comparison
    new = download(symbol, last, cutoff)
    if new.empty:
        return "no new trading days"

    if last in new.index and prices_changed(old.loc[last], new.loc[last]):
        return redo_full(symbol, path, old.index.min(), cutoff)

    fresh = new[new.index > last]
    if fresh.empty:
        return "no new trading days"

    if not rows_ok(fresh, old["Close"].iloc[-1]):
        return "SKIPPED: new data failed the checks"

    joined = pd.concat([old, fresh[old.columns]])
    joined = joined[~joined.index.duplicated(keep="last")].sort_index()
    joined.to_parquet(path)
    return f"added {len(fresh)} new days"


def update_all():
    symbols = get_symbols()
    results = {}
    for symbol in symbols:
        try:
            results[symbol] = update_one(symbol)
        except Exception as err:
            results[symbol] = f"ERROR: {err}"
        time.sleep(0.3)

    changed = [s for s, r in results.items() if r.startswith(("added", "re-downloaded"))]
    bad = {s: r for s, r in results.items()
           if r.startswith(("SKIPPED", "ERROR", "FAILED", "MISSING"))}
    print(f"checked {len(symbols)} files, updated {len(changed)}, problems {len(bad)}")
    for s, r in bad.items():
        print(f"  {s}: {r}")
    return results


if __name__ == "__main__":
    update_all()