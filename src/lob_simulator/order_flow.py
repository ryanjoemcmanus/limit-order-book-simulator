"""Synthetic order flow generation."""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
import pandas as pd

from lob_simulator.features import compute_book_features
from lob_simulator.order_book import LimitOrderBook


@dataclass(frozen=True)
class RegimeConfig:
    """Order flow probabilities and sizing multipliers for a regime."""

    probabilities: dict[str, float]
    size_multiplier: float = 1.0
    depth_multiplier: float = 1.0
    quote_width_ticks: int = 4


class OrderFlowSimulator:
    """Generate reproducible synthetic order flow under stylized regimes."""

    REGIMES: dict[str, RegimeConfig] = {
        "balanced": RegimeConfig(
            {"limit_buy": 0.28, "limit_sell": 0.28, "market_buy": 0.18, "market_sell": 0.18, "cancel": 0.08},
            quote_width_ticks=4,
        ),
        "buy_pressure": RegimeConfig(
            {"limit_buy": 0.34, "limit_sell": 0.22, "market_buy": 0.26, "market_sell": 0.10, "cancel": 0.08},
            quote_width_ticks=3,
        ),
        "sell_pressure": RegimeConfig(
            {"limit_buy": 0.22, "limit_sell": 0.34, "market_buy": 0.10, "market_sell": 0.26, "cancel": 0.08},
            quote_width_ticks=3,
        ),
        "high_volatility": RegimeConfig(
            {"limit_buy": 0.20, "limit_sell": 0.20, "market_buy": 0.24, "market_sell": 0.24, "cancel": 0.12},
            size_multiplier=1.8,
            quote_width_ticks=8,
        ),
        "low_liquidity": RegimeConfig(
            {"limit_buy": 0.18, "limit_sell": 0.18, "market_buy": 0.25, "market_sell": 0.25, "cancel": 0.14},
            size_multiplier=1.2,
            depth_multiplier=0.45,
            quote_width_ticks=10,
        ),
    }

    def __init__(
        self,
        initial_midprice: float = 100.0,
        tick_size: float = 0.01,
        initial_spread_ticks: int = 2,
        base_order_size: int = 100,
        seed: int | None = None,
    ) -> None:
        self.initial_midprice = initial_midprice
        self.tick_size = tick_size
        self.initial_spread_ticks = initial_spread_ticks
        self.base_order_size = base_order_size
        self.rng = np.random.default_rng(seed)
        self.random = random.Random(seed)
        self.timestamp = 0

    def initialize_book(self, book: LimitOrderBook, levels: int = 10, depth_per_level: int = 1000) -> None:
        """Populate the book with symmetric initial depth around the midprice."""
        half_spread = max(1, self.initial_spread_ticks // 2)
        for level in range(levels):
            bid = self.initial_midprice - (half_spread + level) * self.tick_size
            ask = self.initial_midprice + (half_spread + level) * self.tick_size
            depth = max(1, int(depth_per_level * (1 - 0.04 * level)))
            book.add_limit_order("buy", bid, depth, timestamp=self._next_time())
            book.add_limit_order("sell", ask, depth, timestamp=self._next_time())

    def generate_event(self, regime: str = "balanced", book: LimitOrderBook | None = None) -> dict:
        """Generate one synthetic event dictionary."""
        config = self._config(regime)
        event_type = self.rng.choice(list(config.probabilities), p=list(config.probabilities.values()))
        side = "buy" if event_type.endswith("buy") else "sell" if event_type.endswith("sell") else None
        quantity = self._sample_quantity(config)

        if event_type == "cancel":
            open_ids = book.open_order_ids() if book is not None else []
            return {
                "timestamp": self._next_time(),
                "event_type": "cancel",
                "order_id": self.random.choice(open_ids) if open_ids else None,
            }

        if event_type.startswith("market"):
            return {"timestamp": self._next_time(), "event_type": "market", "side": side, "quantity": quantity}

        price = self._sample_limit_price(side or "buy", book, config)
        return {
            "timestamp": self._next_time(),
            "event_type": "limit",
            "side": side,
            "price": price,
            "quantity": quantity,
        }

    def run(self, book: LimitOrderBook, n_events: int = 10000, regime: str = "balanced") -> pd.DataFrame:
        """Apply generated events to a book and return feature snapshots."""
        rows: list[dict] = []
        for _ in range(n_events):
            event = self.generate_event(regime, book)
            self._apply_event(book, event)
            row = compute_book_features(book, timestamp=event["timestamp"], levels=5)
            row.update({f"event_{key}": value for key, value in event.items() if key != "timestamp"})
            rows.append(row)
        return pd.DataFrame(rows).ffill()

    def _apply_event(self, book: LimitOrderBook, event: dict) -> None:
        if event["event_type"] == "limit":
            book.add_limit_order(event["side"], event["price"], event["quantity"], timestamp=event["timestamp"])
        elif event["event_type"] == "market":
            book.add_market_order(event["side"], event["quantity"], timestamp=event["timestamp"])
        elif event["event_type"] == "cancel" and event["order_id"] is not None:
            book.cancel_order(event["order_id"])

    def _config(self, regime: str) -> RegimeConfig:
        if regime not in self.REGIMES:
            raise ValueError(f"unknown regime: {regime}")
        return self.REGIMES[regime]

    def _next_time(self) -> int:
        self.timestamp += 1
        return self.timestamp

    def _sample_quantity(self, config: RegimeConfig) -> int:
        mean = self.base_order_size * config.size_multiplier
        return max(1, int(self.rng.lognormal(mean=np.log(mean), sigma=0.35) // 10 * 10))

    def _sample_limit_price(self, side: str, book: LimitOrderBook | None, config: RegimeConfig) -> float:
        best_bid = book.get_best_bid() if book is not None else None
        best_ask = book.get_best_ask() if book is not None else None
        mid = book.get_midprice() if book is not None else None
        if mid is None:
            mid = self.initial_midprice

        offset_ticks = int(self.rng.integers(1, config.quote_width_ticks + 1))
        if side == "buy":
            anchor = best_bid if best_bid is not None else mid - self.tick_size
            price = anchor + int(self.rng.integers(-2, 2)) * self.tick_size
            return round(min(price, (best_ask or mid + self.tick_size) - self.tick_size), 10)

        anchor = best_ask if best_ask is not None else mid + self.tick_size
        price = anchor + int(self.rng.integers(-1, 3)) * self.tick_size
        return round(max(price, (best_bid or mid - self.tick_size) + self.tick_size * offset_ticks), 10)
