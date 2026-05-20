# 🛍 Smart Shopper — Cross-Border Price Optimizer
### Kazakhstan Edition | Introduction to Programming 2 (Python)

---

## Project Overview

**Smart Shopper** is a command-line application that helps users in Kazakhstan find the cheapest way to purchase products from international platforms (Amazon, eBay, Alibaba, AliExpress, Otto) by factoring in:

- Item price on each platform
- Shipping cost via intermediary services (Shipito, MyUS, Boxberry, CDEK, etc.)
- Estimated delivery time to Kazakhstan
- Coupon/discount application
- KZT equivalent at live exchange rate
- Kazakhstan customs duty (15% above $200 threshold)

---

## Architecture & Class Hierarchy

```
BaseItem  (models/item.py)
├── PhysicalItem      — has weight, delivery days, requires a shipper
└── DigitalItem       — instant delivery, no shipping cost

BaseShipper  (models/shipper.py)
├── USAShipper        — Shipito, MyUS, Qwintry
├── ChinaShipper      — Boxberry China, CDEK China, AliExpress Std
└── EuropeShipper     — Boxberry EU, CDEK Europe

Platform  (models/platform.py)  — manages items listed on one store
Coupon    (models/coupon.py)    — percent or fixed discount with expiry
ShoppingCart (models/cart.py)   — aggregates Item + Shipper + Coupon entries

PriceComparator  (services/comparator.py)  — compares all platform+shipper combos
CartOptimizer    (services/optimizer.py)   — finds globally cheapest basket
CostCalculator   (services/calculator.py)  — customs duty, KZT conversion, formatting
Persistence      (services/persistence.py) — JSON (products) + CSV (coupons) I/O

CLI Menu         (ui/menu.py)              — all user interaction
```

---

## Logic Flow

```
main.py
  └── ui/menu.py  (run)
        ├── Set exchange rate
        ├── [1] Compare Prices
        │     └── PriceComparator.compare(items)
        │           ├── filter shippers by platform region
        │           ├── calculate item + shipping total
        │           └── sort by total_usd, display table
        ├── [2] Build Cart
        │     └── ShoppingCart.add_item(item, shipper, coupon)
        │           └── cart.summary() → display
        ├── [3] Optimize Wishlist
        │     └── CartOptimizer.optimize(item_groups)
        │           └── _best_for_group() per product
        └── [4] Save / Load
              ├── save_products_json / load_products_json
              └── save_coupons_csv  / load_coupons_csv
```

---

## Package Structure

```
smart_shopper/
├── main.py                  ← Entry point
├── requirements.txt
├── README.md
├── data/
│   ├── products.json        ← Saved products
│   └── coupons.csv          ← Saved coupons
├── models/
│   ├── __init__.py
│   ├── item.py              ← BaseItem, PhysicalItem, DigitalItem
│   ├── shipper.py           ← BaseShipper, USAShipper, ChinaShipper, EuropeShipper
│   ├── platform.py          ← Platform
│   ├── coupon.py            ← Coupon
│   └── cart.py              ← ShoppingCart
├── services/
│   ├── __init__.py
│   ├── comparator.py        ← PriceComparator + @log_action decorator
│   ├── optimizer.py         ← CartOptimizer (map/filter/lambda)
│   ├── calculator.py        ← Customs duty, KZT conversion, table formatter
│   └── persistence.py       ← JSON + CSV file I/O
├── ui/
│   ├── __init__.py
│   └── menu.py              ← Full CLI interface
└── tests/
    ├── __init__.py
    └── test_smart_shopper.py ← 40+ unit tests (unittest)
```

---

## Feature Coverage (Grading Checklist)

| Section | Requirement | Implementation |
|---|---|---|
| Foundation | Control flow, loops, I/O | `ui/menu.py` — while loop menu, if/else, input validation |
| Foundation | CLI interface | Formatted tables, emoji indicators, clear prompts |
| Data | Lists, dicts, sets, tuples | Platform items (list), shipper configs (dict), unique names (set) |
| Data | JSON + CSV persistence | `services/persistence.py` |
| OOP Core | Classes, encapsulation | All models use `_private` attributes + `@property` |
| OOP Advanced | Inheritance | `BaseItem→Physical/Digital`, `BaseShipper→USA/China/Europe` |
| OOP Advanced | Association | `ShoppingCart` aggregates Items+Shippers+Coupons |
| OOP Advanced | Polymorphism | `get_total_cost()` / `get_delivery_days()` overridden per subclass |
| Functions | Modular functions, kwargs | All services use clean functions with typed args |
| Functions | lambda, map, filter | `optimizer.py`: `filter(lambda c: ...)`, `map(lambda c: ...)` |
| Modules | Package structure | `models/`, `services/`, `ui/` each with `__init__.py` |
| Modules | Built-ins | `math`, `os`, `sys`, `re`, `json`, `csv`, `datetime` |
| Testing | 5+ unit tests | 40+ tests across 7 test classes |
| Decorators | `@log_action` | `services/comparator.py` — logs every comparison call |
| Iterators | Custom generator | `models/shipper.py`: `get_all_shippers()` generator; `ShoppingCart.iter_entries()` |
| Regex | Input validation | `re` used in `item.py`, `coupon.py`, `menu.py` |
| Planning | README design doc | This file |
| Quality | PEP8, docstrings | All files have module + function docstrings |
| Quality | Error handling | `try/except` in persistence; `ValueError` for invalid inputs |

---

## How to Run

```bash
# Run the application
python main.py

# Run all unit tests
python -m pytest tests/ -v
# or
python -m unittest tests/test_smart_shopper.py -v
```

---

## Sample Session

```
╔══════════════════════════════════════════════════════════╗
║      🛍  SMART SHOPPER — Cross-Border Price Optimizer    ║
║                   Kazakhstan Edition                     ║
╚══════════════════════════════════════════════════════════╝

  Current USD → KZT rate (press Enter for default 450):
  Rate: 450

  MAIN MENU
  1. 📊 Compare prices across platforms
  2. 🛒 Build shopping cart
  3. ⚡ Optimize my wishlist
  4. 💾 Save / Load data
  5. ℹ  About shippers
  0. 🚪 Exit

> 1

  📊 PRICE COMPARISON
  1. Sony WH-1000XM5

  [LOG] Running compare... done.

  Rank  Platform     Shipper          Item $     Ship $     Total $    Total ₸        Days
  ──────────────────────────────────────────────────────────────────────────────────────
  1     Alibaba      Boxberry China   $189.00    $4.00      $193.00    ₸86,850        25     ✅
  2     Amazon       Qwintry          $279.99    $10.50     $290.49    ₸130,721       16
  3     eBay         Shipito          $235.00    $10.00     $245.00    ₸110,250       14
```

---

## Individual Contributions

| Module | Description |
|---|---|
| `models/` | All domain entities: Item, Shipper, Platform, Coupon, Cart |
| `services/` | Business logic: comparison, optimization, calculation, persistence |
| `ui/` | CLI interface with input validation and formatted output |
| `tests/` | 40+ unit tests with 100% pass rate |
| `main.py` | Integration entry point |

*Solo project — all modules authored by one contributor.*
