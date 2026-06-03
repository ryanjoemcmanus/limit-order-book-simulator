"""Order data model."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Order:
    """A single order in the limit order book."""

    order_id: int
    timestamp: int | float
    side: str
    order_type: str
    price: float | None
    quantity: int
    initial_quantity: int | None = None
    status: str = "open"
    filled_quantity: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        if self.side not in {"buy", "sell"}:
            raise ValueError("side must be 'buy' or 'sell'")
        if self.order_type not in {"limit", "market"}:
            raise ValueError("order_type must be 'limit' or 'market'")
        if self.order_type == "limit" and (self.price is None or self.price <= 0):
            raise ValueError("limit orders must have a positive price")
        if self.order_type == "market" and self.price is not None and self.price <= 0:
            raise ValueError("market order price must be None or positive")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if self.initial_quantity is None:
            self.initial_quantity = self.quantity
        if self.initial_quantity <= 0:
            raise ValueError("initial_quantity must be positive")
        if self.status not in {"open", "partially_filled", "filled", "cancelled"}:
            raise ValueError("invalid order status")

    def fill(self, quantity: int) -> None:
        """Reduce open quantity after a fill and update status."""
        if quantity <= 0:
            raise ValueError("fill quantity must be positive")
        if quantity > self.quantity:
            raise ValueError("fill quantity cannot exceed remaining quantity")

        self.quantity -= quantity
        self.filled_quantity += quantity
        if self.quantity == 0:
            self.status = "filled"
        else:
            self.status = "partially_filled"

    def cancel(self) -> None:
        """Cancel the order."""
        if self.status != "filled":
            self.status = "cancelled"
            self.quantity = 0
