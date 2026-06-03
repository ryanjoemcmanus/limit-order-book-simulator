"""Approximate PnL attribution for market-making backtests."""

from __future__ import annotations

import pandas as pd


def calculate_market_making_pnl_attribution(backtest_df: pd.DataFrame, trades_df: pd.DataFrame | None = None) -> dict:
    """Calculate approximate market-making PnL attribution.

    The decomposition is deliberately simple: it separates net PnL, explicit
    transaction costs, approximate spread capture, inventory mark-to-market,
    and an adverse-selection proxy recorded by the market-making backtester.
    """
    if backtest_df.empty:
        return _empty_attribution()

    net_pnl = float(backtest_df["equity"].iloc[-1])
    transaction_costs = float(backtest_df["transaction_costs"].iloc[-1]) if "transaction_costs" in backtest_df else 0.0
    spread_capture = float(backtest_df["spread_capture"].iloc[-1]) if "spread_capture" in backtest_df else 0.0
    adverse = float(backtest_df["adverse_selection_cost"].iloc[-1]) if "adverse_selection_cost" in backtest_df else 0.0
    number_of_fills = int(backtest_df["number_of_fills"].iloc[-1]) if "number_of_fills" in backtest_df else 0
    inventory_value = backtest_df["inventory"] * backtest_df["midprice"].ffill().fillna(0)
    inventory_pnl = float(inventory_value.iloc[-1] - inventory_value.iloc[0]) if len(inventory_value) else 0.0
    avg_inventory = float(backtest_df["inventory"].abs().mean())
    max_abs_inventory = int(backtest_df["inventory"].abs().max())

    return {
        "total_pnl": net_pnl,
        "gross_pnl": net_pnl + transaction_costs,
        "spread_capture": spread_capture,
        "inventory_pnl": inventory_pnl,
        "adverse_selection_cost": adverse,
        "transaction_costs": transaction_costs,
        "net_pnl": net_pnl,
        "number_of_fills": number_of_fills,
        "average_spread_capture_per_fill": spread_capture / number_of_fills if number_of_fills else 0.0,
        "average_inventory": avg_inventory,
        "max_abs_inventory": max_abs_inventory,
        "ending_inventory": int(backtest_df["inventory"].iloc[-1]),
        "inventory_penalty_proxy": float(backtest_df["inventory"].var(ddof=0)),
    }


def pnl_attribution_to_frame(attribution_dict: dict) -> pd.DataFrame:
    """Convert an attribution dictionary to a two-column DataFrame."""
    return pd.DataFrame({"metric": list(attribution_dict.keys()), "value": list(attribution_dict.values())})


def _empty_attribution() -> dict:
    return {
        "total_pnl": 0.0,
        "gross_pnl": 0.0,
        "spread_capture": 0.0,
        "inventory_pnl": 0.0,
        "adverse_selection_cost": 0.0,
        "transaction_costs": 0.0,
        "net_pnl": 0.0,
        "number_of_fills": 0,
        "average_spread_capture_per_fill": 0.0,
        "average_inventory": 0.0,
        "max_abs_inventory": 0,
        "ending_inventory": 0,
        "inventory_penalty_proxy": 0.0,
    }
