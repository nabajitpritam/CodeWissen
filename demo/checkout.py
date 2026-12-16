from inventory import reserve
from pricing import total


def checkout(items):
    if not items:
        raise ValueError("Empty basket")
    return total(reserve(items))
