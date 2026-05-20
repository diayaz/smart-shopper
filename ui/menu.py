"""
menu.py - Command-line interface for Smart Shopper.
Handles all user interaction and menu navigation.
"""

import sys
import re
from models.item import PhysicalItem, DigitalItem
from models.shipper import USAShipper, ChinaShipper, EuropeShipper
from models.coupon import Coupon
from models.cart import ShoppingCart
from models.platform import Platform
from services.comparator import PriceComparator
from services.optimizer import CartOptimizer
from services.calculator import format_price_table, calculate_final_price, convert_usd_to_kzt
from services.persistence import (save_products_json, load_products_json,
                                   save_coupons_csv, load_coupons_csv)


# ── Input validation helpers ───────────────────────────────────────────────

def get_float(prompt: str, min_val: float = 0.01) -> float:
    """Prompt user for a positive float. Loops until valid."""
    while True:
        raw = input(prompt).strip()
        if re.match(r'^\d+(\.\d+)?$', raw) and float(raw) >= min_val:
            return float(raw)
        print(f"  ⚠ Please enter a number >= {min_val}.")


def get_int(prompt: str, min_val: int = 1) -> int:
    """Prompt user for a positive integer."""
    while True:
        raw = input(prompt).strip()
        if re.match(r'^\d+$', raw) and int(raw) >= min_val:
            return int(raw)
        print(f"  ⚠ Please enter an integer >= {min_val}.")


def get_choice(prompt: str, options: list) -> str:
    """Prompt user to pick from a numbered list."""
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt}")
    while True:
        raw = input(prompt).strip()
        if re.match(r'^\d+$', raw) and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print(f"  ⚠ Enter a number between 1 and {len(options)}.")


# ── Demo data ──────────────────────────────────────────────────────────────

def load_demo_data() -> tuple:
    """Return demo items and coupons for quick testing."""
    items = [
        PhysicalItem("Sony WH-1000XM5", 279.99, "Electronics", "Amazon", 0.25, 14),
        PhysicalItem("Sony WH-1000XM5", 235.00, "Electronics", "eBay", 0.25, 14),
        PhysicalItem("Sony WH-1000XM5", 189.00, "Electronics", "Alibaba", 0.25, 25),
        PhysicalItem("Lego Technic Set", 89.99, "Toys", "Amazon", 1.2, 14),
        PhysicalItem("Lego Technic Set", 72.00, "Toys", "AliExpress", 1.2, 30),
        PhysicalItem("Nike Air Max 270", 120.00, "Footwear", "Amazon", 0.9, 14),
        PhysicalItem("Nike Air Max 270", 98.00, "Footwear", "eBay", 0.9, 14),
        DigitalItem("Adobe Creative Cloud", 54.99, "Software", "Amazon", "subscription"),
    ]
    coupons = [
        Coupon("SAVE10", "percent", 10, "Amazon", "2026-12-31"),
        Coupon("AMZ20OFF", "fixed", 20, "Amazon", "2026-12-31"),
        Coupon("EBAY5", "percent", 5, "eBay", "2026-12-31"),
    ]
    return items, coupons


# ── Menu sections ──────────────────────────────────────────────────────────

def menu_compare_prices(usd_to_kzt: float):
    """Compare prices for a product across platforms."""
    print("\n" + "═" * 60)
    print("  📊 PRICE COMPARISON")
    print("═" * 60)

    items, _ = load_demo_data()

    # Group by name using a set of unique names
    unique_names = list({item.name for item in items if hasattr(item, "weight_kg")})
    unique_names.sort()

    print("\nAvailable products in demo database:")
    product_name = get_choice("Select product: ", unique_names)

    group = [i for i in items if i.name == product_name]
    comparator = PriceComparator(usd_to_kzt)
    results = comparator.compare(group)

    print(format_price_table(results, usd_to_kzt))

    # Best deal summary
    best = results[0]
    print(f"\n  💡 Best deal: {best['platform']} via {best['shipper']}")
    print(f"     Total: ${best['total_usd']:.2f}  |  ₸{best['total_kzt']:,.0f}  |  {best['delivery_days']} days")

    # Kaspi comparison
    kaspi_price = get_float("\nEnter Kaspi.kz price for same item (USD equivalent, 0 to skip): ", 0)
    if kaspi_price > 0:
        savings = kaspi_price - best["total_usd"]
        if savings > 0:
            print(f"  ✅ You save ${savings:.2f} (₸{savings * usd_to_kzt:,.0f}) vs Kaspi!")
        else:
            print(f"  ❌ Kaspi is actually cheaper by ${abs(savings):.2f}")


def menu_build_cart(cart: ShoppingCart, usd_to_kzt: float):
    """Add items to shopping cart."""
    print("\n" + "═" * 60)
    print("  🛒 BUILD SHOPPING CART")
    print("═" * 60)

    items, coupons = load_demo_data()

    while True:
        print("\n  1. Add item to cart")
        print("  2. View cart")
        print("  3. Remove item")
        print("  4. Clear cart")
        print("  0. Back to main menu")

        choice = input("\n  Choice: ").strip()

        if choice == "1":
            unique_names = list({item.name for item in items})
            unique_names.sort()
            product_name = get_choice("  Select product: ", unique_names)

            group = [i for i in items if i.name == product_name]
            platforms = [i.platform_name for i in group]
            chosen_platform = get_choice("  Select platform: ", platforms)
            item = next(i for i in group if i.platform_name == chosen_platform)

            # Pick shipper if physical
            shipper = None
            if hasattr(item, "weight_kg"):
                region_shippers = {
                    "Amazon": ["Shipito", "MyUS", "Qwintry"],
                    "eBay": ["Shipito", "MyUS", "Qwintry"],
                    "Alibaba": ["Boxberry China", "CDEK China", "AliExpress Std"],
                    "AliExpress": ["Boxberry China", "CDEK China", "AliExpress Std"],
                    "Otto": ["Boxberry EU", "CDEK Europe"],
                }
                shipper_names = region_shippers.get(item.platform_name, [])
                if shipper_names:
                    shipper_name = get_choice("  Select shipper: ", shipper_names)
                    region = item.platform_name
                    if region in ("Amazon", "eBay"):
                        shipper = USAShipper(shipper_name)
                    elif region in ("Alibaba", "AliExpress"):
                        shipper = ChinaShipper(shipper_name)
                    else:
                        shipper = EuropeShipper(shipper_name)

            # Optional coupon
            applicable = [c for c in coupons if c.platform_name == item.platform_name and c.is_valid()]
            coupon = None
            if applicable:
                print(f"\n  Available coupons for {item.platform_name}:")
                coupon_opts = ["No coupon"] + [f"{c.code} ({c._discount_value}{'%' if c._discount_type == 'percent' else '$'} off)" for c in applicable]
                chosen = get_choice("  Apply coupon? ", coupon_opts)
                if chosen != "No coupon":
                    code = chosen.split(" ")[0]
                    coupon = next((c for c in applicable if c.code == code), None)

            cart.add_item(item, shipper, coupon)
            print(f"  ✅ Added {item.name} from {item.platform_name} to cart!")

        elif choice == "2":
            _display_cart(cart)

        elif choice == "3":
            name = input("  Enter item name to remove: ").strip()
            if cart.remove_item(name):
                print(f"  ✅ Removed '{name}' from cart.")
            else:
                print(f"  ⚠ Item '{name}' not found in cart.")

        elif choice == "4":
            cart.clear()
            print("  ✅ Cart cleared.")

        elif choice == "0":
            break


def _display_cart(cart: ShoppingCart):
    """Display cart contents in a formatted table."""
    entries = cart.summary()
    if not entries:
        print("  🛒 Cart is empty.")
        return

    print(f"\n  {'Item':<22} {'Platform':<12} {'Shipper':<16} {'Item$':<8} {'Ship$':<8} {'Total$':<9} {'Total₸':<12} {'Days'}")
    print("  " + "─" * 100)
    for e in entries:
        print(f"  {e['item']:<22} {e['platform']:<12} {e['shipper']:<16} "
              f"${e['price_usd']:<7.2f} ${e['shipping_usd']:<7.2f} "
              f"${e['total_usd']:<8.2f} ₸{e['total_kzt']:<11,.0f} {e['delivery_days']}")
    print("  " + "─" * 100)
    print(f"  {'TOTAL':<60} ${cart.get_total_usd():<8.2f} ₸{cart.get_total_kzt():,.0f}")


def menu_optimize(usd_to_kzt: float):
    """Run cart optimizer on demo wishlist."""
    print("\n" + "═" * 60)
    print("  ⚡ CART OPTIMIZER")
    print("═" * 60)
    print("  Finds the cheapest platform+shipper combo for each item.\n")

    items, _ = load_demo_data()

    # Group items by name
    names = list({i.name for i in items})
    groups = [[i for i in items if i.name == n] for n in names]

    optimizer = CartOptimizer(usd_to_kzt)
    result = optimizer.optimize(groups)

    print(f"  {'Product':<28} {'Platform':<12} {'Shipper':<16} {'Total$':<10} {'Days'}")
    print("  " + "─" * 80)
    for sel in result["selections"]:
        print(f"  {sel['item']:<28} {sel['platform']:<12} {sel['shipper']:<16} "
              f"${sel['total_usd']:<9.2f} {sel['delivery_days']}")
    print("  " + "─" * 80)
    print(f"  {'OPTIMIZED TOTAL':<56} ${result['total_usd']:.2f}")
    print(f"  {'IN TENGE':<56} ₸{result['total_kzt']:,.0f}")


def menu_save_load(cart: ShoppingCart):
    """Save/load data to/from files."""
    print("\n" + "═" * 60)
    print("  💾 SAVE / LOAD DATA")
    print("═" * 60)
    print("  1. Save cart items to JSON")
    print("  2. Load items from JSON")
    print("  3. Save coupons to CSV")
    print("  4. Load coupons from CSV")
    print("  0. Back")

    choice = input("\n  Choice: ").strip()
    items, coupons = load_demo_data()

    if choice == "1":
        cart_items = [e["item"] for e in cart.get_entries()]
        if not cart_items:
            print("  ⚠ Cart is empty. Add items first.")
        else:
            path = save_products_json(cart_items)
            print(f"  ✅ Saved {len(cart_items)} items to {path}")

    elif choice == "2":
        loaded = load_products_json()
        print(f"  ✅ Loaded {len(loaded)} items from JSON.")
        for item in loaded:
            print(f"     - {item.name} (${item.price_usd}) from {item.platform_name}")

    elif choice == "3":
        path = save_coupons_csv(coupons)
        print(f"  ✅ Saved {len(coupons)} coupons to {path}")

    elif choice == "4":
        loaded = load_coupons_csv()
        print(f"  ✅ Loaded {len(loaded)} coupons from CSV.")
        for c in loaded:
            print(f"     - {c.code}: {c.summary()['value']} {c.summary()['type']} off on {c.platform_name}")


# ── Main menu ──────────────────────────────────────────────────────────────

def run():
    """Main entry point for the CLI."""
    print("\n" + "╔" + "═" * 58 + "╗")
    print("║" + "  🛍  SMART SHOPPER — Cross-Border Price Optimizer".center(58) + "║")
    print("║" + "  Kazakhstan Edition".center(58) + "║")
    print("╚" + "═" * 58 + "╝")

    # Exchange rate setup
    print("\n  Current USD → KZT rate (press Enter for default 450):")
    raw = input("  Rate: ").strip()
    usd_to_kzt = float(raw) if re.match(r'^\d+(\.\d+)?$', raw) and float(raw) > 0 else 450.0
    print(f"  Using rate: 1 USD = {usd_to_kzt:,.0f} KZT\n")

    cart = ShoppingCart(usd_to_kzt)

    while True:
        print("\n" + "─" * 60)
        print("  MAIN MENU")
        print("─" * 60)
        print("  1. 📊 Compare prices across platforms")
        print("  2. 🛒 Build shopping cart")
        print("  3. ⚡ Optimize my wishlist")
        print("  4. 💾 Save / Load data")
        print("  5. ℹ  About shippers")
        print("  0. 🚪 Exit")
        print("─" * 60)

        choice = input("  Enter choice: ").strip()

        if choice == "1":
            menu_compare_prices(usd_to_kzt)
        elif choice == "2":
            menu_build_cart(cart, usd_to_kzt)
        elif choice == "3":
            menu_optimize(usd_to_kzt)
        elif choice == "4":
            menu_save_load(cart)
        elif choice == "5":
            _show_shippers()
        elif choice == "0":
            print("\n  👋 Goodbye! Happy shopping from Kazakhstan!\n")
            sys.exit(0)
        else:
            print("  ⚠ Invalid choice. Try again.")


def _show_shippers():
    """Display all available shippers."""
    from models.shipper import get_all_shippers
    print("\n" + "═" * 60)
    print("  🚚 AVAILABLE SHIPPERS")
    print("═" * 60)
    print(f"  {'Name':<16} {'From':<10} {'Rate/kg':<10} {'Fixed':<8} {'Days'}")
    print("  " + "─" * 55)
    for s in get_all_shippers():
        info = s.summary()
        print(f"  {info['name']:<16} {info['origin']:<10} ${info['rate_per_kg']:<9} ${info['fixed_fee']:<7} {info['delivery_days']}")
