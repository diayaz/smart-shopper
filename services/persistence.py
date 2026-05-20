"""
persistence.py - Data persistence for Smart Shopper.
Save and load products (JSON) and coupons (CSV).
"""

import os
import json
import csv
from models.item import PhysicalItem, DigitalItem
from models.coupon import Coupon


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def _ensure_data_dir():
    """Create data directory if it doesn't exist."""
    os.makedirs(DATA_DIR, exist_ok=True)


# ── JSON: Products ────────────────────────────────────────────────────────────

def save_products_json(items: list, filename: str = "products.json") -> str:
    """
    Save a list of items to a JSON file.

    Args:
        items: List of BaseItem instances.
        filename: Target filename inside data/.

    Returns:
        Full path to saved file.
    """
    _ensure_data_dir()
    path = os.path.join(DATA_DIR, filename)
    data = [item.summary() for item in items]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def load_products_json(filename: str = "products.json") -> list:
    """
    Load items from a JSON file.

    Args:
        filename: Source filename inside data/.

    Returns:
        List of PhysicalItem or DigitalItem instances.
    """
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    items = []
    for d in data:
        try:
            if d.get("type") == "PhysicalItem":
                items.append(PhysicalItem(
                    d["name"], d["price_usd"], d["category"],
                    d["platform"], d["weight_kg"], d["delivery_days"]
                ))
            elif d.get("type") == "DigitalItem":
                items.append(DigitalItem(
                    d["name"], d["price_usd"], d["category"],
                    d["platform"], d.get("license_type", "single")
                ))
        except (KeyError, ValueError):
            continue  # skip malformed entries
    return items


# ── CSV: Coupons ──────────────────────────────────────────────────────────────

def save_coupons_csv(coupons: list, filename: str = "coupons.csv") -> str:
    """
    Save a list of coupons to a CSV file.

    Args:
        coupons: List of Coupon instances.
        filename: Target filename inside data/.

    Returns:
        Full path to saved file.
    """
    _ensure_data_dir()
    path = os.path.join(DATA_DIR, filename)
    fieldnames = ["code", "type", "value", "platform", "expiry", "valid"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in coupons:
            writer.writerow(c.summary())
    return path


def load_coupons_csv(filename: str = "coupons.csv") -> list:
    """
    Load coupons from a CSV file.

    Args:
        filename: Source filename inside data/.

    Returns:
        List of Coupon instances.
    """
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    coupons = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                expiry = row["expiry"] if row["expiry"] not in ("No expiry", "", "None") else None
                coupons.append(Coupon(
                    row["code"], row["type"], float(row["value"]),
                    row["platform"], expiry
                ))
            except (KeyError, ValueError):
                continue
    return coupons
