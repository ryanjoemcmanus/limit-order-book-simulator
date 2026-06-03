import pandas as pd

from lob_simulator.pnl_attribution import calculate_market_making_pnl_attribution


def test_pnl_attribution_returns_expected_keys():
    df = pd.DataFrame(
        {
            "equity": [0.0, 10.0],
            "transaction_costs": [0.0, 1.0],
            "spread_capture": [0.0, 2.0],
            "adverse_selection_cost": [0.0, 0.5],
            "number_of_fills": [0, 1],
            "inventory": [0, 100],
            "midprice": [100.0, 100.1],
        }
    )
    result = calculate_market_making_pnl_attribution(df)
    assert result["net_pnl"] == 10.0
    assert result["transaction_costs"] >= 0
    for key in ["spread_capture", "inventory_pnl", "ending_inventory", "inventory_penalty_proxy"]:
        assert key in result
