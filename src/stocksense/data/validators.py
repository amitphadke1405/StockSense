import pandas as pd

# A stock moving more than 40% in a single day is very rare. flag it for a human to look at.
BIGGEST_NORMAL_DAILY_MOVE = 0.40

# Weekends and holidays make breaks of 4-5 days normal. More than 7 days looks suspicious.
LONGEST_NORMAL_BREAK_IN_DAYS = 7

PRICE_COLUMNS = [
    "open_price",
    "high_price",
    "low_price",
    "close_price",
    "adjusted_close_price",
]


def check_for_duplicate_dates(prices: pd.DataFrame) -> list[str]:
    repeated_dates = prices.index[prices.index.duplicated()]
    if len(repeated_dates) == 0:
        return []
    return [
        f"{len(repeated_dates)} dates appear more than once "
        f"(first one: {repeated_dates[0].date()})"
    ]


def check_dates_are_increasing(prices: pd.DataFrame) -> list[str]:
    if prices.index.is_monotonic_increasing:
        return []
    return ["dates are not in increasing order"]


def check_for_long_gaps(prices: pd.DataFrame) -> list[str]:
    days_between_rows = prices.index.to_series().diff().dt.days
    long_breaks = days_between_rows[days_between_rows > LONGEST_NORMAL_BREAK_IN_DAYS]
    if long_breaks.empty:
        return []
    longest_break_end = long_breaks.idxmax()
    return [
        f"{len(long_breaks)} gaps longer than {LONGEST_NORMAL_BREAK_IN_DAYS} days "
        f"(longest: {int(long_breaks.max())} days, ending {longest_break_end.date()})"
    ]


def check_for_big_price_jumps(prices: pd.DataFrame) -> list[str]:
    daily_change = prices["adjusted_close_price"].pct_change().abs()
    big_moves = daily_change[daily_change > BIGGEST_NORMAL_DAILY_MOVE]
    if big_moves.empty:
        return []
    biggest_move_date = big_moves.idxmax()
    return [
        f"{len(big_moves)} daily moves above {BIGGEST_NORMAL_DAILY_MOVE:.0%} "
        f"(biggest: {big_moves.max():.0%} on {biggest_move_date.date()})"
    ]


def check_for_missing_or_impossible_values(prices: pd.DataFrame) -> list[str]:
    problems = []
    price_table = prices[PRICE_COLUMNS]

    missing_count = int(price_table.isna().sum().sum())
    if missing_count > 0:
        problems.append(f"{missing_count} blank price values")

    not_positive_count = int((price_table <= 0).sum().sum())
    if not_positive_count > 0:
        problems.append(f"{not_positive_count} prices that are zero or negative")

    high_below_low_count = int((prices["high_price"] < prices["low_price"]).sum())
    if high_below_low_count > 0:
        problems.append(f"{high_below_low_count} days where High is lower than Low")

    return problems


def find_all_problems(prices: pd.DataFrame) -> list[str]:
    """Run every check and return all problems found. An empty list means clean data."""
    all_problems = []
    all_problems += check_for_duplicate_dates(prices)
    all_problems += check_dates_are_increasing(prices)
    all_problems += check_for_long_gaps(prices)
    all_problems += check_for_big_price_jumps(prices)
    all_problems += check_for_missing_or_impossible_values(prices)
    return all_problems