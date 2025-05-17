"""Price level - OPTIMIZED.

Changes from v1:
- Removed _total_qty tracking (was getting out of sync)
- Volume computed on demand from actual order.remaining values
"""
from collections import deque
from typing import Iterator, Optional
from .order import Order

class PriceLevel:
    """All orders at a single price point.
    
    v2 fix: volume is computed from orders, not tracked separately.
    This avoids sync bugs when orders are partially filled.
    """
    __slots__ = ('price', '_orders')
    
    def __init__(self, price: int):
        self.price = price
        self._orders: deque[Order] = deque()
    
    @property
    def volume(self) -> int:
        """Total remaining quantity at this price."""
        total = 0
        for o in self._orders:
            total += o.remaining
        return total
    
    @property
    def order_count(self) -> int:
        return len(self._orders)
    
    def is_empty(self) -> bool:
        return not self._orders
    
    def add(self, order: Order) -> None:
        """Add order to back of queue."""
        self._orders.append(order)
    
    def remove(self, order: Order) -> bool:
        """Remove specific order. O(n) - cancel is expensive."""
        try:
            self._orders.remove(order)
            return True
        except ValueError:
            return False
    
    def peek(self) -> Optional[Order]:
        """Get first order without removing."""
        return self._orders[0] if self._orders else None
    
    def pop(self) -> Optional[Order]:
        """Remove and return first order."""
        return self._orders.popleft() if self._orders else None
    
    def __iter__(self) -> Iterator[Order]:
        return iter(self._orders)
    
    def __repr__(self) -> str:
        return f"PriceLevel(px={self.price}, vol={self.volume}, orders={self.order_count})"