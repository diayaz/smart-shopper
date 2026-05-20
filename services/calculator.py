"""
calculator.py - Cost calculation utilities for Smart Shopper.
Provides functions for tax, customs duty, and final price calculations.
Demonstrates: positional args, keyword args, lambda, math, random modules.
"""

import math
import random


# Kazakhstan customs duty threshold (USD) — duty-free below this
KZ_DUTY_FREE_THRESHOLD_USD = 200.0
KZ_DUTY_RATE = 0.15  # 15% on amount exceeding threshold

# Tuple of supported weight units (immutable — good use of tuple)
WEIGHT_UNITS: tuple = ("kg", "lb", "oz")

# Set of zero-duty product categories in Kazakhstan
DUTY_FREE_CATEGORIES: set = {"Books", "Medicine", "Baby Products", "Educational Materials"}


def calculate_customs_duty(total_usd: float, category: str = "General") -> float:
    """
    Calculate Kazakhstan customs duty.
    Orders under $200 are duty-free. Certain categories are always duty-free.
    15% on the amount exceeding $200 for general goods.

    Args:
        total_usd: Total order value in USD (positional).
        category: Product category keyword arg — some are duty-free (keyword).

    Returns:
        Customs duty amount in USD.
    """
    if category in DUTY_FREE_CATEGORIES:
        return 0.0
    if total_usd <= KZ_DUTY_FREE_THRESHOLD_USD:
        return 0.0
    taxable = total_usd - KZ_DUTY_FREE_THRESHOLD_USD
    return round(taxable * KZ_DUTY_RATE, 2)


def calculate_final_price(item_price: float, shipping: float,
                           coupon_discount: float = 0.0,
                           include_customs: bool = True,
                           category: str = "General") -> dict:
    """
    Calculate the complete final price breakdown.

    Args:
        item_price: Item price in USD (positional).
        shipping: Shipping cost in USD (positional).
        coupon_discount: Discount amount in USD (keyword, default 0).
        include_customs: Whether to apply KZ customs duty (keyword, default True).
        category: Item category for duty-free check (keyword).

    Returns:
        Dictionary with full price breakdown.
    """
    subtotal = item_price + shipping
    after_coupon = max(subtotal - coupon_discount, 0.0)
    customs = calculate_customs_duty(after_coupon, category=category) if include_customs else 0.0
    final = after_coupon + customs

    return {
        "item_price_usd": round(item_price, 2),
        "shipping_usd": round(shipping, 2),
        "subtotal_usd": round(subtotal, 2),
        "coupon_discount_usd": round(coupon_discount, 2),
        "after_coupon_usd": round(after_coupon, 2),
        "customs_duty_usd": round(customs, 2),
        "final_usd": round(final, 2),
    }


def convert_usd_to_kzt(amount_usd: float, rate: float) -> float:
    """Convert USD to KZT using given exchange rate."""
    return round(amount_usd * rate, 2)


def convert_weight(value: float, from_unit: str, to_unit: str = "kg") -> float:
    """
    Convert weight between units.
    Demonstrates: positional + keyword args, tuple membership check.

    Args:
        value: Weight value (positional).
        from_unit: Source unit — must be in WEIGHT_UNITS tuple (positional).
        to_unit: Target unit (keyword, default 'kg').

    Returns:
        Converted weight value.
    """
    if from_unit not in WEIGHT_UNITS or to_unit not in WEIGHT_UNITS:
        raise ValueError(f"Unit must be one of {WEIGHT_UNITS}")
    # Conversion table to kg
    to_kg = {"kg": 1.0, "lb": 0.453592, "oz": 0.0283495}
    from_kg = {"kg": 1.0, "lb": 2.20462, "oz": 35.274}
    return round(value * to_kg[from_unit] * from_kg[to_unit], 4)


def estimate_cost_per_day(total_usd: float, delivery_days: int) -> float:
    """
    Calculate a 'cost per day of waiting' metric.
    Uses math.sqrt to slightly penalize very long delivery times.
    """
    if delivery_days == 0:
        return total_usd
    return round(total_usd / math.sqrt(delivery_days), 2)


def generate_coupon_code(prefix: str = "SHOP", length: int = 4) -> str:
    """
    Generate a random coupon code using the random module.

    Args:
        prefix: Code prefix string (keyword, default 'SHOP').
        length: Number of random digits to append (keyword, default 4).

    Returns:
        Uppercase alphanumeric coupon code string.
    """
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    suffix = "".join(random.choices(chars, k=length))
    return f"{prefix}{suffix}"


def format_price_table(results: list, usd_to_kzt: float = 450.0) -> str:
    """
    Format comparison results as a CLI-friendly table string.

    Args:
        results: List of comparison result dicts from PriceComparator (positional).
        usd_to_kzt: Exchange rate for KZT column (keyword, default 450).

    Returns:
        Formatted string table.
    """
    if not results:
        return "No results to display."

    header = (
        f"\n{'Rank':<5} {'Platform':<12} {'Shipper':<16} "
        f"{'Item $':<10} {'Ship $':<10} {'Total $':<10} {'Total ₸':<14} {'Days':<6}"
    )
    divider = "─" * len(header)
    rows = [header, divider]

    for r in results:
        best_mark = " ✅" if r.get("rank") == 1 else ""
        row = (
            f"{r.get('rank', '-'):<5} {r.get('platform', 'N/A'):<12} "
            f"{r.get('shipper', 'N/A'):<16} "
            f"${r.get('item_price_usd', 0):<9.2f} "
            f"${r.get('shipping_usd', 0):<9.2f} "
            f"${r.get('total_usd', 0):<9.2f} "
            f"₸{r.get('total_kzt', 0):<13,.0f} "
            f"{r.get('delivery_days', '?'):<6}{best_mark}"
        )
        rows.append(row)

    return "\n".join(rows)
