from lob_simulator.features import add_future_returns, compute_book_features, compute_order_imbalance
from lob_simulator.order_book import LimitOrderBook

import pandas as pd


def test_order_imbalance_formula_works():
    assert compute_order_imbalance(150, 50) == 0.5


def test_division_by_zero_handled():
    assert compute_order_imbalance(0, 0) == 0.0


def test_feature_dict_contains_expected_keys():
    book = LimitOrderBook()
    book.add_limit_order("buy", 99.99, 100)
    book.add_limit_order("sell", 100.01, 200)
    features = compute_book_features(book, timestamp=1)
    for key in ["best_bid", "best_ask", "midprice", "spread", "order_imbalance_top_5"]:
        assert key in features


def test_future_returns_are_added_correctly():
    df = pd.DataFrame({"midprice": [100.0, 101.0, 99.0]})
    result = add_future_returns(df, horizons=[1])
    assert result.loc[0, "future_midprice_h1"] == 101.0
    assert result.loc[0, "future_direction_h1"] == 1
    assert result.loc[1, "future_direction_h1"] == -1
