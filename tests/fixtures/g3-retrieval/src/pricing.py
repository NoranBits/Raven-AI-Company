"""Synthetic billing rules for Raven G3 retrieval tests."""

TAX_RATE = 0.10


def calculate_discount(subtotal, rate):
    """Apply the discount before calculating tax."""
    discounted = subtotal * (1 - rate)
    return discounted + discounted * TAX_RATE
