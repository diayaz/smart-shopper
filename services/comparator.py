"""
comparator.py - Price comparison service.
Compares items across platforms and shippers to find the best deal.
"""

import math
from models.shipper import get_all_shippers


def log_action(func):
    """
    Decorator: logs the name and result of any comparison function call.
    """
    def wrapper(*args, **kwargs):
        print(f"  [LOG] Running {func.__name__}...", end=" ")
        result = func(*args, **kwargs)
        print("done.")
        return result
    return wrapper


class PriceComparator:
    """
    Compares a list of items (same product from different sources)
    across all available shippers and ranks them by total cost.

    Association: PriceComparator uses BaseItem and BaseShipper objects.
    """

    def __init__(self, usd_to_kzt: float = 450.0):
        """
        Args:
            usd_to_kzt: USD to KZT exchange rate for display.
        """
        self._usd_to_kzt = usd_to_kzt
        self._shippers = list(get_all_shippers())  # all available shippers

    @log_action
    def compare(self, items: list) -> list:
        """
        Compare a list of items (same product) across shippers.

        Args:
            items: List of BaseItem instances (same product, different platforms).

        Returns:
            Sorted list of result dicts, cheapest first.
        """
        results = []

        for item in items:
            # Digital items: no shipper needed
            if not hasattr(item, "weight_kg"):
                results.append(self._build_result(item, None, item.price_usd))
                continue

            # Filter shippers compatible with item's platform region
            compatible = self._filter_shippers_by_region(item.platform_name)

            for shipper in compatible:
                shipping = shipper.calculate_shipping(item.weight_kg)
                total = item.get_total_cost(shipping)
                results.append(self._build_result(item, shipper, total))

        # Sort by total cost (lambda for functional programming requirement)
        results.sort(key=lambda r: r["total_usd"])

        # Add rank
        for i, r in enumerate(results, 1):
            r["rank"] = i

        return results

    def _filter_shippers_by_region(self, platform_name: str) -> list:
        """Return shippers matching the platform's origin region."""
        region_map = {
            "Amazon": "USA", "eBay": "USA",
            "Alibaba": "China", "AliExpress": "China",
            "Otto": "Europe",
            "Kaspi": None,  # local, no shipper needed
        }
        region = region_map.get(platform_name)
        if region is None:
            return []
        return [s for s in self._shippers if s.origin_country == region]

    def _build_result(self, item, shipper, total_usd: float) -> dict:
        """Build a result dictionary for one item+shipper combination."""
        shipping_cost = 0.0
        if shipper and hasattr(item, "weight_kg"):
            shipping_cost = shipper.calculate_shipping(item.weight_kg)

        return {
            "item_name": item.name,
            "platform": item.platform_name,
            "item_price_usd": item.price_usd,
            "shipper": shipper.name if shipper else "Local / No shipping",
            "shipping_usd": shipping_cost,
            "total_usd": round(total_usd, 2),
            "total_kzt": round(total_usd * self._usd_to_kzt, 2),
            "delivery_days": shipper.delivery_days if shipper else item.get_delivery_days(),
        }

    def get_best_deal(self, items: list) -> dict:
        """Return only the single best (cheapest) deal."""
        results = self.compare(items)
        return results[0] if results else {}

    def get_fastest_deal(self, items: list) -> dict:
        """Return the fastest delivery option regardless of price."""
        results = self.compare(items)
        if not results:
            return {}
        return min(results, key=lambda r: r["delivery_days"])

    def savings_vs_kaspi(self, items: list, kaspi_price_usd: float) -> list:
        """
        Calculate savings compared to buying locally on Kaspi.

        Args:
            items: Cross-border item options.
            kaspi_price_usd: Local Kaspi price in USD equivalent.

        Returns:
            Results with 'savings_usd' field added.
        """
        results = self.compare(items)
        for r in results:
            r["savings_vs_kaspi_usd"] = round(kaspi_price_usd - r["total_usd"], 2)
            r["savings_vs_kaspi_kzt"] = round(r["savings_vs_kaspi_usd"] * self._usd_to_kzt, 2)
        return results

    @staticmethod
    def price_score(total_usd: float, delivery_days: int,
                    weight_price: float = 0.7, weight_time: float = 0.3) -> float:
        """
        Composite score balancing price and delivery time.
        Lower score = better option.
        Uses math.log to normalize delivery days.
        """
        return round(weight_price * total_usd + weight_time * math.log1p(delivery_days) * 10, 2)
