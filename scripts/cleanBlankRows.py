from pathlib import Path

import pandas as pd

for path in sorted(Path("data/raw").glob("*.parquet")):
    df = pd.read_parquet(path)
    clean = df.dropna(subset=["Open", "High", "Low", "Close", "Adj Close"])
    if len(clean) < len(df):
        clean.to_parquet(path)
        print(path.name, "removed", len(df) - len(clean), "row")