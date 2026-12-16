"""Try: python demo/bookshop.py atlas journal journal"""
import argparse

from checkout import checkout
from inventory import CATALOG


def main():
    parser = argparse.ArgumentParser(description="Bookshop till • 10% off three or more items")
    parser.add_argument("items", nargs="+", choices=sorted(CATALOG))
    args = parser.parse_args()
    try:
        amount = checkout(args.items)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"{len(args.items)} items | INR {amount // 100}.{amount % 100:02d}")


if __name__ == "__main__":
    main()
