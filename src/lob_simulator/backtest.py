"""Event-based backtester for order imbalance signals."""

from __future__ import annotations

import numpy as np
import pandas as pd

from lob_simulator.strategy import OrderImbalanceStrategy


class Backtester:
    """Backtest a directional strategy with spread crossing and costs."""

    def __init__(self, df: pd.DataFrame, strategy: OrderImbalanceStrategy, initial_cash: float = 0.0) -> None:
        self.df = df
        self.strategy = strategy
        self.initial_cash = initial_cash

    def run(self) -> pd.DataFrame:
        """Run the backtest and return a path of account state."""
        signals_df = self.strategy.generate_signals(self.df) if "signal" not in self.df else self.df.copy()
        position = 0
        cash = self.initial_cash
        avg_entry_price = 0.0
        realized_pnl = 0.0
        cumulative_cost = 0.0
        number_of_trades = 0
        rows: list[dict] = []

        for _, row in signals_df.iterrows():
            signal = int(row.get("executable_signal", row.get("signal", 0)))
            best_bid = row.get("best_bid")
            best_ask = row.get("best_ask")
            midprice = row.get("midprice")
            trade_price = np.nan
            trade_qty = 0
            transaction_cost = 0.0

            if signal == 1 and pd.notna(best_ask) and position + self.strategy.trade_size <= self.strategy.max_position:
                trade_price = float(best_ask)
                trade_qty = self.strategy.trade_size
                transaction_cost = self._cost(trade_price, trade_qty)
                cash -= trade_price * trade_qty + transaction_cost
                realized_pnl += self._realized_from_trade(position, avg_entry_price, trade_price, trade_qty)
                avg_entry_price = self._update_average_price(position, avg_entry_price, trade_price, trade_qty)
                position += trade_qty
                number_of_trades += 1
            elif signal == -1 and pd.notna(best_bid) and position - self.strategy.trade_size >= -self.strategy.max_position:
                trade_price = float(best_bid)
                trade_qty = -self.strategy.trade_size
                transaction_cost = self._cost(trade_price, abs(trade_qty))
                cash += trade_price * abs(trade_qty) - transaction_cost
                realized_pnl += self._realized_from_trade(position, avg_entry_price, trade_price, trade_qty)
                avg_entry_price = self._update_average_price(position, avg_entry_price, trade_price, trade_qty)
                position += trade_qty
                number_of_trades += 1

            cumulative_cost += transaction_cost
            mark = float(midprice) if pd.notna(midprice) else (float(trade_price) if pd.notna(trade_price) else avg_entry_price)
            equity = cash + position * mark
            unrealized_pnl = position * (mark - avg_entry_price) if position != 0 else 0.0

            rows.append(
                {
                    "timestamp": row.get("timestamp"),
                    "midprice": midprice,
                    "signal": signal,
                    "position": position,
                    "cash": cash,
                    "equity": equity,
                    "trade_price": trade_price,
                    "trade_quantity": trade_qty,
                    "transaction_cost": transaction_cost,
                    "realized_pnl": realized_pnl,
                    "unrealized_pnl": unrealized_pnl,
                    "total_pnl": equity - self.initial_cash,
                    "number_of_trades": number_of_trades,
                    "cumulative_transaction_cost": cumulative_cost,
                }
            )
        return pd.DataFrame(rows)

    def _cost(self, price: float, quantity: int) -> float:
        return price * quantity * self.strategy.transaction_cost_bps / 10_000

    @staticmethod
    def _realized_from_trade(position: int, avg_entry_price: float, trade_price: float, trade_qty: int) -> float:
        if position == 0 or np.sign(position) == np.sign(trade_qty):
            return 0.0
        closing_qty = min(abs(position), abs(trade_qty))
        if position > 0:
            return (trade_price - avg_entry_price) * closing_qty
        return (avg_entry_price - trade_price) * closing_qty

    @staticmethod
    def _update_average_price(position: int, avg_entry_price: float, trade_price: float, trade_qty: int) -> float:
        new_position = position + trade_qty
        if new_position == 0:
            return 0.0
        if position == 0 or np.sign(position) == np.sign(trade_qty):
            return (abs(position) * avg_entry_price + abs(trade_qty) * trade_price) / abs(new_position)
        if abs(trade_qty) > abs(position):
            return trade_price
        return avg_entry_price
