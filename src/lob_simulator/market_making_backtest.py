"""Passive market-making backtester."""

from __future__ import annotations

import pandas as pd

from lob_simulator.features import compute_book_features
from lob_simulator.market_maker import InventoryAwareMarketMaker
from lob_simulator.order_book import LimitOrderBook
from lob_simulator.order_flow import OrderFlowSimulator


class MarketMakingBacktester:
    """Let a market maker post passive quotes while synthetic flow trades."""

    def __init__(
        self,
        book: LimitOrderBook,
        order_flow_simulator: OrderFlowSimulator,
        market_maker: InventoryAwareMarketMaker,
        n_events: int = 10000,
        regime: str = "balanced",
        seed: int | None = None,
    ) -> None:
        self.book = book
        self.order_flow_simulator = order_flow_simulator
        self.market_maker = market_maker
        self.n_events = n_events
        self.regime = regime
        self.seed = seed
        self.inventory = 0
        self.cash = 0.0
        self.realized_pnl = 0.0
        self.transaction_costs = 0.0
        self.spread_capture = 0.0
        self.adverse_selection_cost = 0.0
        self._mm_trades: list[dict] = []

    def run(self) -> pd.DataFrame:
        """Run market-making simulation and return account state history."""
        rows: list[dict] = []
        last_trade_index = len(self.book.trades)
        last_midprice: float | None = self.book.get_midprice()

        for _ in range(self.n_events):
            timestamp = self.order_flow_simulator.timestamp + 1
            row_before = compute_book_features(self.book, timestamp=timestamp, levels=5)
            self.market_maker.cancel_stale_quotes(self.book, timestamp)
            quote_meta = self.market_maker.generate_quotes(self.book, row_before, timestamp, self.inventory)

            event = self.order_flow_simulator.generate_event(self.regime, self.book)
            self.order_flow_simulator._apply_event(self.book, event)
            new_trades = self.book.trades[last_trade_index:]
            last_trade_index = len(self.book.trades)

            fills = [trade for trade in new_trades if trade["resting_order_id"] in self.market_maker.active_quotes]
            fill_side = None
            fill_price = None
            fill_quantity = 0
            for fill in fills:
                quote = self.market_maker.active_quotes.get(fill["resting_order_id"])
                if quote is None:
                    continue
                signed_qty = fill["quantity"] if quote.side == "buy" else -fill["quantity"]
                fill_side = quote.side
                fill_price = float(fill["price"])
                fill_quantity += fill["quantity"]
                self.inventory += signed_qty
                notional = fill_price * fill["quantity"]
                cost = notional * self.market_maker.transaction_cost_bps / 10_000
                self.transaction_costs += cost
                if quote.side == "buy":
                    self.cash -= notional + cost
                else:
                    self.cash += notional - cost
                mid_at_fill = row_before["midprice"] if pd.notna(row_before["midprice"]) else fill_price
                self.spread_capture += abs(float(mid_at_fill) - fill_price) * fill["quantity"]
                self.market_maker.on_fill(fill)
                self._mm_trades.append(
                    {
                        **fill,
                        "side": quote.side,
                        "fill_price": fill_price,
                        "fill_quantity": fill["quantity"],
                        "midprice_at_fill": mid_at_fill,
                    }
                )

            row_after = compute_book_features(self.book, timestamp=event["timestamp"], levels=5)
            midprice = row_after["midprice"]
            mark = float(midprice) if pd.notna(midprice) else (last_midprice if last_midprice is not None else 0.0)
            if pd.notna(midprice):
                if last_midprice is not None:
                    self.adverse_selection_cost += abs(self.inventory) * abs(mark - last_midprice) * 0.01
                last_midprice = mark
            equity = self.cash + self.inventory * mark

            rows.append(
                {
                    "timestamp": event["timestamp"],
                    "midprice": midprice,
                    "best_bid": row_after["best_bid"],
                    "best_ask": row_after["best_ask"],
                    "spread": row_after["spread"],
                    "order_imbalance_top_5": row_after["order_imbalance_top_5"],
                    "inventory": self.inventory,
                    "cash": self.cash,
                    "equity": equity,
                    "realized_pnl": self.cash,
                    "unrealized_pnl": self.inventory * mark,
                    "total_pnl": equity,
                    "bid_quote": quote_meta.get("bid_price"),
                    "ask_quote": quote_meta.get("ask_price"),
                    "reservation_price": quote_meta.get("reservation_price"),
                    "inventory_skew": quote_meta.get("inventory_skew"),
                    "imbalance_skew": quote_meta.get("imbalance_skew"),
                    "spread_capture": self.spread_capture,
                    "adverse_selection_cost": self.adverse_selection_cost,
                    "transaction_costs": self.transaction_costs,
                    "number_of_fills": len(self._mm_trades),
                    "fill_side": fill_side,
                    "fill_price": fill_price,
                    "fill_quantity": fill_quantity,
                }
            )
        return pd.DataFrame(rows)

    def extract_market_maker_trades(self) -> pd.DataFrame:
        """Return fills involving market-maker resting quotes."""
        return pd.DataFrame(self._mm_trades)
