"""
platform.py - E-commerce platform model.
Represents an online store where items can be purchased.
"""


class Platform:
    """
    Represents an e-commerce platform (e.g. Amazon, Alibaba, Kaspi).
    Manages a collection of items listed on this platform.
    """

    # Tuples used intentionally — platform metadata is immutable (region, currency, url)
    KNOWN_PLATFORMS = {
        "Amazon":     ("USA",    "USD", "amazon.com"),
        "eBay":       ("USA",    "USD", "ebay.com"),
        "Alibaba":    ("China",  "USD", "alibaba.com"),
        "AliExpress": ("China",  "USD", "aliexpress.com"),
        "Kaspi":      ("KZ",     "KZT", "kaspi.kz"),
        "Otto":       ("Europe", "EUR", "otto.de"),
    }

    # Set of supported currencies — enforces uniqueness, fast membership check
    SUPPORTED_CURRENCIES: set = {"USD", "KZT", "EUR"}

    def __init__(self, name: str):
        """
        Args:
            name: Platform name. Must be one of KNOWN_PLATFORMS.
        """
        if name not in self.KNOWN_PLATFORMS:
            raise ValueError(f"Unknown platform: {name}. Choose from {list(self.KNOWN_PLATFORMS)}")
        region, currency, url = self.KNOWN_PLATFORMS[name]   # tuple unpacking
        self._name = name
        self._region = region
        self._currency = currency
        self._url = url
        self._items: list = []   # Association: Platform has Items
        self._categories: set = set()   # Set of unique categories on this platform

    @property
    def name(self) -> str:
        return self._name

    @property
    def region(self) -> str:
        return self._region

    @property
    def currency(self) -> str:
        return self._currency

    @property
    def url(self) -> str:
        return self._url

    @property
    def categories(self) -> set:
        """Return unique set of categories for items on this platform."""
        return self._categories

    def add_item(self, item) -> None:
        """Add an item to this platform's listing."""
        self._items.append(item)
        self._categories.add(item.category)   # set auto-deduplicates

    def get_items(self) -> list:
        """Return all items listed on this platform."""
        return list(self._items)

    def search_items(self, keyword: str) -> list:
        """Search items by keyword in name (case-insensitive)."""
        keyword_lower = keyword.lower()
        return list(filter(lambda i: keyword_lower in i.name.lower(), self._items))

    def get_items_by_category(self, category: str) -> list:
        """Return all items matching a given category."""
        return list(filter(lambda i: i.category.lower() == category.lower(), self._items))

    def get_cheapest(self) -> object:
        """Return the cheapest item on this platform."""
        if not self._items:
            return None
        return min(self._items, key=lambda i: i.price_usd)

    def summary(self) -> dict:
        return {
            "name": self._name,
            "region": self._region,
            "currency": self._currency,
            "url": self._url,
            "item_count": len(self._items),
            "categories": list(self._categories),
        }

    def __repr__(self) -> str:
        return f"Platform(name={self._name!r}, region={self._region!r}, items={len(self._items)})"
