"""Price-time-priority limit order book."""

from __future__ import annotations

from collections import deque
from typing import Deque

import pandas as pd

from lob_simulator.order import Order


class LimitOrderBook:
    """A simple educational limit order book with FIFO queues per price level."""

    def __init__(self, tick_size: float = 0.01) -> None:
        self.tick_size = tick_size
        self.bids: dict[float, Deque[Order]] = {}
        self.asks: dict[float, Deque[Order]] = {}
        self.orders: dict[int, Order] = {}
        self.trades: list[dict] = []
        self._next_order_id = 1
        self._clock: int = 0

    def add_limit_order(self, side: str, price: float, quantity: int, timestamp: int | float | None = None) -> int:
        """Add a limit order, matching any marketable quantity immediately."""
        order = self._new_order(side, "limit", price, quantity, timestamp)
        self.orders[order.order_id] = order
        self._match(order)
        if order.quantity > 0:
            self._add_to_book(order)
        return order.order_id

    def add_market_order(self, side: str, quantity: int, timestamp: int | float | None = None) -> list[dict]:
        """Submit a market order and return its resulting trades."""
        order = self._new_order(side, "market", None, quantity, timestamp)
        start = len(self.trades)
        self._match(order)
        if order.quantity == order.initial_quantity:
            order.cancel()
        return self.trades[start:]

    def cancel_order(self, order_id: int) -> bool:
        """Cancel a resting order by id."""
        order = self.orders.get(order_id)
        if order is None or order.status in {"filled", "cancelled"}:
            return False

        book_side = self.bids if order.side == "buy" else self.asks
        if order.price not in book_side:
            return False

        level = book_side[order.price]
        for resting in list(level):
            if resting.order_id == order_id:
                level.remove(resting)
                resting.cancel()
                if not level:
                    del book_side[order.price]
                return True
        return False

    def get_best_bid(self) -> float | None:
        """Return the highest resting bid."""
        return max(self.bids) if self.bids else None

    def get_best_ask(self) -> float | None:
        """Return the lowest resting ask."""
        return min(self.asks) if self.asks else None

    def get_midprice(self) -> float | None:
        """Return midprice if both sides are populated."""
        bid = self.get_best_bid()
        ask = self.get_best_ask()
        if bid is None or ask is None:
            return None
        return (bid + ask) / 2

    def get_spread(self) -> float | None:
        """Return bid-ask spread if both sides are populated."""
        bid = self.get_best_bid()
        ask = self.get_best_ask()
        if bid is None or ask is None:
            return None
        return ask - bid

    def get_depth(self, side: str, levels: int = 5) -> list[tuple[float, int]]:
        """Return aggregated visible depth for one side of the book."""
        if side not in {"buy", "sell"}:
            raise ValueError("side must be 'buy' or 'sell'")
        book_side = self.bids if side == "buy" else self.asks
        prices = sorted(book_side, reverse=(side == "buy"))[:levels]
        return [(price, sum(order.quantity for order in book_side[price])) for price in prices]

    def get_top_of_book(self) -> dict:
        """Return best bid/ask, sizes, midprice, and spread."""
        bid_depth = self.get_depth("buy", levels=1)
        ask_depth = self.get_depth("sell", levels=1)
        return {
            "best_bid": bid_depth[0][0] if bid_depth else None,
            "best_bid_quantity": bid_depth[0][1] if bid_depth else 0,
            "best_ask": ask_depth[0][0] if ask_depth else None,
            "best_ask_quantity": ask_depth[0][1] if ask_depth else 0,
            "midprice": self.get_midprice(),
            "spread": self.get_spread(),
        }

    def get_trade_history(self) -> pd.DataFrame:
        """Return executed trades as a DataFrame."""
        return pd.DataFrame(self.trades)

    def snapshot(self, timestamp: int | float | None = None, levels: int = 5) -> dict:
        """Return a point-in-time book snapshot."""
        return {
            "timestamp": self._resolve_timestamp(timestamp),
            "best_bid": self.get_best_bid(),
            "best_ask": self.get_best_ask(),
            "midprice": self.get_midprice(),
            "spread": self.get_spread(),
            "bids": self.get_depth("buy", levels),
            "asks": self.get_depth("sell", levels),
            "last_trade_price": self.trades[-1]["price"] if self.trades else None,
            "last_trade_quantity": self.trades[-1]["quantity"] if self.trades else None,
        }

    def open_order_ids(self) -> list[int]:
        """Return ids of currently resting orders."""
        return [
            order_id
            for order_id, order in self.orders.items()
            if order.status in {"open", "partially_filled"} and order.quantity > 0
        ]

    def _new_order(
        self,
        side: str,
        order_type: str,
        price: float | None,
        quantity: int,
        timestamp: int | float | None,
    ) -> Order:
        timestamp_value = self._resolve_timestamp(timestamp)
        order = Order(
            order_id=self._next_order_id,
            timestamp=timestamp_value,
            side=side,
            order_type=order_type,
            price=self._round_price(price) if price is not None else None,
            quantity=quantity,
        )
        self._next_order_id += 1
        return order

    def _resolve_timestamp(self, timestamp: int | float | None) -> int | float:
        if timestamp is not None:
            self._clock = max(self._clock + 1, int(timestamp)) if isinstance(timestamp, int) else timestamp
            return timestamp
        self._clock += 1
        return self._clock

    def _round_price(self, price: float) -> float:
        return round(round(price / self.tick_size) * self.tick_size, 10)

    def _add_to_book(self, order: Order) -> None:
        if order.price is None:
            return
        book_side = self.bids if order.side == "buy" else self.asks
        book_side.setdefault(order.price, deque()).append(order)

    def _match(self, incoming: Order) -> None:
        while incoming.quantity > 0:
            opposite = self.asks if incoming.side == "buy" else self.bids
            if not opposite:
                break

            best_price = min(opposite) if incoming.side == "buy" else max(opposite)
            if incoming.order_type == "limit" and incoming.price is not None:
                crosses = incoming.price >= best_price if incoming.side == "buy" else incoming.price <= best_price
                if not crosses:
                    break

            level = opposite[best_price]
            resting = level[0]
            fill_qty = min(incoming.quantity, resting.quantity)
            incoming.fill(fill_qty)
            resting.fill(fill_qty)
            self.trades.append(
                {
                    "timestamp": incoming.timestamp,
                    "aggressor_side": incoming.side,
                    "price": best_price,
                    "quantity": fill_qty,
                    "resting_order_id": resting.order_id,
                    "incoming_order_id": incoming.order_id,
                }
            )

            if resting.quantity == 0:
                level.popleft()
                if not level:
                    del opposite[best_price]

        if incoming.quantity > 0 and incoming.filled_quantity > 0:
            incoming.status = "partially_filled"
