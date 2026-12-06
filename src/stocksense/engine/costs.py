# costs.py - the money lost on every trade: taxes, charges, broker fees and slippage

# Rates written as percentages.
# stt, stamp, exchange, sebi and gst are the same for everyone.
# brokerage, dp_charge and slippage depend on the user's broker and choices.
class Costs:
    def __init__(self, brokerage_pct=0.0, brokerage_max=None, dp_charge=20.0, slippage_pct=0.05):
        self.brokerage_pct = brokerage_pct    # 0 for zero-brokerage brokers, 0.1 for some others
        self.brokerage_max = brokerage_max    # cap in rupees per order, None means no cap
        self.dp_charge = dp_charge            # rupees per stock sold, before GST
        self.slippage_pct = slippage_pct      # how much worse than the quoted price we get filled

        self.stt_pct = 0.1
        self.stamp_pct = 0.015     # buy side only
        self.exchange_pct = 0.00307
        self.sebi_pct = 0.0001     # same as 10 rupees per crore
        self.gst_pct = 18          # on brokerage, exchange and sebi charges only

     # A version with every charge set to zero, to compare against realistic costs
    @classmethod
    def none(cls):
        costs = cls(brokerage_pct=0.0, dp_charge=0.0, slippage_pct=0.0)
        costs.stt_pct = 0.0
        costs.stamp_pct = 0.0
        costs.exchange_pct = 0.0
        costs.sebi_pct = 0.0
        costs.gst_pct = 0.0
        return costs

    # The price we really get: a bit higher when buying, a bit lower when selling
    def fill_price(self, price, is_buy):
        slip = self.slippage_pct / 100
        if is_buy:
            return price * (1 + slip)
        return price * (1 - slip)

    # Total rupees of charges for one trade worth "value" rupees
    def charges(self, value, is_buy):
        brokerage = value * self.brokerage_pct / 100
        if self.brokerage_max is not None:
            brokerage = min(brokerage, self.brokerage_max)
        exchange = value * self.exchange_pct / 100
        sebi = value * self.sebi_pct / 100
        gst = (brokerage + exchange + sebi) * self.gst_pct / 100

        stt = value * self.stt_pct / 100
        stamp = value * self.stamp_pct / 100 if is_buy else 0.0

        # the depository charge only applies when we sell
        dp = 0.0 if is_buy else self.dp_charge * (1 + self.gst_pct / 100)

        return brokerage + exchange + sebi + gst + stt + stamp + dp