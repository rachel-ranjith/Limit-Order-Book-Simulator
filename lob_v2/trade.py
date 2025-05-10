"""Trade execution record."""
from dataclasses import dataclass, field
import time

@dataclass
class Trade:
    """Record of a matched trade.
    
    Attributes:
        price: Execution price
        quantity: Number of shares traded
        buy_order_id: Aggressor if buy, passive if sell
        sell_order_id: Aggressor if sell, passive if buy
        timestamp: Execution time in nanoseconds
    """
    price: int
    quantity: int
    buy_order_id: int
    sell_order_id: int
    timestamp: int = field(default_factory=lambda: time.time_ns())
    
    def __repr__(self) -> str:
        return f"Trade(px={self.price}, qty={self.quantity}, buy={self.buy_order_id}, sell={self.sell_order_id})"