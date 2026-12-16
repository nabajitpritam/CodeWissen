from collections import Counter
from decimal import Decimal

# Unit price in rupees and copies available at the start of each run.
CATALOG = {
    "atlas": (Decimal("449.50"), 1),
    "journal": (Decimal("125.00"), 4),
    "novel": (Decimal("299.95"), 2),
}


def reserve(items):
    prices = []
    for title, count in Counter(items).items():
        if title not in CATALOG:
            raise ValueError(f"Unknown title: {title}")
        price, available = CATALOG[title]
        if count > available:
            raise ValueError(f"Only {available} copies of {title} available")
        prices.extend([price] * count)
    return prices
