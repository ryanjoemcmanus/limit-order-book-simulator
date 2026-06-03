"""Trading performance metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd


def calculate_returns(equity_series: pd.Series) -> pd.Series:
    """Calculate simple equity returns."""
    return equity_series.replace(0, np.nan).pct_change().replace([np.inf, -np.inf], np.nan).fillna(0.0)


def calculate_sharpe_ratio(returns: pd.Series, annualization_factor: float | None = None) -> float:
    """Calculate Sharpe ratio with optional annualization."""
    std = returns.std(ddof=0)
    if std == 0 or pd.isna(std):
        return 0.0
    sharpe = returns.mean() / std
    if annualization_factor is not None:
        sharpe *= np.sqrt(annualization_factor)
    return float(sharpe)


def calculate_max_drawdown(equity_series: pd.Series) -> float:
    """Calculate maximum drawdown from an equity curve."""
    running_max = equity_series.cummax()
    drawdown = equity_series - running_max
    return float(drawdown.min()) if len(drawdown) else 0.0


def calculate_win_rate(trades_df: pd.DataFrame) -> float:
    """Estimate win rate from trade-level realized PnL increments."""
    if trades_df.empty or "realized_pnl" not in trades_df:
        return 0.0
    pnl = trades_df["realized_pnl"].diff().fillna(trades_df["realized_pnl"])
    closed = pnl[pnl != 0]
    if closed.empty:
        return 0.0
    return float((closed > 0).mean())


def calculate_pnl_metrics(backtest_df: pd.DataFrame) -> dict:
    """Calculate summary metrics from a backtest result."""
    if backtest_df.empty:
        return {
            "total_pnl": 0.0,
            "gross_pnl": 0.0,
            "total_transaction_costs": 0.0,
            "number_of_trades": 0,
            "average_trade_pnl": 0.0,
            "win_rate": 0.0,
            "sharpe_ratio": 0.0,
            "max_drawdown": 0.0,
            "average_position": 0.0,
            "max_position": 0,
            "inventory_turnover": 0.0,
        }

    trade_rows = backtest_df[backtest_df["trade_quantity"] != 0]
    total_pnl = float(backtest_df["total_pnl"].iloc[-1])
    total_costs = float(backtest_df["transaction_cost"].sum())
    number_of_trades = int(len(trade_rows))
    abs_position = backtest_df["position"].abs()
    turnover_denominator = abs_position.sum()

    return {
        "total_pnl": total_pnl,
        "gross_pnl": total_pnl + total_costs,
        "total_transaction_costs": total_costs,
        "number_of_trades": number_of_trades,
        "average_trade_pnl": total_pnl / number_of_trades if number_of_trades else 0.0,
        "win_rate": calculate_win_rate(trade_rows),
        "sharpe_ratio": calculate_sharpe_ratio(calculate_returns(backtest_df["equity"])),
        "max_drawdown": calculate_max_drawdown(backtest_df["equity"]),
        "average_position": float(abs_position.mean()),
        "max_position": int(abs_position.max()) if len(abs_position) else 0,
        "inventory_turnover": float(trade_rows["trade_quantity"].abs().sum() / turnover_denominator) if turnover_denominator else 0.0,
    }
