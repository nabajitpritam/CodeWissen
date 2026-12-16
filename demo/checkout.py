from pricing import total
from ledger import record
from inventory import reserve


def checkout(items, member=False):
    if not items:
        raise ValueError("empty cart")
    if member and len(items) > 2:
        items = sorted(items)
    for item in items:
        if not reserve(item):
            raise ValueError("unavailable")
    return record(total(items))
