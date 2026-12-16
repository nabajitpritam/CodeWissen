import discounts
from currency import cents


def total(items):
    return cents(sum(items) * discounts.factor(items))
