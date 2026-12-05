import time
from pathlib import Path

import pandas as pd
import yfinance as yf

RAW_DIR = Path("data/raw")
UNIVERSE_FILE = Path("config/universe.txt")
START = "2010-01-01"
INDEX = "^NSEI"  # Nifty 50 index,benchmark


def file_name(symbol: str) -> str:
    return symbol.replace("^", "").replace(".", "_").replace("&", "_") + ".parquet"


def download_one(symbol: str) -> pd.DataFrame | None:
    df = yf.Ticker(symbol).history(start=START, auto_adjust=False)
    if df.empty:
        return None
    df.index = df.index.tz_localize(None).normalize()
    df.index.name = "date"
    return df


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stocks = [s.strip() for s in UNIVERSE_FILE.read_text().splitlines() if s.strip()]
    symbols = [f"{s}.NS" for s in stocks] + [INDEX]
    failed = []
    for sym in symbols:
        path = RAW_DIR / file_name(sym)
        if path.exists():
            print(f"SKIP    {sym} (already downloaded)")
            continue
        df = download_one(sym)
        if df is None:
            failed.append(sym)
            print(f"FAILED  {sym}")
        else:
            df.to_parquet(path)
            print(f"OK      {sym}: {len(df)} rows, {df.index[0].date()} to {df.index[-1].date()}")
        time.sleep(0.5)
    print(f"\nDone. Failed: {failed if failed else 'none'}")


if __name__ == "__main__":
    main()