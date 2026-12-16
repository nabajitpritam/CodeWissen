def normalize(value):
    amount = round(value * 100)
    if amount < 0:
        raise ValueError("negative")
    return amount
