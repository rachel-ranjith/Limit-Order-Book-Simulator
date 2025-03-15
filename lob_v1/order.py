"""Order representation for the limit order book."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import time

class Side(Enum):
    BUY = "BUY"
    SELL = "SELL"

@dataclass
class Order:
    """A single order in the book.
    
    Attributes:
        id: Unique order identifier
        side: BUY or SELL
        price: Limit price (integer cents to avoid float issues)
        quantity: Number of shares/units
        timestamp: Unix timestamp in nanoseconds for ordering
        filled: Amount already executed
    """
    id: int
    side: Side
    price: int
    quantity: int
    timestamp: int = field(default_factory=lambda: time.time_ns())
    filled: int = 0
    
    @property
    def remaining(self) -> int:
        """Quantity still open on the book."""
        return self.quantity - self.filled
    
    @property
    def is_filled(self) -> bool:
        """True if order is completely filled."""
        return self.remaining == 0
    
    def fill(self, qty: int) -> int:
        """Fill up to qty shares. Returns actual fill amount."""
        fill_qty = min(qty, self.remaining)
        self.filled += fill_qty
        return fill_qty
    
    def __repr__(self) -> str:
        return (f"Order({self.id}, {self.side.value}, "
                f"px={self.price}, qty={self.remaining}/{self.quantity})")