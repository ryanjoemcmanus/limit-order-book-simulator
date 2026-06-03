from lob_simulator.etf_arbitrage import (
    backtest_etf_premium_strategy,
    compute_etf_premium_discount,
    simulate_synthetic_etf_data,
)


def test_synthetic_etf_data_has_nav_and_midprice():
    df = simulate_synthetic_etf_data(n_steps=100, seed=1)
    assert "nav" in df.columns
    assert "etf_midprice" in df.columns


def test_premium_discount_is_computed():
    df = simulate_synthetic_etf_data(n_steps=100, seed=1)
    result = compute_etf_premium_discount(df)
    assert "etf_premium_bps" in result.columns


def test_etf_backtest_returns_equity_and_nonnegative_costs():
    df = simulate_synthetic_etf_data(n_steps=200, seed=1)
    result = backtest_etf_premium_strategy(df)
    assert "equity" in result.columns
    assert "total_pnl" in result.columns
    assert (result["transaction_costs"] >= 0).all()
