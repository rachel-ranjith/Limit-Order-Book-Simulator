"""Order representation for the limit order book - OPTIMIZED.

Changes from v1:
- Removed @property for 'remaining' - direct attribute access
- Made timestamp optional (default None) - saves time_ns() calls
- Using __slots__ for memory efficiency
- Removed is_filled property - just check remaining == 0
"""
from enum import Enum

class Side(Enum):
    BUY = "BUY"
    SELL = "SELL"

class Order:
    """A single order in the book.
    
    v2 optimizations:
    - __slots__ reduces memory ~40% per object
    - No @property overhead - direct attribute access
    - timestamp optional - skip time_ns() in hot path
    """
    __slots__ = ('id', 'side', 'price', 'quantity', 'timestamp', 'remaining')
    
    def __init__(self, id: int, side: Side, price: int, quantity: int, timestamp: int = None):
        self.id = id
        self.side = side
        self.price = price
        self.quantity = quantity
        self.timestamp = timestamp
        self.remaining = quantity
    
    def fill(self, qty: int) -> int:
        """Fill up to qty shares. Returns actual fill amount."""
        fill_qty = qty if qty < self.remaining else self.remaining
        self.remaining -= fill_qty
        return fill_qty
    
    def __repr__(self) -> str:
        return f"Order({self.id}, {self.side.value}, px={self.price}, qty={self.remaining}/{self.quantity})"