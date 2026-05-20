"""
item.py - Product item models for Smart Shopper.
Defines BaseItem and its subclasses PhysicalItem and DigitalItem.
"""

import re


def validate_price(price: float) -> bool:
    """Validate that price is a positive number using regex on string form."""
    pattern = r'^\d+(\.\d{1,2})?$'
    return bool(re.match(pattern, f"{price:.2f}")) and price > 0


class BaseItem:
    """
    Abstract base class for all purchasable items.
    Encapsulates name, price, category, and platform source.
    """

    _item_count = 0  # class-level counter

    def __init__(self, name: str, price_usd: float, category: str, platform_name: str):
        """
        Initialize a BaseItem.

        Args:
            name: Product name.
            price_usd: Price in US dollars.
            category: Product category (e.g. 'Electronics').
            platform_name: Source platform (e.g. 'Amazon').
        """
        if not validate_price(price_usd):
            raise ValueError(f"Invalid price: {price_usd}. Must be a positive number.")
        self._name = name
        self._price_usd = price_usd
        self._category = category
        self._platform_name = platform_name
        BaseItem._item_count += 1

    # ── properties (encapsulation) ──────────────────────────────────────────
    @property
    def name(self) -> str:
        return self._name

    @property
    def price_usd(self) -> float:
        return self._price_usd

    @price_usd.setter
    def price_usd(self, value: float):
        if not validate_price(value):
            raise ValueError("Price must be a positive number.")
        self._price_usd = value

    @property
    def category(self) -> str:
        return self._category

    @property
    def platform_name(self) -> str:
        return self._platform_name

    @classmethod
    def get_item_count(cls) -> int:
        """Return total number of items created."""
        return cls._item_count

    # ── polymorphic methods ─────────────────────────────────────────────────
    def get_total_cost(self, shipping_cost: float = 0.0) -> float:
        """
        Calculate total cost including shipping.
        Overridden in subclasses.
        """
        return self._price_usd + shipping_cost

    def get_delivery_days(self) -> int:
        """Return estimated delivery days. Overridden in subclasses."""
        return 0

    def summary(self) -> dict:
        """Return a dictionary summary of the item."""
        return {
            "name": self._name,
            "price_usd": self._price_usd,
            "category": self._category,
            "platform": self._platform_name,
            "type": self.__class__.__name__,
        }

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self._name!r}, price=${self._price_usd:.2f})"


class PhysicalItem(BaseItem):
    """
    A physical product that requires shipping.
    Inherits from BaseItem and adds weight and delivery info.
    """

    def __init__(self, name: str, price_usd: float, category: str,
                 platform_name: str, weight_kg: float, delivery_days: int):
        """
        Args:
            weight_kg: Weight of the item in kilograms.
            delivery_days: Estimated delivery time in days.
        """
        super().__init__(name, price_usd, category, platform_name)
        if weight_kg <= 0:
            raise ValueError("Weight must be positive.")
        self._weight_kg = weight_kg
        self._delivery_days = delivery_days

    @property
    def weight_kg(self) -> float:
        return self._weight_kg

    def get_total_cost(self, shipping_cost: float = 0.0) -> float:
        """Total cost = item price + shipping."""
        return round(self._price_usd + shipping_cost, 2)

    def get_delivery_days(self) -> int:
        return self._delivery_days

    def summary(self) -> dict:
        data = super().summary()
        data.update({
            "weight_kg": self._weight_kg,
            "delivery_days": self._delivery_days,
        })
        return data


class DigitalItem(BaseItem):
    """
    A digital product (software, subscription, game key).
    No shipping cost or physical weight.
    """

    def __init__(self, name: str, price_usd: float, category: str,
                 platform_name: str, license_type: str = "single"):
        """
        Args:
            license_type: Type of license (e.g. 'single', 'family', 'subscription').
        """
        super().__init__(name, price_usd, category, platform_name)
        self._license_type = license_type

    @property
    def license_type(self) -> str:
        return self._license_type

    def get_total_cost(self, shipping_cost: float = 0.0) -> float:
        """Digital items have no shipping cost."""
        return round(self._price_usd, 2)

    def get_delivery_days(self) -> int:
        """Digital delivery is instant."""
        return 0

    def summary(self) -> dict:
        data = super().summary()
        data.update({"license_type": self._license_type})
        return data
