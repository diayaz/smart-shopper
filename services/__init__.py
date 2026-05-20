"""Services package for Smart Shopper."""
from .comparator import PriceComparator
from .optimizer import CartOptimizer
from .calculator import calculate_final_price, calculate_customs_duty, format_price_table
from .persistence import save_products_json, load_products_json, save_coupons_csv, load_coupons_csv
