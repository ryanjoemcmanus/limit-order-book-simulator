import pandas as pd

from lob_simulator.strategy import OrderImbalanceStrategy


def test_positive_imbalance_creates_buy_signal():
    assert OrderImbalanceStrategy().generate_signal({"order_imbalance_top_5": 0.5}) == 1


def test_negative_imbalance_creates_sell_signal():
    assert OrderImbalanceStrategy().generate_signal({"order_imbalance_top_5": -0.5}) == -1


def test_small_imbalance_creates_no_signal():
    assert OrderImbalanceStrategy().generate_signal({"order_imbalance_top_5": 0.05}) == 0


def test_max_position_is_respected():
    df = pd.DataFrame({"order_imbalance_top_5": [1.0] * 5})
    strategy = OrderImbalanceStrategy(max_position=200, trade_size=100)
    result = strategy.generate_signals(df)
    assert result["executable_signal"].tolist() == [1, 1, 0, 0, 0]
