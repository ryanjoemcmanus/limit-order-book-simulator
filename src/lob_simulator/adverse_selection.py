"""Adverse selection analysis for passive fills."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def compute_adverse_selection(
    trades_df: pd.DataFrame,
    market_df: pd.DataFrame,
    horizons: Iterable[int] = (1, 5, 10, 50),
) -> pd.DataFrame:
    """Compare fill prices to future midprices at multiple horizons."""
    if trades_df.empty or market_df.empty:
        return pd.DataFrame(
            columns=[
                "timestamp",
                "side",
                "fill_price",
                "fill_quantity",
                "horizon",
                "midprice_at_fill",
                "future_midprice",
                "adverse_selection",
                "signed_future_move",
                "favorable_fill",
            ]
        )

    market = market_df.reset_index(drop=True)
    rows: list[dict] = []
    for _, trade in trades_df.iterrows():
        timestamp = trade.get("timestamp")
        idx_candidates = market.index[market["timestamp"] >= timestamp].tolist()
        if not idx_candidates:
            continue
        idx = idx_candidates[0]
        side = trade.get("side")
        fill_price = float(trade.get("fill_price", trade.get("price")))
        fill_qty = int(trade.get("fill_quantity", trade.get("quantity")))
        mid_at_fill = float(market.loc[idx, "midprice"])
        for horizon in horizons:
            future_idx = min(idx + int(horizon), len(market) - 1)
            future_mid = float(market.loc[future_idx, "midprice"])
            if side == "buy":
                adverse = fill_price - future_mid
                signed_move = future_mid - mid_at_fill
                favorable = future_mid > fill_price
            else:
                adverse = future_mid - fill_price
                signed_move = mid_at_fill - future_mid
                favorable = future_mid < fill_price
            rows.append(
                {
                    "timestamp": timestamp,
                    "side": side,
                    "fill_price": fill_price,
                    "fill_quantity": fill_qty,
                    "horizon": int(horizon),
                    "midprice_at_fill": mid_at_fill,
                    "future_midprice": future_mid,
                    "adverse_selection": adverse,
                    "signed_future_move": signed_move,
                    "favorable_fill": bool(favorable),
                }
            )
    return pd.DataFrame(rows)


def summarize_adverse_selection(adverse_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize adverse selection by horizon and fill side."""
    if adverse_df.empty:
        return pd.DataFrame(
            columns=[
                "horizon",
                "side",
                "mean_adverse_selection",
                "median_adverse_selection",
                "favorable_fill_rate",
                "number_of_fills",
            ]
        )
    grouped = adverse_df.groupby(["horizon", "side"], dropna=False)
    return grouped.agg(
        mean_adverse_selection=("adverse_selection", "mean"),
        median_adverse_selection=("adverse_selection", "median"),
        favorable_fill_rate=("favorable_fill", "mean"),
        number_of_fills=("adverse_selection", "size"),
    ).reset_index()


def plot_adverse_selection_summary(summary_df: pd.DataFrame, output_path: str | Path | None = None) -> plt.Figure:
    """Plot mean adverse selection by horizon and side."""
    fig, ax = plt.subplots(figsize=(8, 4))
    if not summary_df.empty:
        for side, group in summary_df.groupby("side"):
            ax.plot(group["horizon"], group["mean_adverse_selection"], marker="o", label=str(side))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(title="Adverse Selection by Horizon", xlabel="Horizon", ylabel="Mean Adverse Selection")
    ax.legend()
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, bbox_inches="tight", dpi=150)
    return fig
