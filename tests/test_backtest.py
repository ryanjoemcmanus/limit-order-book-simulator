import pandas as pd

from lob_simulator.backtest import Backtester
from lob_simulator.strategy import OrderImbalanceStrategy


def _df(signal):
    return pd.DataFrame(
        {
            "timestamp": [1],
            "best_bid": [99.99],
            "best_ask": [100.01],
            "midprice": [100.0],
            "order_imbalance_top_5": [signal],
        }
    )


def test_buy_signal_increases_position():
    result = Backtester(_df(1.0), OrderImbalanceStrategy()).run()
    assert result.loc[0, "position"] == 100


def test_sell_signal_decreases_position():
    result = Backtester(_df(-1.0), OrderImbalanceStrategy()).run()
    assert result.loc[0, "position"] == -100


def test_transaction_costs_are_applied():
    result = Backtester(_df(1.0), OrderImbalanceStrategy(transaction_cost_bps=10)).run()
    assert result.loc[0, "transaction_cost"] > 0


def test_equity_updates_with_midprice():
    result = Backtester(_df(1.0), OrderImbalanceStrategy()).run()
    assert result.loc[0, "equity"] != 0


def test_missing_bid_ask_prevents_trading():
    df = _df(1.0)
    df["best_ask"] = None
    result = Backtester(df, OrderImbalanceStrategy()).run()
    assert result.loc[0, "position"] == 0
