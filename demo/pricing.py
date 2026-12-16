import discounts
from currency import paise


def total(prices):
    return paise(sum(prices) * discounts.factor(prices))
