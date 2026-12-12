import time

from stocksense.data.updater import RAW_DIR, download, file_name, get_symbols, last_done_day

START = "2010-01-01"
LATE_STARTS = {"NESTLEIND.NS": "2010-01-08"}

def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cutoff = last_done_day()
    failed = []
    for symbol in get_symbols():
        path = RAW_DIR / file_name(symbol)
        if path.exists():
            print(f"SKIP    {symbol} (already downloaded)")
            continue
        df = download(symbol, LATE_STARTS.get(symbol, START), cutoff)
        if df.empty:
            failed.append(symbol)
            print(f"FAILED  {symbol}")
        else:
            df.to_parquet(path)
            print(f"OK      {symbol}: {len(df)} rows, {df.index[0].date()} to {df.index[-1].date()}")
        time.sleep(0.5)
    print(f"\nDone. Failed: {failed if failed else 'none'}")


if __name__ == "__main__":
    main()