"""Matplotlib plotting helpers."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def _save(fig: plt.Figure, output_path: str | Path | None) -> plt.Figure:
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, bbox_inches="tight", dpi=150)
    return fig


def plot_midprice(df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df["timestamp"], df["midprice"], color="#1f77b4")
    ax.set(title="Simulated Midprice", xlabel="Event Time", ylabel="Midprice")
    return _save(fig, output_path)


def plot_spread(df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df["timestamp"], df["spread"], color="#d62728")
    ax.set(title="Bid-Ask Spread", xlabel="Event Time", ylabel="Spread")
    return _save(fig, output_path)


def plot_order_imbalance(df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df["timestamp"], df["order_imbalance_top_5"], color="#2ca02c")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(title="Top-5 Order Imbalance", xlabel="Event Time", ylabel="Imbalance")
    return _save(fig, output_path)


def plot_imbalance_vs_future_return(df: pd.DataFrame, horizon: int = 10, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.scatter(df["order_imbalance_top_5"], df[f"future_return_h{horizon}"], alpha=0.25, s=8)
    ax.set(title=f"Imbalance vs Future Return (h={horizon})", xlabel="Top-5 Imbalance", ylabel="Future Return")
    return _save(fig, output_path)


def plot_cumulative_pnl(backtest_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(backtest_df["timestamp"], backtest_df["total_pnl"], color="#9467bd")
    ax.set(title="Cumulative PnL", xlabel="Event Time", ylabel="PnL")
    return _save(fig, output_path)


def plot_position(backtest_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(backtest_df["timestamp"], backtest_df["position"], color="#ff7f0e")
    ax.set(title="Inventory Over Time", xlabel="Event Time", ylabel="Position")
    return _save(fig, output_path)


def plot_regime_comparison(metrics_df: pd.DataFrame, metric: str = "total_pnl", output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(metrics_df["regime"], metrics_df[metric], color="#17becf")
    ax.set(title=f"Regime Comparison: {metric}", xlabel="Regime", ylabel=metric)
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, output_path)


def plot_threshold_sweep(results_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax1 = plt.subplots(figsize=(8, 4))
    ax1.plot(results_df["threshold"], results_df["total_pnl"], marker="o", label="Total PnL")
    ax1.set(title="Threshold Sweep", xlabel="Imbalance Threshold", ylabel="Total PnL")
    ax2 = ax1.twinx()
    ax2.plot(results_df["threshold"], results_df["number_of_trades"], marker="s", color="#d62728", label="Trades")
    ax2.set_ylabel("Number of Trades")
    return _save(fig, output_path)


def plot_bucketed_returns(bucket_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    pivot = bucket_df.pivot(index="imbalance_bucket", columns="horizon", values="average_future_return")
    fig, ax = plt.subplots(figsize=(9, 4))
    pivot.plot(kind="bar", ax=ax)
    ax.set(title="Average Future Return by Imbalance Bucket", xlabel="Imbalance Bucket", ylabel="Average Future Return")
    ax.tick_params(axis="x", rotation=25)
    return _save(fig, output_path)


def plot_strategy_comparison(
    metrics_df: pd.DataFrame,
    metric: str = "total_pnl",
    output_path: str | Path | None = None,
) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(metrics_df["strategy_name"], metrics_df[metric], color=["#1f77b4", "#2ca02c", "#ff7f0e"][: len(metrics_df)])
    ax.set(title=f"Strategy Comparison: {metric}", xlabel="Strategy", ylabel=metric)
    ax.tick_params(axis="x", rotation=20)
    return _save(fig, output_path)


def plot_market_maker_inventory(backtest_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(backtest_df["timestamp"], backtest_df["inventory"], color="#9467bd")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(title="Market-Maker Inventory", xlabel="Event Time", ylabel="Inventory")
    return _save(fig, output_path)


def plot_market_maker_quotes(backtest_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(backtest_df["timestamp"], backtest_df["midprice"], label="Midprice", color="black", linewidth=1)
    ax.plot(backtest_df["timestamp"], backtest_df["bid_quote"], label="Bid Quote", alpha=0.8)
    ax.plot(backtest_df["timestamp"], backtest_df["ask_quote"], label="Ask Quote", alpha=0.8)
    ax.set(title="Market-Maker Quotes", xlabel="Event Time", ylabel="Price")
    ax.legend()
    return _save(fig, output_path)


def plot_pnl_attribution(attribution_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    plot_df = attribution_df[attribution_df["metric"].isin(["spread_capture", "inventory_pnl", "adverse_selection_cost", "transaction_costs", "net_pnl"])]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(plot_df["metric"], plot_df["value"], color="#17becf")
    ax.set(title="Market-Making PnL Attribution", xlabel="Component", ylabel="Value")
    ax.tick_params(axis="x", rotation=25)
    return _save(fig, output_path)


def plot_adverse_selection(summary_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    from lob_simulator.adverse_selection import plot_adverse_selection_summary

    return plot_adverse_selection_summary(summary_df, output_path)


def plot_stylized_facts_validation(facts_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    from lob_simulator.stylized_facts import plot_stylized_facts_validation as _plot

    return _plot(facts_df, output_path)


def plot_etf_premium_discount(df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df["timestamp"], df["etf_premium_bps"], color="#d62728")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(title="Synthetic ETF Premium/Discount", xlabel="Time", ylabel="Premium (bps)")
    return _save(fig, output_path)


def plot_etf_strategy_pnl(backtest_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(backtest_df["timestamp"], backtest_df["total_pnl"], color="#2ca02c")
    ax.set(title="Synthetic ETF Arbitrage PnL", xlabel="Time", ylabel="PnL")
    return _save(fig, output_path)
