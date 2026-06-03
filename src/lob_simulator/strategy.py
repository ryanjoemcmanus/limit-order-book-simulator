"""Order imbalance trading strategy."""

from __future__ import annotations

import pandas as pd


class OrderImbalanceStrategy:
    """Generate directional signals from top-of-book order imbalance."""

    def __init__(
        self,
        threshold: float = 0.25,
        horizon: int = 10,
        max_position: int = 1000,
        trade_size: int = 100,
        transaction_cost_bps: float = 1.0,
        use_top_n: int = 5,
    ) -> None:
        self.threshold = threshold
        self.horizon = horizon
        self.max_position = max_position
        self.trade_size = trade_size
        self.transaction_cost_bps = transaction_cost_bps
        self.use_top_n = use_top_n

    def generate_signal(self, row: pd.Series | dict) -> int:
        """Return +1, -1, or 0 from a row of features."""
        imbalance = row.get(f"order_imbalance_top_{self.use_top_n}", row.get("order_imbalance_top_5", 0.0))
        if pd.isna(imbalance):
            return 0
        if imbalance > self.threshold:
            return 1
        if imbalance < -self.threshold:
            return -1
        return 0

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add raw signals and a position-aware executable signal."""
        result = df.copy()
        result["signal"] = result.apply(self.generate_signal, axis=1)

        position = 0
        executable: list[int] = []
        for signal in result["signal"]:
            if signal == 1 and position + self.trade_size <= self.max_position:
                executable.append(1)
                position += self.trade_size
            elif signal == -1 and position - self.trade_size >= -self.max_position:
                executable.append(-1)
                position -= self.trade_size
            else:
                executable.append(0)
        result["executable_signal"] = executable
        return result
