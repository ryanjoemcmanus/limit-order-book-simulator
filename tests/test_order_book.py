from lob_simulator.order_book import LimitOrderBook


def test_adding_limit_buy_order_creates_best_bid():
    book = LimitOrderBook()
    book.add_limit_order("buy", 100.0, 100)
    assert book.get_best_bid() == 100.0


def test_adding_limit_sell_order_creates_best_ask():
    book = LimitOrderBook()
    book.add_limit_order("sell", 100.1, 100)
    assert book.get_best_ask() == 100.1


def test_cancellation_removes_order():
    book = LimitOrderBook()
    order_id = book.add_limit_order("buy", 100.0, 100)
    assert book.cancel_order(order_id) is True
    assert book.get_best_bid() is None


def test_cancelling_nonexistent_order_returns_false():
    assert LimitOrderBook().cancel_order(12345) is False


def test_spread_and_midprice_compute_correctly():
    book = LimitOrderBook()
    book.add_limit_order("buy", 99.99, 100)
    book.add_limit_order("sell", 100.01, 100)
    assert round(book.get_spread(), 2) == 0.02
    assert book.get_midprice() == 100.0
