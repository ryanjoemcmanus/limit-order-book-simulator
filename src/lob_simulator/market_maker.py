"""Inventory-aware passive market-making heuristics."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from lob_simulator.order_book import LimitOrderBook


@dataclass
class QuoteRecord:
    """Metadata for an active market-maker quote."""

    order_id: int
    side: str
    price: float
    timestamp: int | float


class InventoryAwareMarketMaker:
    """Simplified inventory-aware quoting heuristic.

    This is inspired by core market-making ideas, but it is not a full
    Avellaneda-Stoikov implementation.
    """

    def __init__(
        self,
        order_size: int = 100,
        max_inventory: int = 1000,
        base_spread_ticks: int = 2,
        tick_size: float = 0.01,
        inventory_skew_ticks: float = 2.0,
        imbalance_skew_ticks: float = 1.0,
        quote_refresh_interval: int = 5,
        max_quote_age: int = 20,
        min_spread_ticks: int = 1,
        transaction_cost_bps: float = 0.0,
        use_imbalance: bool = True,
        use_inventory_skew: bool = True,
    ) -> None:
        self.order_size = order_size
        self.max_inventory = max_inventory
        self.base_spread_ticks = base_spread_ticks
        self.tick_size = tick_size
        self.inventory_skew_ticks = inventory_skew_ticks
        self.imbalance_skew_ticks = imbalance_skew_ticks
        self.quote_refresh_interval = quote_refresh_interval
        self.max_quote_age = max_quote_age
        self.min_spread_ticks = min_spread_ticks
        self.transaction_cost_bps = transaction_cost_bps
        self.use_imbalance = use_imbalance
        self.use_inventory_skew = use_inventory_skew
        self.active_quotes: dict[int, QuoteRecord] = {}
        self.last_refresh_timestamp: int | float | None = None

    def compute_quote_prices(self, row: pd.Series | dict, inventory: int) -> dict:
        """Compute bid/ask quotes and diagnostic quote components."""
        midprice = row.get("midprice")
        if pd.isna(midprice) or midprice is None:
            return {
                "bid_price": None,
                "ask_price": None,
                "reservation_price": None,
                "raw_midprice": None,
                "inventory_skew": 0.0,
                "imbalance_skew": 0.0,
            }

        imbalance = row.get("order_imbalance_top_5", 0.0)
        imbalance = 0.0 if pd.isna(imbalance) else float(imbalance)
        inventory_ratio = inventory / self.max_inventory if self.max_inventory else 0.0
        inventory_skew = (
            self.inventory_skew_ticks * self.tick_size * inventory_ratio if self.use_inventory_skew else 0.0
        )
        imbalance_skew = self.imbalance_skew_ticks * self.tick_size * imbalance if self.use_imbalance else 0.0
        reservation_price = float(midprice) - inventory_skew + imbalance_skew

        spread = row.get("spread")
        observed_half_spread = (float(spread) / 2) if spread is not None and pd.notna(spread) else 0.0
        configured_half_spread = self.base_spread_ticks * self.tick_size / 2
        min_half_spread = self.min_spread_ticks * self.tick_size / 2
        half_spread = max(observed_half_spread, configured_half_spread, min_half_spread)

        bid_price = self._round_price(reservation_price - half_spread)
        ask_price = self._round_price(reservation_price + half_spread)
        if bid_price >= ask_price:
            ask_price = self._round_price(bid_price + self.tick_size)

        return {
            "bid_price": bid_price,
            "ask_price": ask_price,
            "reservation_price": self._round_price(reservation_price),
            "raw_midprice": float(midprice),
            "inventory_skew": inventory_skew,
            "imbalance_skew": imbalance_skew,
        }

    def generate_quotes(self, book: LimitOrderBook, row: pd.Series | dict, timestamp: int | float, inventory: int) -> dict:
        """Refresh passive bid/ask quotes in the book."""
        if self.last_refresh_timestamp is not None and timestamp - self.last_refresh_timestamp < self.quote_refresh_interval:
            return {"bid_order_id": None, "ask_order_id": None, **self.compute_quote_prices(row, inventory)}

        for order_id in list(self.active_quotes):
            book.cancel_order(order_id)
            self.active_quotes.pop(order_id, None)

        quote = self.compute_quote_prices(row, inventory)
        bid_id = None
        ask_id = None
        best_ask = row.get("best_ask")
        best_bid = row.get("best_bid")

        if quote["bid_price"] is not None and inventory + self.order_size <= self.max_inventory:
            bid_price = quote["bid_price"]
            if best_ask is not None and pd.notna(best_ask):
                bid_price = min(bid_price, self._round_price(float(best_ask) - self.tick_size))
            bid_id = book.add_limit_order("buy", bid_price, self.order_size, timestamp=timestamp)
            self.active_quotes[bid_id] = QuoteRecord(bid_id, "buy", bid_price, timestamp)

        if quote["ask_price"] is not None and inventory - self.order_size >= -self.max_inventory:
            ask_price = quote["ask_price"]
            if best_bid is not None and pd.notna(best_bid):
                ask_price = max(ask_price, self._round_price(float(best_bid) + self.tick_size))
            ask_id = book.add_limit_order("sell", ask_price, self.order_size, timestamp=timestamp)
            self.active_quotes[ask_id] = QuoteRecord(ask_id, "sell", ask_price, timestamp)

        self.last_refresh_timestamp = timestamp
        quote.update({"bid_order_id": bid_id, "ask_order_id": ask_id})
        return quote

    def cancel_stale_quotes(self, book: LimitOrderBook, timestamp: int | float) -> list[int]:
        """Cancel market-maker quotes older than max_quote_age."""
        cancelled: list[int] = []
        for order_id, quote in list(self.active_quotes.items()):
            if timestamp - quote.timestamp >= self.max_quote_age:
                if book.cancel_order(order_id):
                    cancelled.append(order_id)
                self.active_quotes.pop(order_id, None)
        return cancelled

    def on_fill(self, fill_event: dict) -> None:
        """Remove fully filled quote ids from active quote state."""
        order_id = fill_event.get("resting_order_id")
        if order_id in self.active_quotes:
            self.active_quotes.pop(order_id, None)

    def reset(self) -> None:
        """Clear active quote state."""
        self.active_quotes.clear()
        self.last_refresh_timestamp = None

    def _round_price(self, price: float) -> float:
        return round(round(price / self.tick_size) * self.tick_size, 10)
