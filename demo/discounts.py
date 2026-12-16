import pricing


def factor(items):
    return 0.9 if len(items) > 2 else 1


def quote(items):
    return pricing.total(items)
