"""
main.py - Entry point for Smart Shopper application.
Orchestrates all modules into a unified CLI system.

Smart Shopper: Cross-Border Price Optimizer for Kazakhstan
Author: Solo project
"""

import sys
import os

# Add project root to path for clean imports
sys.path.insert(0, os.path.dirname(__file__))

from ui.menu import run


def main():
    """Launch the Smart Shopper CLI application."""
    try:
        run()
    except KeyboardInterrupt:
        print("\n\n  👋 Interrupted. Goodbye!\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
