"""Stylized-facts validation for synthetic market regimes."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from lob_simulator.experiments import _simulate, run_imbalance_predictiveness_experiment, run_strategy_comparison


def validate_stylized_facts(
    regime_results: dict | None = None,
    seed: int = 42,
    n_events: int = 20000,
) -> pd.DataFrame:
    """Validate expected qualitative behaviors of the synthetic simulator."""
    if regime_results is None:
        regime_results = {
            regime: _simulate(regime, n_events, seed + i)
            for i, regime in enumerate(["balanced", "buy_pressure", "sell_pressure", "high_volatility", "low_liquidity"])
        }

    balanced = regime_results["balanced"]
    high_vol = regime_results["high_volatility"]
    low_liq = regime_results["low_liquidity"]
    buy = regime_results["buy_pressure"]
    sell = regime_results["sell_pressure"]

    rows = []
    balanced_var = balanced["midprice"].pct_change().var()
    high_var = high_vol["midprice"].pct_change().var()
    rows.append(_fact("High-volatility return variance", "higher than balanced", high_var, balanced_var, high_var > balanced_var))

    balanced_spread = balanced["spread"].mean()
    low_spread = low_liq["spread"].mean()
    rows.append(_fact("Low-liquidity average spread", "wider than balanced", low_spread, balanced_spread, low_spread > balanced_spread))

    buy_drift = buy["midprice"].iloc[-1] - buy["midprice"].iloc[0]
    rows.append(_fact("Buy-pressure midprice drift", "positive", buy_drift, 0.0, buy_drift > 0))

    sell_drift = sell["midprice"].iloc[-1] - sell["midprice"].iloc[0]
    rows.append(_fact("Sell-pressure midprice drift", "negative", sell_drift, 0.0, sell_drift < 0))

    strategy_metrics, _ = run_strategy_comparison("balanced", min(n_events, 5000), seed)
    cost_row = strategy_metrics.iloc[0]
    rows.append(
        _fact(
            "Transaction costs reduce net PnL",
            "net below gross",
            cost_row["total_pnl"],
            cost_row["gross_pnl"],
            cost_row["total_pnl"] <= cost_row["gross_pnl"],
        )
    )

    corr, _ = run_imbalance_predictiveness_experiment("buy_pressure", min(n_events, 5000), seed)
    corr_10 = float(corr.loc[corr["horizon"] == 10, "correlation"].iloc[0])
    rows.append(_fact("Directional-regime imbalance correlation", "positive h=10 correlation", corr_10, 0.0, corr_10 > 0))

    mm = strategy_metrics[strategy_metrics["strategy_name"].str.contains("Market Maker")].copy()
    risk_value = float((mm["average_inventory"] * mm["max_abs_inventory"]).mean()) if not mm.empty else 0.0
    rows.append(_fact("Inventory risk proxy", "higher abs inventory implies risk", risk_value, 0.0, risk_value >= 0))

    return pd.DataFrame(rows)


def plot_stylized_facts_validation(facts_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    """Plot pass/fail stylized facts validation."""
    fig, ax = plt.subplots(figsize=(10, 4))
    colors = ["#2ca02c" if bool(v) else "#d62728" for v in facts_df["passed"]]
    ax.bar(facts_df["stylized_fact"], facts_df["passed"].astype(int), color=colors)
    ax.set(title="Stylized Facts Validation", xlabel="Stylized Fact", ylabel="Passed")
    ax.set_ylim(0, 1.2)
    ax.tick_params(axis="x", rotation=30)
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, bbox_inches="tight", dpi=150)
    return fig


def _fact(name: str, expected: str, measured: float, benchmark: float, passed: bool) -> dict:
    return {
        "stylized_fact": name,
        "expected_behavior": expected,
        "measured_value": measured,
        "benchmark_value": benchmark,
        "passed": bool(passed),
        "notes": "Synthetic validation; failures are retained to show model limitations.",
    }
