#orders is what the strategy asked for after the last close, None means no change
def action(orders, holding, symbol):
    if orders is None:
        wants = holding
    else:
        wants = orders.get(symbol, 0) > 0
    if wants:
        return "Hold" if holding else "Buy"
    return "Sell" if holding else "Stay out"