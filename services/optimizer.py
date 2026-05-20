"""
optimizer.py - Shopping cart optimizer service.
Finds the best combination of platform + shipper for each item in a wishlist.
"""

from models.shipper import get_all_shippers


class CartOptimizer:
    """
    Given a wishlist of items (each available on multiple platforms),
    finds the globally cheapest combination.

    Association: CartOptimizer manages ShoppingCart and item groups.
    """

    def __init__(self, usd_to_kzt: float = 450.0):
        self._usd_to_kzt = usd_to_kzt
        self._shippers = list(get_all_shippers())

    def optimize(self, item_groups: list) -> dict:
        """
        Optimize a list of item groups (each group = same product on different platforms).

        Args:
            item_groups: List of lists. Each inner list contains BaseItem variants
                         of the same product from different platforms.

        Returns:
            dict with 'selections' (best pick per product) and 'total_usd'.
        """
        selections = []
        total_usd = 0.0

        for group in item_groups:
            best = self._best_for_group(group)
            if best:
                selections.append(best)
                total_usd += best["total_usd"]

        return {
            "selections": selections,
            "total_usd": round(total_usd, 2),
            "total_kzt": round(total_usd * self._usd_to_kzt, 2),
        }

    def _best_for_group(self, items: list) -> dict:
        """Find the cheapest option for one product group."""
        best = None
        best_cost = float("inf")

        for item in items:
            if not hasattr(item, "weight_kg"):
                # Digital item
                cost = item.price_usd
                if cost < best_cost:
                    best_cost = cost
                    best = {"item": item.name, "platform": item.platform_name,
                            "shipper": "N/A", "total_usd": round(cost, 2),
                            "delivery_days": 0}
            else:
                compatible = self._shippers_for_platform(item.platform_name)
                for shipper in compatible:
                    cost = item.price_usd + shipper.calculate_shipping(item.weight_kg)
                    if cost < best_cost:
                        best_cost = cost
                        best = {
                            "item": item.name,
                            "platform": item.platform_name,
                            "shipper": shipper.name,
                            "total_usd": round(cost, 2),
                            "total_kzt": round(cost * self._usd_to_kzt, 2),
                            "delivery_days": shipper.delivery_days,
                        }

        return best

    def _shippers_for_platform(self, platform_name: str) -> list:
        region_map = {
            "Amazon": "USA", "eBay": "USA",
            "Alibaba": "China", "AliExpress": "China",
            "Otto": "Europe",
        }
        region = region_map.get(platform_name, "")
        return [s for s in self._shippers if s.origin_country == region]

    def apply_coupons(self, total_usd: float, coupons: list) -> float:
        """
        Apply a list of coupons sequentially to a total.
        Uses map + lambda for functional style.

        Args:
            total_usd: Starting total.
            coupons: List of Coupon objects.

        Returns:
            Final price after all valid coupons applied.
        """
        valid_coupons = list(filter(lambda c: c.is_valid(), coupons))
        discounts = list(map(lambda c: c.preview_discount(total_usd), valid_coupons))
        total_discount = sum(discounts)
        return round(max(total_usd - total_discount, 0.0), 2)
