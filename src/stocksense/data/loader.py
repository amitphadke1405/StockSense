from pathlib import Path

import pandas as pd

# The repo's main folder. This file lives at src/stocksense/data/loader.py,
# so we go 3 folders up to reach the main folder.
PROJECT_FOLDER = Path(__file__).resolve().parents[3]
RAW_DATA_FOLDER = PROJECT_FOLDER / "data" / "raw"

# Yahoo's column names  to  my simple names
COLUMN_NAME_MAP = {
    "Open": "open_price",
    "High": "high_price",
    "Low": "low_price",
    "Close": "close_price",
    "Adj Close": "adjusted_close_price",
    "Volume": "volume",
}


def raw_file_path_for(stock_symbol: str) -> Path:
    # Where the downloaded file for this stock is saved.

    # This must follow the same naming rule as scripts/download_data.py.
    # Example: "RELIANCE.NS" -> data/raw/RELIANCE_NS.parquet
    # 
    file_name = stock_symbol.replace("^", "").replace(".", "_").replace("&", "_")
    return RAW_DATA_FOLDER / f"{file_name}.parquet"


def load_prices(stock_symbol: str) -> pd.DataFrame:
    # Load one stock's daily prices in StockSense's standard format.

    # Pass the Yahoo symbol, like "RELIANCE.NS" or "^NSEI".
    # 
    file_path = raw_file_path_for(stock_symbol)
    if not file_path.exists():
        raise FileNotFoundError(
            f"No downloaded data found for {stock_symbol}. "
            "Run scripts/download_data.py first."
        )

    raw_prices = pd.read_parquet(file_path)

    # Rename Yahoo's columns to mine, and drop the ones we don't use
    # (Dividends and Stock Splits).
    prices = raw_prices.rename(columns=COLUMN_NAME_MAP)
    prices = prices[list(COLUMN_NAME_MAP.values())]

    # Make sure the oldest day comes first.
    prices = prices.sort_index()
    return prices