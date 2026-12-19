"""Pricing rules from the original scooter project. All amounts are in pence."""

# Model, unit price, delivery per scooter
MODELS = (
    ("Electric kick", 19999, 1000),
    ("Foldable electric", 49999, 1000),
    ("Off-road", 100099, 1200),
)
TYPES = ("Private", "UK company", "Overseas company", "UK charity")
MAX_QUANTITY = 9999


def money(pence):
    """Format amounts for the screen and text receipts."""
    pounds, pennies = divmod(abs(pence), 100)
    sign = "-" if pence < 0 else ""
    return f"{sign}£{pounds:,}.{pennies:02d}"


def percentage(pence, rate):
    """Calculate a percentage, rounding half a penny upwards."""
    return (pence * rate + 50) // 100


def calculate(kind, counts):
    """Price one basket. Supply quantities in the same order as MODELS."""
    if kind not in TYPES:
        raise ValueError("Unknown customer type.")
    if len(counts) != len(MODELS):
        raise ValueError("Supply one quantity for each model.")
    for quantity in counts:
        if type(quantity) is not int or not 0 <= quantity <= MAX_QUANTITY:
            raise ValueError(f"Use whole numbers from 0 to {MAX_QUANTITY}.")
    if sum(counts) == 0:
        raise ValueError("Choose at least one scooter.")

    goods = 0
    delivery = 0
    for quantity, (_, price, fee) in zip(counts, MODELS):
        goods += quantity * price
        delivery += quantity * fee

    # The project applies the discount to goods AND delivery, before VAT.
    base = goods + delivery
    discount = 0
    if sum(counts) > 20 and kind in ("Private", "UK charity"):
        discount = percentage(base, 10)

    vat = 0
    handling = 0
    if kind in ("Private", "UK company"):
        vat = percentage(base - discount, 20)
    elif kind == "Overseas company":
        handling = percentage(base, 10)

    return {
        "Goods": goods,
        "Delivery": delivery,
        "Discount": -discount,
        "Handling": handling,
        "VAT": vat,
        "Total": base - discount + handling + vat,
    }
