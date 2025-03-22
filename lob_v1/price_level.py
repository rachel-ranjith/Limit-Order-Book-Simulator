"""Price level - aggregates orders at a single price."""
from collections import deque
from typing import Iterator, Optional
from .order import Order

class PriceLevel:
    """All orders at a single price point.
    
    Uses deque for O(1) append and popleft (FIFO for time priority).
    """
    __slots__ = ('price', '_orders', '_total_qty')
    
    def __init__(self, price: int):
        self.price = price
        self._orders: deque[Order] = deque()
        self._total_qty = 0
    
    @property
    def volume(self) -> int:
        """Total remaining quantity at this price."""
        return self._total_qty
    
    @property
    def order_count(self) -> int:
        """Number of orders at this price."""
        return len(self._orders)
    
    def is_empty(self) -> bool:
        return self._total_qty == 0
    
    def add(self, order: Order) -> None:
        """Add order to back of queue (newest)."""
        self._orders.append(order)
        self._total_qty += order.remaining
    
    def remove(self, order: Order) -> bool:
        """Remove specific order. O(n) but cancels are less frequent."""
        try:
            self._orders.remove(order)
            self._total_qty -= order.remaining
            return True
        except ValueError:
            return False
    
    def peek(self) -> Optional[Order]:
        """Get first order without removing."""
        return self._orders[0] if self._orders else None
    
    def pop(self) -> Optional[Order]:
        """Remove and return first order (oldest by time priority)."""
        if not self._orders:
            return None
        order = self._orders.popleft()
        self._total_qty -= order.remaining
        return order
    
    def update_volume(self, delta: int) -> None:
        """Adjust volume after partial fill."""
        self._total_qty += delta
    
    def __iter__(self) -> Iterator[Order]:
        return iter(self._orders)
    
    def __repr__(self) -> str:
        return f"PriceLevel(px={self.price}, vol={self.volume}, orders={self.order_count})"