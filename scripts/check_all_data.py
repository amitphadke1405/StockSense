from stocksense.data.loader import PROJECT_FOLDER, load_prices
from stocksense.data.validators import find_all_problems

UNIVERSE_FILE = PROJECT_FOLDER / "config" / "universe.txt"
INDEX_SYMBOL = "^NSEI"


def main() -> None:
    stock_names = [line.strip() for line in UNIVERSE_FILE.read_text().splitlines() if line.strip()]
    symbols = [f"{name}.NS" for name in stock_names] + [INDEX_SYMBOL]

    stocks_with_problems = 0
    for symbol in symbols:
        try:
            prices = load_prices(symbol)
        except FileNotFoundError:
            print(f"MISSING  {symbol} (not downloaded)")
            continue

        problems = find_all_problems(prices)
        if problems:
            stocks_with_problems += 1
            print(f"PROBLEMS {symbol}")
            for problem in problems:
                print(f"           - {problem}")

    print(f"\nChecked {len(symbols)} symbols, {stocks_with_problems} had problems.")


if __name__ == "__main__":
    main()