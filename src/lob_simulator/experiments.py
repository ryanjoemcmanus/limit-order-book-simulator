"""Reusable research experiments."""

from __future__ import annotations

import numpy as np
import pandas as pd

from lob_simulator.backtest import Backtester
from lob_simulator.market_maker import InventoryAwareMarketMaker
from lob_simulator.market_making_backtest import MarketMakingBacktester
from lob_simulator.features import add_future_returns
from lob_simulator.metrics import calculate_max_drawdown, calculate_pnl_metrics, calculate_sharpe_ratio
from lob_simulator.order_book import LimitOrderBook
from lob_simulator.order_flow import OrderFlowSimulator
from lob_simulator.pnl_attribution import calculate_market_making_pnl_attribution
from lob_simulator.strategy import OrderImbalanceStrategy


def _simulate(regime: str, n_events: int, seed: int) -> pd.DataFrame:
    book = LimitOrderBook()
    simulator = OrderFlowSimulator(seed=seed)
    simulator.initialize_book(book)
    return simulator.run(book, n_events=n_events, regime=regime).dropna(subset=["midprice"])


def run_regime_comparison(regimes: list[str], n_events: int = 10000, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Backtest the same strategy across synthetic market regimes."""
    metrics_rows: list[dict] = []
    combined: list[pd.DataFrame] = []
    for i, regime in enumerate(regimes):
        df = _simulate(regime, n_events, seed + i)
        strategy = OrderImbalanceStrategy()
        backtest = Backtester(df, strategy).run()
        metrics = calculate_pnl_metrics(backtest)
        metrics["regime"] = regime
        metrics_rows.append(metrics)
        combined.append(df.assign(regime=regime))
    return pd.DataFrame(metrics_rows), pd.concat(combined, ignore_index=True)


def run_threshold_sweep(
    thresholds: list[float],
    regime: str = "balanced",
    n_events: int = 10000,
    seed: int = 42,
) -> pd.DataFrame:
    """Evaluate strategy sensitivity to imbalance thresholds."""
    rows: list[dict] = []
    df = _simulate(regime, n_events, seed)
    for threshold in thresholds:
        strategy = OrderImbalanceStrategy(threshold=threshold)
        backtest = Backtester(df, strategy).run()
        metrics = calculate_pnl_metrics(backtest)
        rows.append(
            {
                "threshold": threshold,
                "total_pnl": metrics["total_pnl"],
                "sharpe_ratio": metrics["sharpe_ratio"],
                "max_drawdown": metrics["max_drawdown"],
                "number_of_trades": metrics["number_of_trades"],
                "win_rate": metrics["win_rate"],
                "total_transaction_costs": metrics["total_transaction_costs"],
            }
        )
    return pd.DataFrame(rows)


def run_imbalance_predictiveness_experiment(
    regime: str = "balanced",
    n_events: int = 20000,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Measure whether imbalance predicts short-horizon future returns."""
    horizons = [1, 5, 10, 50]
    threshold = 0.25
    df = add_future_returns(_simulate(regime, n_events, seed), horizons)

    corr_rows: list[dict] = []
    for horizon in horizons:
        valid = df[["order_imbalance_top_5", f"future_return_h{horizon}", f"future_direction_h{horizon}"]].dropna()
        predictions = np.where(
            valid["order_imbalance_top_5"] > threshold,
            1,
            np.where(valid["order_imbalance_top_5"] < -threshold, -1, 0),
        )
        active = predictions != 0
        accuracy = (
            float((predictions[active] == valid.loc[active, f"future_direction_h{horizon}"]).mean())
            if active.any()
            else 0.0
        )
        corr_rows.append(
            {
                "horizon": horizon,
                "correlation": float(valid["order_imbalance_top_5"].corr(valid[f"future_return_h{horizon}"])),
                "directional_accuracy": accuracy,
                "prediction_coverage": float(active.mean()) if len(active) else 0.0,
            }
        )

    bins = [-1.0, -0.5, -0.25, 0.25, 0.5, 1.0]
    labels = ["[-1.0, -0.5)", "[-0.5, -0.25)", "[-0.25, 0.25)", "[0.25, 0.5)", "[0.5, 1.0]"]
    df["imbalance_bucket"] = pd.cut(df["order_imbalance_top_5"], bins=bins, labels=labels, include_lowest=True)
    bucket_rows: list[dict] = []
    for horizon in horizons:
        grouped = df.groupby("imbalance_bucket", observed=False)[f"future_return_h{horizon}"]
        for bucket, values in grouped:
            bucket_rows.append(
                {
                    "horizon": horizon,
                    "imbalance_bucket": str(bucket),
                    "average_future_return": float(values.mean()) if len(values.dropna()) else np.nan,
                    "count": int(values.count()),
                }
            )

    return pd.DataFrame(corr_rows), pd.DataFrame(bucket_rows)


def run_strategy_comparison(
    regime: str = "balanced",
    n_events: int = 20000,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Compare spread-crossing imbalance with passive market-making variants."""
    details: dict[str, pd.DataFrame] = {}
    rows: list[dict] = []

    df = _simulate(regime, n_events, seed)
    crossing_strategy = OrderImbalanceStrategy(transaction_cost_bps=1.0)
    crossing_bt = Backtester(df, crossing_strategy).run()
    crossing_metrics = calculate_pnl_metrics(crossing_bt)
    details["Spread-Crossing Imbalance"] = crossing_bt
    rows.append(
        {
            "strategy_name": "Spread-Crossing Imbalance",
            "regime": regime,
            "total_pnl": crossing_metrics["total_pnl"],
            "gross_pnl": crossing_metrics["gross_pnl"],
            "transaction_costs": crossing_metrics["total_transaction_costs"],
            "number_of_trades_or_fills": crossing_metrics["number_of_trades"],
            "sharpe_ratio": crossing_metrics["sharpe_ratio"],
            "max_drawdown": crossing_metrics["max_drawdown"],
            "average_inventory": crossing_metrics["average_position"],
            "max_abs_inventory": crossing_metrics["max_position"],
            "spread_capture": 0.0,
            "adverse_selection_cost": 0.0,
            "final_inventory": int(crossing_bt["position"].iloc[-1]),
        }
    )

    for name, maker in [
        ("Passive Market Maker", InventoryAwareMarketMaker(use_imbalance=False, use_inventory_skew=False)),
        ("Inventory-Aware Imbalance Market Maker", InventoryAwareMarketMaker(use_imbalance=True, use_inventory_skew=True)),
    ]:
        book = LimitOrderBook()
        simulator = OrderFlowSimulator(seed=seed)
        simulator.initialize_book(book)
        mm_backtester = MarketMakingBacktester(book, simulator, maker, n_events=n_events, regime=regime, seed=seed)
        mm_df = mm_backtester.run()
        details[name] = mm_df
        details[f"{name} Trades"] = mm_backtester.extract_market_maker_trades()
        attribution = calculate_market_making_pnl_attribution(mm_df, details[f"{name} Trades"])
        rows.append(
            {
                "strategy_name": name,
                "regime": regime,
                "total_pnl": attribution["net_pnl"],
                "gross_pnl": attribution["gross_pnl"],
                "transaction_costs": attribution["transaction_costs"],
                "number_of_trades_or_fills": attribution["number_of_fills"],
                "sharpe_ratio": calculate_sharpe_ratio(mm_df["equity"].diff().fillna(0)),
                "max_drawdown": calculate_max_drawdown(mm_df["equity"]),
                "average_inventory": attribution["average_inventory"],
                "max_abs_inventory": attribution["max_abs_inventory"],
                "spread_capture": attribution["spread_capture"],
                "adverse_selection_cost": attribution["adverse_selection_cost"],
                "final_inventory": attribution["ending_inventory"],
            }
        )

    return pd.DataFrame(rows), details


def run_market_maker_regime_comparison(
    regimes: list[str],
    n_events: int = 20000,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compare passive and imbalance-skewed market makers across regimes."""
    metric_rows: list[pd.DataFrame] = []
    detail_rows: list[pd.DataFrame] = []
    for i, regime in enumerate(regimes):
        metrics_df, details = run_strategy_comparison(regime=regime, n_events=n_events, seed=seed + i)
        mm_metrics = metrics_df[metrics_df["strategy_name"].str.contains("Market Maker")].copy()
        metric_rows.append(mm_metrics)
        for name, df in details.items():
            if name.endswith("Trades") or "Market Maker" not in name:
                continue
            detail_rows.append(df.assign(strategy_name=name, regime=regime))
    return pd.concat(metric_rows, ignore_index=True), pd.concat(detail_rows, ignore_index=True)
