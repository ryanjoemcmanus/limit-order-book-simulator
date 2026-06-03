import pandas as pd

from lob_simulator.market_maker import InventoryAwareMarketMaker
from lob_simulator.order_book import LimitOrderBook


def _row(imbalance=0.0):
    return pd.Series({"midprice": 100.0, "spread": 0.02, "best_bid": 99.99, "best_ask": 100.01, "order_imbalance_top_5": imbalance})


def test_quote_prices_are_valid_and_bid_less_than_ask():
    mm = InventoryAwareMarketMaker()
    quote = mm.compute_quote_prices(_row(), inventory=0)
    assert quote["bid_price"] < quote["ask_price"]


def test_inventory_skew_lowers_reservation_when_long_and_raises_when_short():
    mm = InventoryAwareMarketMaker()
    long_quote = mm.compute_quote_prices(_row(), inventory=500)
    short_quote = mm.compute_quote_prices(_row(), inventory=-500)
    assert long_quote["reservation_price"] < 100.0
    assert short_quote["reservation_price"] > 100.0


def test_imbalance_skew_moves_reservation_price():
    mm = InventoryAwareMarketMaker(use_inventory_skew=False)
    positive = mm.compute_quote_prices(_row(0.8), inventory=0)
    negative = mm.compute_quote_prices(_row(-0.8), inventory=0)
    assert positive["reservation_price"] > 100.0
    assert negative["reservation_price"] < 100.0


def test_max_inventory_prevents_more_bid_or_ask_exposure():
    book = LimitOrderBook()
    book.add_limit_order("buy", 99.99, 100)
    book.add_limit_order("sell", 100.01, 100)
    mm = InventoryAwareMarketMaker()
    long_quote = mm.generate_quotes(book, _row(), timestamp=10, inventory=1000)
    assert long_quote["bid_order_id"] is None
    mm.reset()
    short_quote = mm.generate_quotes(book, _row(), timestamp=20, inventory=-1000)
    assert short_quote["ask_order_id"] is None


def test_stale_quotes_are_cancelled():
    book = LimitOrderBook()
    book.add_limit_order("buy", 99.99, 100)
    book.add_limit_order("sell", 100.01, 100)
    mm = InventoryAwareMarketMaker(max_quote_age=1)
    quote = mm.generate_quotes(book, _row(), timestamp=10, inventory=0)
    cancelled = mm.cancel_stale_quotes(book, timestamp=11)
    assert quote["bid_order_id"] in cancelled or quote["ask_order_id"] in cancelled
