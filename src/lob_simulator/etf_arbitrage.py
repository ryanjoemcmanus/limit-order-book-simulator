"""Toy synthetic ETF premium/NAV arbitrage experiment."""

from __future__ import annotations

import numpy as np
import pandas as pd

from lob_simulator.metrics import calculate_max_drawdown, calculate_sharpe_ratio


def simulate_synthetic_etf_data(n_steps: int = 10000, n_assets: int = 5, seed: int = 42) -> pd.DataFrame:
    """Simulate underlying assets, ETF NAV, and ETF midprice deviations."""
    rng = np.random.default_rng(seed)
    weights = rng.dirichlet(np.ones(n_assets))
    asset_prices = np.zeros((n_steps, n_assets))
    asset_prices[0] = 100 + rng.normal(0, 2, n_assets)
    for t in range(1, n_steps):
        asset_prices[t] = asset_prices[t - 1] * (1 + rng.normal(0.00002, 0.0015, n_assets))
    nav = asset_prices @ weights
    premium_state = np.zeros(n_steps)
    for t in range(1, n_steps):
        premium_state[t] = 0.96 * premium_state[t - 1] + rng.normal(0, 0.0008)
    etf_midprice = nav * (1 + premium_state)
    data = {f"asset_{i + 1}": asset_prices[:, i] for i in range(n_assets)}
    df = pd.DataFrame(data)
    df["timestamp"] = np.arange(n_steps)
    df["nav"] = nav
    df["etf_midprice"] = etf_midprice
    return compute_etf_premium_discount(df)


def compute_etf_premium_discount(df: pd.DataFrame) -> pd.DataFrame:
    """Add ETF premium/discount columns."""
    result = df.copy()
    result["etf_premium"] = (result["etf_midprice"] - result["nav"]) / result["nav"]
    result["etf_premium_bps"] = result["etf_premium"] * 10_000
    return result


def backtest_etf_premium_strategy(
    df: pd.DataFrame,
    entry_threshold_bps: float = 10,
    exit_threshold_bps: float = 2,
    transaction_cost_bps: float = 1,
) -> pd.DataFrame:
    """Backtest a synthetic premium/discount convergence strategy."""
    data = compute_etf_premium_discount(df)
    position = 0
    cash = 0.0
    rows: list[dict] = []
    trade_count = 0
    costs = 0.0
    for _, row in data.iterrows():
        premium_bps = row["etf_premium_bps"]
        spread_value = row["etf_midprice"] - row["nav"]
        trade = 0
        if position == 0 and premium_bps > entry_threshold_bps:
            position = -1
            trade = -1
        elif position == 0 and premium_bps < -entry_threshold_bps:
            position = 1
            trade = 1
        elif position != 0 and abs(premium_bps) < exit_threshold_bps:
            trade = -position
            position = 0
        if trade != 0:
            trade_count += 1
            cost = abs(row["etf_midprice"]) * transaction_cost_bps / 10_000
            costs += cost
            cash -= trade * spread_value + cost
        equity = cash + position * spread_value
        rows.append(
            {
                "timestamp": row["timestamp"],
                "etf_midprice": row["etf_midprice"],
                "nav": row["nav"],
                "etf_premium_bps": premium_bps,
                "position": position,
                "cash": cash,
                "equity": equity,
                "total_pnl": equity,
                "trade": trade,
                "transaction_costs": costs,
                "number_of_trades": trade_count,
            }
        )
    result = pd.DataFrame(rows)
    returns = result["equity"].diff().fillna(0)
    result.attrs["metrics"] = {
        "total_pnl": float(result["equity"].iloc[-1]),
        "number_of_trades": trade_count,
        "sharpe_ratio": calculate_sharpe_ratio(returns),
        "max_drawdown": calculate_max_drawdown(result["equity"]),
        "transaction_costs": costs,
    }
    return result


def run_etf_arbitrage_experiment(seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the synthetic ETF premium/NAV experiment."""
    data = simulate_synthetic_etf_data(seed=seed)
    backtest = backtest_etf_premium_strategy(data)
    return data, backtest
