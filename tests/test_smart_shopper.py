"""
test_smart_shopper.py - Unit tests for Smart Shopper system.
Covers models, services, and validators. Minimum 5 test cases.
"""

import sys
import os
import unittest

# Allow imports from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from models.item import PhysicalItem, DigitalItem, validate_price
from models.shipper import USAShipper, ChinaShipper, EuropeShipper
from models.coupon import Coupon, validate_coupon_code
from models.cart import ShoppingCart
from models.platform import Platform
from services.calculator import (calculate_customs_duty, calculate_final_price,
                                  convert_usd_to_kzt, estimate_cost_per_day)
from services.comparator import PriceComparator
from services.optimizer import CartOptimizer


class TestItemModels(unittest.TestCase):
    """Tests for BaseItem, PhysicalItem, DigitalItem."""

    def setUp(self):
        self.physical = PhysicalItem("Sony Headphones", 279.99, "Electronics", "Amazon", 0.25, 14)
        self.digital = DigitalItem("Adobe CC", 54.99, "Software", "Amazon", "subscription")

    def test_physical_item_price(self):
        """PhysicalItem stores correct price."""
        self.assertAlmostEqual(self.physical.price_usd, 279.99)

    def test_physical_item_total_cost(self):
        """PhysicalItem total = price + shipping."""
        self.assertAlmostEqual(self.physical.get_total_cost(10.0), 289.99)

    def test_digital_item_no_shipping(self):
        """DigitalItem total cost ignores shipping."""
        self.assertAlmostEqual(self.digital.get_total_cost(99.0), 54.99)

    def test_digital_item_delivery_zero(self):
        """DigitalItem delivery days should be 0."""
        self.assertEqual(self.digital.get_delivery_days(), 0)

    def test_invalid_price_raises(self):
        """Negative price should raise ValueError."""
        with self.assertRaises(ValueError):
            PhysicalItem("Bad Item", -5.0, "Test", "Amazon", 1.0, 10)

    def test_validate_price_true(self):
        """Valid price passes validation."""
        self.assertTrue(validate_price(99.99))

    def test_validate_price_false(self):
        """Zero price fails validation."""
        self.assertFalse(validate_price(0))

    def test_item_summary_keys(self):
        """Summary dict contains required keys."""
        s = self.physical.summary()
        for key in ("name", "price_usd", "category", "platform", "type"):
            self.assertIn(key, s)

    def test_item_count_increments(self):
        """Item count increases with each new item."""
        before = PhysicalItem.get_item_count()
        PhysicalItem("Test Item", 10.0, "Test", "Amazon", 0.5, 5)
        self.assertEqual(PhysicalItem.get_item_count(), before + 1)


class TestShipperModels(unittest.TestCase):
    """Tests for BaseShipper subclasses."""

    def setUp(self):
        self.usa = USAShipper("Shipito")
        self.china = ChinaShipper("Boxberry China")
        self.europe = EuropeShipper("Boxberry EU")

    def test_usa_shipper_name(self):
        """USAShipper stores correct name."""
        self.assertEqual(self.usa.name, "Shipito")

    def test_usa_shipper_origin(self):
        """USAShipper origin should be USA."""
        self.assertEqual(self.usa.origin_country, "USA")

    def test_china_shipper_shipping_cost(self):
        """ChinaShipper calculates cost correctly."""
        # rate=8.0, fixed=2.0, weight=1.0 => 10.0
        cost = self.china.calculate_shipping(1.0)
        self.assertAlmostEqual(cost, 10.0)

    def test_usa_minimum_weight(self):
        """USAShipper applies minimum 0.5kg weight."""
        cost_light = self.usa.calculate_shipping(0.1)
        cost_half_kg = self.usa.calculate_shipping(0.5)
        self.assertEqual(cost_light, cost_half_kg)

    def test_invalid_shipper_raises(self):
        """Unknown shipper name raises ValueError."""
        with self.assertRaises(ValueError):
            USAShipper("FakeShipper")

    def test_europe_delivery_days(self):
        """EuropeShipper has correct delivery days."""
        self.assertEqual(self.europe.delivery_days, 18)


class TestCouponModel(unittest.TestCase):
    """Tests for Coupon model."""

    def setUp(self):
        self.percent_coupon = Coupon("SAVE10", "percent", 10, "Amazon", "2026-12-31")
        self.fixed_coupon = Coupon("AMZ20OFF", "fixed", 20, "Amazon", "2026-12-31")

    def test_percent_coupon_apply(self):
        """Percent coupon applies correctly."""
        result = self.percent_coupon.apply(100.0)
        self.assertAlmostEqual(result, 90.0)

    def test_fixed_coupon_apply(self):
        """Fixed coupon deducts correct amount."""
        result = self.fixed_coupon.apply(100.0)
        self.assertAlmostEqual(result, 80.0)

    def test_coupon_used_after_apply(self):
        """Coupon is marked as used after application."""
        self.percent_coupon.apply(100.0)
        self.assertTrue(self.percent_coupon.is_used)

    def test_used_coupon_invalid(self):
        """Used coupon raises ValueError on second use."""
        self.fixed_coupon.apply(100.0)
        with self.assertRaises(ValueError):
            self.fixed_coupon.apply(50.0)

    def test_validate_coupon_code_valid(self):
        """Valid coupon code passes regex."""
        self.assertTrue(validate_coupon_code("SAVE10"))

    def test_validate_coupon_code_invalid(self):
        """Lowercase coupon code fails regex."""
        self.assertFalse(validate_coupon_code("save10"))

    def test_invalid_coupon_code_raises(self):
        """Short code raises ValueError."""
        with self.assertRaises(ValueError):
            Coupon("AB", "percent", 10, "Amazon")

    def test_preview_discount_does_not_use(self):
        """preview_discount does not mark coupon as used."""
        c = Coupon("TEST01", "percent", 10, "Amazon", "2026-12-31")
        c.preview_discount(100.0)
        self.assertFalse(c.is_used)


class TestShoppingCart(unittest.TestCase):
    """Tests for ShoppingCart model."""

    def setUp(self):
        self.cart = ShoppingCart(usd_to_kzt=450.0)
        self.item = PhysicalItem("Test Item", 100.0, "Electronics", "Amazon", 1.0, 14)
        self.shipper = USAShipper("Shipito")  # rate=14, fixed=3, weight 1kg => 17

    def test_add_item_increases_count(self):
        """Adding item increases cart count."""
        self.cart.add_item(self.item, self.shipper)
        self.assertEqual(self.cart.get_items_count(), 1)

    def test_total_usd_correct(self):
        """Cart total = item price + shipping."""
        self.cart.add_item(self.item, self.shipper)
        # shipping = 3.0 + 14.0 * max(1.0, 0.5) = 17.0; total = 117.0
        self.assertAlmostEqual(self.cart.get_total_usd(), 117.0)

    def test_total_kzt_correct(self):
        """Cart KZT total uses exchange rate."""
        self.cart.add_item(self.item, self.shipper)
        self.assertAlmostEqual(self.cart.get_total_kzt(), 117.0 * 450.0)

    def test_remove_item(self):
        """Removing item by name reduces count."""
        self.cart.add_item(self.item, self.shipper)
        removed = self.cart.remove_item("Test Item")
        self.assertTrue(removed)
        self.assertEqual(self.cart.get_items_count(), 0)

    def test_remove_nonexistent_item(self):
        """Removing non-existent item returns False."""
        result = self.cart.remove_item("Ghost Item")
        self.assertFalse(result)

    def test_clear_cart(self):
        """Clear empties the cart."""
        self.cart.add_item(self.item, self.shipper)
        self.cart.clear()
        self.assertEqual(self.cart.get_items_count(), 0)

    def test_cart_iterator(self):
        """Cart iterator yields all entries."""
        self.cart.add_item(self.item, self.shipper)
        entries = list(self.cart.iter_entries())
        self.assertEqual(len(entries), 1)

    def test_coupon_applied_in_cart(self):
        """Coupon reduces cart total."""
        coupon = Coupon("DISC10", "percent", 10, "Amazon", "2026-12-31")
        self.cart.add_item(self.item, self.shipper, coupon)
        # Without coupon: 117.0; with 10% off: 105.30
        self.assertAlmostEqual(self.cart.get_total_usd(), 105.30)


class TestCalculator(unittest.TestCase):
    """Tests for calculator service functions."""

    def test_no_customs_below_threshold(self):
        """Orders under $200 have no customs duty."""
        self.assertEqual(calculate_customs_duty(150.0), 0.0)

    def test_customs_above_threshold(self):
        """Orders above $200: 15% on excess."""
        # $300 - $200 = $100 * 0.15 = $15
        self.assertAlmostEqual(calculate_customs_duty(300.0), 15.0)

    def test_calculate_final_price_breakdown(self):
        """Final price breakdown has correct keys and values."""
        result = calculate_final_price(100.0, 20.0, 10.0, include_customs=False)
        self.assertEqual(result["item_price_usd"], 100.0)
        self.assertEqual(result["shipping_usd"], 20.0)
        self.assertEqual(result["coupon_discount_usd"], 10.0)
        self.assertEqual(result["final_usd"], 110.0)

    def test_convert_usd_to_kzt(self):
        """USD to KZT conversion uses rate correctly."""
        self.assertAlmostEqual(convert_usd_to_kzt(10.0, 450.0), 4500.0)

    def test_cost_per_day(self):
        """Cost per day is lower for longer delivery."""
        fast = estimate_cost_per_day(100.0, 7)
        slow = estimate_cost_per_day(100.0, 30)
        self.assertGreater(fast, slow)


class TestComparator(unittest.TestCase):
    """Tests for PriceComparator service."""

    def setUp(self):
        self.comparator = PriceComparator(usd_to_kzt=450.0)
        self.items = [
            PhysicalItem("Test Product", 100.0, "Electronics", "Amazon", 0.5, 14),
            PhysicalItem("Test Product", 80.0, "Electronics", "Alibaba", 0.5, 25),
        ]

    def test_compare_returns_list(self):
        """compare() returns a non-empty list."""
        results = self.comparator.compare(self.items)
        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)

    def test_results_sorted_by_price(self):
        """Results are sorted cheapest first."""
        results = self.comparator.compare(self.items)
        totals = [r["total_usd"] for r in results]
        self.assertEqual(totals, sorted(totals))

    def test_results_have_rank(self):
        """Each result has a rank field starting at 1."""
        results = self.comparator.compare(self.items)
        self.assertEqual(results[0]["rank"], 1)

    def test_best_deal_is_cheapest(self):
        """get_best_deal returns the cheapest option."""
        best = self.comparator.get_best_deal(self.items)
        results = self.comparator.compare(self.items)
        self.assertEqual(best["total_usd"], results[0]["total_usd"])

    def test_fastest_deal_has_min_days(self):
        """get_fastest_deal returns option with minimum delivery days."""
        fastest = self.comparator.get_fastest_deal(self.items)
        results = self.comparator.compare(self.items)
        min_days = min(r["delivery_days"] for r in results)
        self.assertEqual(fastest["delivery_days"], min_days)


class TestOptimizer(unittest.TestCase):
    """Tests for CartOptimizer service."""

    def setUp(self):
        self.optimizer = CartOptimizer(usd_to_kzt=450.0)
        self.groups = [
            [
                PhysicalItem("Headphones", 200.0, "Electronics", "Amazon", 0.3, 14),
                PhysicalItem("Headphones", 150.0, "Electronics", "Alibaba", 0.3, 25),
            ],
            [
                PhysicalItem("Sneakers", 120.0, "Footwear", "eBay", 0.8, 14),
            ],
        ]

    def test_optimize_returns_selections(self):
        """optimize() returns a result with 'selections' key."""
        result = self.optimizer.optimize(self.groups)
        self.assertIn("selections", result)

    def test_optimize_selection_count(self):
        """Optimizer returns one selection per product group."""
        result = self.optimizer.optimize(self.groups)
        self.assertEqual(len(result["selections"]), 2)

    def test_apply_coupons_reduces_total(self):
        """Valid coupons reduce total price."""
        c1 = Coupon("TEST01", "percent", 10, "Amazon", "2026-12-31")
        discounted = self.optimizer.apply_coupons(100.0, [c1])
        self.assertLess(discounted, 100.0)

    def test_apply_no_valid_coupons(self):
        """Expired coupons do not reduce total."""
        c_expired = Coupon("OLDCD1", "percent", 10, "Amazon", "2020-01-01")
        discounted = self.optimizer.apply_coupons(100.0, [c_expired])
        self.assertAlmostEqual(discounted, 100.0)


class TestPlatformModel(unittest.TestCase):
    """Tests for Platform model."""

    def setUp(self):
        self.platform = Platform("Amazon")
        self.item = PhysicalItem("Book", 15.0, "Books", "Amazon", 0.3, 14)
        self.platform.add_item(self.item)

    def test_platform_name(self):
        self.assertEqual(self.platform.name, "Amazon")

    def test_platform_region(self):
        self.assertEqual(self.platform.region, "USA")

    def test_platform_item_count(self):
        self.assertEqual(len(self.platform.get_items()), 1)

    def test_platform_search_found(self):
        results = self.platform.search_items("book")
        self.assertEqual(len(results), 1)

    def test_platform_search_not_found(self):
        results = self.platform.search_items("zyxw")
        self.assertEqual(len(results), 0)

    def test_invalid_platform_raises(self):
        with self.assertRaises(ValueError):
            Platform("FakeMall")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestCollections(unittest.TestCase):
    """Explicit tests for tuples, sets, dicts, lists — Data Management section."""

    def test_platform_tuple_unpacking(self):
        """Platform metadata stored as tuple (region, currency, url)."""
        p = Platform("Amazon")
        # Tuple value: ("USA", "USD", "amazon.com")
        raw = Platform.KNOWN_PLATFORMS["Amazon"]
        self.assertIsInstance(raw, tuple)
        self.assertEqual(len(raw), 3)

    def test_platform_supported_currencies_is_set(self):
        """SUPPORTED_CURRENCIES should be a set."""
        self.assertIsInstance(Platform.SUPPORTED_CURRENCIES, set)
        self.assertIn("USD", Platform.SUPPORTED_CURRENCIES)

    def test_platform_categories_set_deduplicates(self):
        """Adding same category twice results in only one entry in set."""
        p = Platform("Amazon")
        item1 = PhysicalItem("Phone A", 200.0, "Electronics", "Amazon", 0.3, 14)
        item2 = PhysicalItem("Phone B", 250.0, "Electronics", "Amazon", 0.4, 14)
        p.add_item(item1)
        p.add_item(item2)
        self.assertEqual(len(p.categories), 1)
        self.assertIn("Electronics", p.categories)

    def test_weight_units_is_tuple(self):
        """WEIGHT_UNITS constant should be a tuple."""
        from services.calculator import WEIGHT_UNITS
        self.assertIsInstance(WEIGHT_UNITS, tuple)
        self.assertIn("kg", WEIGHT_UNITS)

    def test_duty_free_categories_is_set(self):
        """DUTY_FREE_CATEGORIES should be a set."""
        from services.calculator import DUTY_FREE_CATEGORIES
        self.assertIsInstance(DUTY_FREE_CATEGORIES, set)
        self.assertIn("Books", DUTY_FREE_CATEGORIES)


class TestKeywordArgs(unittest.TestCase):
    """Test functions demonstrating positional and keyword arguments."""

    def test_calculate_customs_default_category(self):
        """Default keyword arg category='General' applies duty."""
        from services.calculator import calculate_customs_duty
        duty = calculate_customs_duty(300.0)   # only positional
        self.assertGreater(duty, 0)

    def test_calculate_customs_duty_free_category(self):
        """Keyword arg category='Books' results in zero duty."""
        from services.calculator import calculate_customs_duty
        duty = calculate_customs_duty(300.0, category="Books")
        self.assertEqual(duty, 0.0)

    def test_calculate_final_price_keyword_no_customs(self):
        """include_customs=False keyword arg skips duty."""
        result = calculate_final_price(250.0, 20.0, include_customs=False)
        self.assertEqual(result["customs_duty_usd"], 0.0)

    def test_convert_weight_default_to_unit(self):
        """Default keyword arg to_unit='kg' is used when not specified."""
        from services.calculator import convert_weight
        result = convert_weight(2.0, "lb")   # to_unit defaults to 'kg'
        self.assertAlmostEqual(result, 0.907184, places=3)

    def test_convert_weight_explicit_keyword(self):
        """Explicit keyword arg to_unit='oz' converts correctly."""
        from services.calculator import convert_weight
        result = convert_weight(1.0, "kg", to_unit="oz")
        self.assertAlmostEqual(result, 35.274, places=2)

    def test_invalid_weight_unit_raises(self):
        """Invalid unit raises ValueError — tuple membership check."""
        from services.calculator import convert_weight
        with self.assertRaises(ValueError):
            convert_weight(1.0, "gallon")


class TestRandomAndGenerators(unittest.TestCase):
    """Tests for random module and custom iterator/generator."""

    def test_generate_coupon_code_format(self):
        """Generated coupon code matches expected format."""
        from services.calculator import generate_coupon_code
        code = generate_coupon_code(prefix="TEST", length=4)
        self.assertTrue(code.startswith("TEST"))
        self.assertEqual(len(code), 8)  # 4 prefix + 4 random

    def test_generate_coupon_code_default_prefix(self):
        """Default prefix is 'SHOP'."""
        from services.calculator import generate_coupon_code
        code = generate_coupon_code()
        self.assertTrue(code.startswith("SHOP"))

    def test_generate_coupon_code_is_string(self):
        """Coupon code is always a string."""
        from services.calculator import generate_coupon_code
        code = generate_coupon_code()
        self.assertIsInstance(code, str)

    def test_cart_iterator_class(self):
        """CartIterator correctly iterates all entries."""
        from models.cart import CartIterator
        item1 = PhysicalItem("A", 10.0, "X", "Amazon", 0.5, 7)
        item2 = PhysicalItem("B", 20.0, "Y", "eBay", 0.5, 7)
        shipper = USAShipper("Shipito")
        entries = [
            {"item": item1, "shipper": shipper, "coupon": None},
            {"item": item2, "shipper": shipper, "coupon": None},
        ]
        iterator = CartIterator(entries)
        collected = list(iterator)
        self.assertEqual(len(collected), 2)

    def test_cart_iterator_stop_iteration(self):
        """CartIterator raises StopIteration when exhausted."""
        from models.cart import CartIterator
        it = CartIterator([])
        with self.assertRaises(StopIteration):
            next(it)

    def test_shipper_generator(self):
        """get_all_shippers() generator yields BaseShipper instances."""
        from models.shipper import get_all_shippers, BaseShipper
        shippers = list(get_all_shippers())
        self.assertGreater(len(shippers), 0)
        for s in shippers:
            self.assertIsInstance(s, BaseShipper)
