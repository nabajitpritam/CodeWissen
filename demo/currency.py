from decimal import ROUND_HALF_UP


def paise(rupees):
    # Round once, after applying the basket discount.
    return int((rupees * 100).to_integral_value(rounding=ROUND_HALF_UP))
