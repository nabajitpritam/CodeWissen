from decimal import Decimal

import pricing


def factor(prices):
    return Decimal("0.90") if len(prices) >= 3 else Decimal("1")


def quote(prices):
    """Preview a discounted basket without reserving stock."""
    return pricing.total(prices)
