from stocksense.validation.candidates import candidates
from stocksense.validation.walk_forward import pick_best, walk_forward


def best_answer(table):
    top = table.iloc[0]
    hold = table[table["strategy"] == "Buy and hold"].iloc[0]
    if top["strategy"] == "Buy and hold":
        return "Just holding did best", "No strategy beat it on return for the risk taken in the recent period."

    detail = (
        f"Recent yearly growth {top['oos_cagr']:.1%} against {hold['oos_cagr']:.1%} for holding, "
        f"worst fall {top['oos_max_drawdown']:.1%} against {hold['oos_max_drawdown']:.1%}. "
    )
    if top["is_sharpe"] > hold["is_sharpe"]:
        detail += "It was also ahead in the earlier period."
    else:
        detail += "It was not ahead in the earlier period, so be careful."
    return f"{top['strategy']} did best", detail


# each year picks the best strategy using only the five years before it
def past_picks(prices, symbol, cash, costs):
    menu = candidates(symbol)
    rows, picked, held = walk_forward(prices, symbol, menu, cash, costs)
    now, _ = pick_best(prices, symbol, menu, prices.index[-1260], prices.index[-1], costs)
    return {
        "years": len(rows),
        "wins": int((rows["test_return"] > rows["hold_return"] + 1e-9).sum()),
        "picked": float(picked.iloc[-1]),
        "held": float(held.iloc[-1]),
        "now": now,
    }