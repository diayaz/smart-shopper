"""
coupon.py - Coupon and discount model for Smart Shopper.
"""

import re
from datetime import date


def validate_coupon_code(code: str) -> bool:
    """Validate coupon code format: 4-12 uppercase alphanumeric characters."""
    pattern = r'^[A-Z0-9]{4,12}$'
    return bool(re.match(pattern, code))


class Coupon:
    """
    Represents a discount coupon applicable to a purchase.
    Supports percentage-based and fixed-amount discounts.
    """

    def __init__(self, code: str, discount_type: str, discount_value: float,
                 platform_name: str, expiry_date: str = None):
        """
        Args:
            code: Coupon code (4-12 uppercase alphanumeric chars).
            discount_type: 'percent' or 'fixed'.
            discount_value: Amount of discount (% or USD).
            platform_name: Platform where this coupon is valid.
            expiry_date: Expiry date as 'YYYY-MM-DD' string, or None.
        """
        if not validate_coupon_code(code):
            raise ValueError(f"Invalid coupon code: {code!r}. Must be 4-12 uppercase alphanumeric.")
        if discount_type not in ("percent", "fixed"):
            raise ValueError("discount_type must be 'percent' or 'fixed'.")
        if discount_value <= 0:
            raise ValueError("discount_value must be positive.")
        if discount_type == "percent" and discount_value > 100:
            raise ValueError("Percent discount cannot exceed 100.")

        self._code = code
        self._discount_type = discount_type
        self._discount_value = discount_value
        self._platform_name = platform_name
        self._expiry_date = date.fromisoformat(expiry_date) if expiry_date else None
        self._used = False

    @property
    def code(self) -> str:
        return self._code

    @property
    def platform_name(self) -> str:
        return self._platform_name

    @property
    def is_used(self) -> bool:
        return self._used

    def is_valid(self) -> bool:
        """Check if coupon is still valid (not used, not expired)."""
        if self._used:
            return False
        if self._expiry_date and date.today() > self._expiry_date:
            return False
        return True

    def apply(self, price: float) -> float:
        """
        Apply the coupon to a price and return discounted price.

        Args:
            price: Original price in USD.

        Returns:
            Discounted price in USD.

        Raises:
            ValueError: If coupon is not valid.
        """
        if not self.is_valid():
            raise ValueError(f"Coupon {self._code!r} is expired or already used.")
        if self._discount_type == "percent":
            discounted = price * (1 - self._discount_value / 100)
        else:
            discounted = price - self._discount_value
        self._used = True
        return round(max(discounted, 0.0), 2)

    def preview_discount(self, price: float) -> float:
        """Preview the discount amount without applying the coupon."""
        if self._discount_type == "percent":
            return round(price * self._discount_value / 100, 2)
        return round(min(self._discount_value, price), 2)

    def summary(self) -> dict:
        return {
            "code": self._code,
            "type": self._discount_type,
            "value": self._discount_value,
            "platform": self._platform_name,
            "expiry": str(self._expiry_date) if self._expiry_date else "No expiry",
            "valid": self.is_valid(),
        }

    def __repr__(self) -> str:
        val = f"{self._discount_value}%" if self._discount_type == "percent" else f"${self._discount_value}"
        return f"Coupon(code={self._code!r}, discount={val}, platform={self._platform_name!r})"
