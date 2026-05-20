"""
cart.py - Shopping cart model for Smart Shopper.
Manages a collection of (item, shipper) pairs and total calculation.
"""


class ShoppingCart:
    """
    Manages a shopping cart with items and their chosen shippers.
    Association: ShoppingCart aggregates BaseItem + BaseShipper pairs.
    """

    def __init__(self, usd_to_kzt: float = 450.0):
        """
        Args:
            usd_to_kzt: Current USD to KZT exchange rate.
        """
        self._entries: list = []   # list of dicts: {item, shipper, coupon}
        self._usd_to_kzt = usd_to_kzt

    @property
    def usd_to_kzt(self) -> float:
        return self._usd_to_kzt

    @usd_to_kzt.setter
    def usd_to_kzt(self, rate: float):
        if rate <= 0:
            raise ValueError("Exchange rate must be positive.")
        self._usd_to_kzt = rate

    def add_item(self, item, shipper=None, coupon=None) -> None:
        """
        Add an item to the cart with optional shipper and coupon.

        Args:
            item: A BaseItem (PhysicalItem or DigitalItem).
            shipper: A BaseShipper instance (None for digital items).
            coupon: A Coupon instance to apply to this item.
        """
        self._entries.append({"item": item, "shipper": shipper, "coupon": coupon})

    def remove_item(self, item_name: str) -> bool:
        """Remove first item matching name. Returns True if removed."""
        for i, entry in enumerate(self._entries):
            if entry["item"].name.lower() == item_name.lower():
                self._entries.pop(i)
                return True
        return False

    def clear(self) -> None:
        """Empty the cart."""
        self._entries.clear()

    def _entry_cost_usd(self, entry: dict) -> float:
        """Calculate USD cost for one cart entry."""
        item = entry["item"]
        shipper = entry["shipper"]
        coupon = entry["coupon"]

        shipping = shipper.calculate_shipping(item.weight_kg) if shipper and hasattr(item, "weight_kg") else 0.0
        total = item.get_total_cost(shipping)

        if coupon and coupon.is_valid():
            total = coupon.apply(total)

        return total

    def get_total_usd(self) -> float:
        """Return total cart cost in USD."""
        return round(sum(self._entry_cost_usd(e) for e in self._entries), 2)

    def get_total_kzt(self) -> float:
        """Return total cart cost in KZT."""
        return round(self.get_total_usd() * self._usd_to_kzt, 2)

    def get_items_count(self) -> int:
        return len(self._entries)

    def get_entries(self) -> list:
        return list(self._entries)

    def iter_entries(self):
        """Generator: yield each cart entry one at a time."""
        for entry in self._entries:
            yield entry

    def summary(self) -> list:
        """Return a list of per-entry summaries."""
        result = []
        for entry in self._entries:
            item = entry["item"]
            shipper = entry["shipper"]
            coupon = entry["coupon"]
            shipping_cost = shipper.calculate_shipping(item.weight_kg) if shipper and hasattr(item, "weight_kg") else 0.0
            entry_total = self._entry_cost_usd(entry)
            result.append({
                "item": item.name,
                "platform": item.platform_name,
                "price_usd": item.price_usd,
                "shipper": shipper.name if shipper else "N/A",
                "shipping_usd": shipping_cost,
                "coupon": coupon.code if coupon else "None",
                "total_usd": entry_total,
                "total_kzt": round(entry_total * self._usd_to_kzt, 2),
                "delivery_days": shipper.delivery_days if shipper else item.get_delivery_days(),
            })
        return result

    def __repr__(self) -> str:
        return f"ShoppingCart(items={len(self._entries)}, total=${self.get_total_usd():.2f})"


class CartIterator:
    """
    Custom iterator class for ShoppingCart entries.
    Implements __iter__ and __next__ — satisfies the Iterator requirement.
    Yields one cart entry at a time for large data processing.
    """

    def __init__(self, entries: list):
        """
        Args:
            entries: List of cart entry dicts to iterate over.
        """
        self._entries = entries
        self._index = 0

    def __iter__(self):
        """Return the iterator object itself."""
        return self

    def __next__(self) -> dict:
        """Return next entry or raise StopIteration."""
        if self._index >= len(self._entries):
            raise StopIteration
        entry = self._entries[self._index]
        self._index += 1
        return entry

    def __len__(self) -> int:
        return len(self._entries)
