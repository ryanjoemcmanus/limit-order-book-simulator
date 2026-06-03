import pandas as pd

from lob_simulator.adverse_selection import compute_adverse_selection, summarize_adverse_selection


def test_adverse_selection_returns_expected_horizons_and_signs():
    trades = pd.DataFrame(
        [
            {"timestamp": 1, "side": "buy", "fill_price": 100.0, "fill_quantity": 10},
            {"timestamp": 1, "side": "sell", "fill_price": 100.0, "fill_quantity": 10},
        ]
    )
    market = pd.DataFrame({"timestamp": [1, 2, 3], "midprice": [100.0, 99.0, 101.0]})
    result = compute_adverse_selection(trades, market, horizons=[1])
    assert set(result["horizon"]) == {1}
    buy = result[result["side"] == "buy"].iloc[0]
    sell = result[result["side"] == "sell"].iloc[0]
    assert buy["adverse_selection"] == 1.0
    assert sell["adverse_selection"] == -1.0


def test_adverse_selection_summary_columns():
    adverse = pd.DataFrame(
        {"horizon": [1], "side": ["buy"], "adverse_selection": [0.1], "favorable_fill": [True]}
    )
    summary = summarize_adverse_selection(adverse)
    assert "mean_adverse_selection" in summary.columns
    assert "favorable_fill_rate" in summary.columns
