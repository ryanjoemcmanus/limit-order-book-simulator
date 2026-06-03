from lob_simulator.order_book import LimitOrderBook


def test_market_buy_consumes_best_ask():
    book = LimitOrderBook()
    ask_id = book.add_limit_order("sell", 100.01, 100)
    trades = book.add_market_order("buy", 60)
    assert trades[0]["resting_order_id"] == ask_id
    assert book.orders[ask_id].quantity == 40


def test_market_sell_consumes_best_bid():
    book = LimitOrderBook()
    bid_id = book.add_limit_order("buy", 99.99, 100)
    trades = book.add_market_order("sell", 100)
    assert trades[0]["resting_order_id"] == bid_id
    assert book.get_best_bid() is None


def test_limit_buy_crossing_ask_executes_immediately():
    book = LimitOrderBook()
    book.add_limit_order("sell", 100.00, 100)
    incoming_id = book.add_limit_order("buy", 100.01, 100)
    assert book.orders[incoming_id].status == "filled"
    assert book.get_best_ask() is None


def test_limit_sell_crossing_bid_executes_immediately():
    book = LimitOrderBook()
    book.add_limit_order("buy", 100.00, 100)
    incoming_id = book.add_limit_order("sell", 99.99, 100)
    assert book.orders[incoming_id].status == "filled"
    assert book.get_best_bid() is None


def test_partial_fills_work():
    book = LimitOrderBook()
    ask_id = book.add_limit_order("sell", 100.00, 200)
    book.add_market_order("buy", 75)
    assert book.orders[ask_id].status == "partially_filled"
    assert book.orders[ask_id].quantity == 125


def test_fifo_priority_at_same_price_level():
    book = LimitOrderBook()
    first = book.add_limit_order("sell", 100.00, 100)
    second = book.add_limit_order("sell", 100.00, 100)
    trades = book.add_market_order("buy", 150)
    assert trades[0]["resting_order_id"] == first
    assert trades[1]["resting_order_id"] == second
