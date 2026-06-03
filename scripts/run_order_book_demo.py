"""Generate a small order book mechanics demo."""

import argparse
import logging

from lob_simulator.order_book import LimitOrderBook


def run_demo() -> dict:
    """Run the demo and return a compact summary."""
    book = LimitOrderBook()
    bid_id = book.add_limit_order("buy", 99.99, 500)
    ask_id = book.add_limit_order("sell", 100.01, 400)
    book.add_limit_order("buy", 99.98, 300)
    book.add_limit_order("sell", 100.02, 300)

    trades = book.add_market_order("buy", 250)
    cancelled = book.cancel_order(bid_id)

    return {
        "initial_ask_order_id": ask_id,
        "best_bid": book.get_best_bid(),
        "best_ask": book.get_best_ask(),
        "midprice": book.get_midprice(),
        "spread": book.get_spread(),
        "market_buy_trades": len(trades),
        "cancelled_bid": cancelled,
        "trade_history": book.get_trade_history(),
    }


def main(verbose: bool = False) -> dict:
    summary = run_demo()
    if verbose:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        printable = {key: value for key, value in summary.items() if key != "trade_history"}
        logging.info(printable)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="Print a compact summary.")
    args = parser.parse_args()
    main(verbose=args.verbose)
