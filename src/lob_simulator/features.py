"""Market microstructure feature calculations."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

from lob_simulator.order_book import LimitOrderBook


def compute_order_imbalance(bid_volume: float, ask_volume: float) -> float:
    """Compute normalized order imbalance."""
    denominator = bid_volume + ask_volume
    if denominator == 0:
        return 0.0
    return float((bid_volume - ask_volume) / denominator)


def compute_book_features(book: LimitOrderBook, timestamp: int | float | None = None, levels: int = 5) -> dict:
    """Compute a compact feature vector from current book state."""
    top = book.get_top_of_book()
    bid_depth = book.get_depth("buy", levels)
    ask_depth = book.get_depth("sell", levels)
    bid_top_1 = bid_depth[0][1] if bid_depth else 0
    ask_top_1 = ask_depth[0][1] if ask_depth else 0
    bid_top_n = sum(qty for _, qty in bid_depth)
    ask_top_n = sum(qty for _, qty in ask_depth)
    trades = book.trades

    return {
        "timestamp": timestamp,
        "best_bid": top["best_bid"],
        "best_ask": top["best_ask"],
        "midprice": top["midprice"],
        "spread": top["spread"],
        "bid_volume_top_1": bid_top_1,
        "ask_volume_top_1": ask_top_1,
        "bid_volume_top_5": bid_top_n,
        "ask_volume_top_5": ask_top_n,
        "order_imbalance_top_1": compute_order_imbalance(bid_top_1, ask_top_1),
        "order_imbalance_top_5": compute_order_imbalance(bid_top_n, ask_top_n),
        "total_bid_depth": sum(qty for _, qty in book.get_depth("buy", levels=50)),
        "total_ask_depth": sum(qty for _, qty in book.get_depth("sell", levels=50)),
        "last_trade_price": trades[-1]["price"] if trades else np.nan,
        "last_trade_quantity": trades[-1]["quantity"] if trades else 0,
    }


def add_future_returns(df: pd.DataFrame, horizons: Iterable[int] = (1, 5, 10, 50)) -> pd.DataFrame:
    """Add future midprices, returns, and directions for each horizon."""
    result = df.copy()
    for horizon in horizons:
        future = result["midprice"].shift(-horizon)
        ret = (future - result["midprice"]) / result["midprice"]
        result[f"future_midprice_h{horizon}"] = future
        result[f"future_return_h{horizon}"] = ret
        result[f"future_direction_h{horizon}"] = np.sign(ret.fillna(0)).astype(int)
    return result
