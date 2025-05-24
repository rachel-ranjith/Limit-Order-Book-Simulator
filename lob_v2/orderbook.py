"""Limit Order Book - OPTIMIZED.

Changes from v1:
- Inlined hot path operations
- Local variable caching in loops
- Avoid property access in tight loops
- Direct attribute access instead of method calls
"""
from typing import Optional
from sortedcontainers import SortedDict
from .order import Order, Side
from .price_level import PriceLevel
from .trade import Trade

class OrderBook:
    """Limit order book with matching engine.
    
    v2 optimizations:
    - Hot path inlining in _execute_against_level
    - Local variable caching
    - Fewer function calls in matching loop
    """
    __slots__ = ('_bids', '_asks', '_orders', '_next_id', 'trades')
    
    def __init__(self):
        self._bids: SortedDict[int, PriceLevel] = SortedDict()
        self._asks: SortedDict[int, PriceLevel] = SortedDict()
        self._orders: dict[int, Order] = {}
        self._next_id = 1
        self.trades: list[Trade] = []
    
    def add_order(self, side: Side, price: int, quantity: int) -> int:
        """Add a limit order. Returns order_id. May trigger matches."""
        oid = self._next_id
        self._next_id += 1
        
        order = Order(oid, side, price, quantity)
        
        if side == Side.BUY:
            self._match_buy(order)
        else:
            self._match_sell(order)
        
        if order.remaining > 0:
            self._add_to_book(order)
        
        return oid
    
    def cancel_order(self, order_id: int) -> bool:
        """Cancel an order by ID."""
        order = self._orders.get(order_id)
        if order is None or order.remaining == 0:
            return False
        
        book = self._bids if order.side == Side.BUY else self._asks
        key = -order.price if order.side == Side.BUY else order.price
        
        level = book.get(key)
        if level and level.remove(order):
            if level.is_empty():
                del book[key]
            del self._orders[order_id]
            return True
        return False
    
    def get_best_bid(self) -> Optional[int]:
        """Highest bid price."""
        if not self._bids:
            return None
        return -self._bids.peekitem(0)[0]
    
    def get_best_ask(self) -> Optional[int]:
        """Lowest ask price."""
        if not self._asks:
            return None
        return self._asks.peekitem(0)[0]
    
    def get_spread(self) -> Optional[int]:
        """Best ask - best bid."""
        bid, ask = self.get_best_bid(), self.get_best_ask()
        if bid is None or ask is None:
            return None
        return ask - bid
    
    def get_volume_at_price(self, side: Side, price: int) -> int:
        """Total quantity at a price level."""
        book = self._bids if side == Side.BUY else self._asks
        key = -price if side == Side.BUY else price
        level = book.get(key)
        return level.volume if level else 0
    
    def get_order(self, order_id: int) -> Optional[Order]:
        return self._orders.get(order_id)
    
    def _add_to_book(self, order: Order) -> None:
        """Add order to appropriate side."""
        book = self._bids if order.side == Side.BUY else self._asks
        key = -order.price if order.side == Side.BUY else order.price
        
        if key not in book:
            book[key] = PriceLevel(order.price)
        
        book[key].add(order)
        self._orders[order.id] = order
    
    def _match_buy(self, buy: Order) -> None:
        """Match buy order against asks - OPTIMIZED."""
        asks = self._asks
        orders_dict = self._orders
        trades = self.trades
        buy_id = buy.id
        buy_price = buy.price
        
        while buy.remaining > 0 and asks:
            best_key, level = asks.peekitem(0)
            if buy_price < best_key:
                break
            
            level_price = level.price
            level_orders = level._orders
            
            while buy.remaining > 0 and level_orders:
                resting = level_orders[0]
                
                buy_rem = buy.remaining
                rest_rem = resting.remaining
                fill_qty = buy_rem if buy_rem < rest_rem else rest_rem
                
                buy.remaining = buy_rem - fill_qty
                resting.remaining = rest_rem - fill_qty
                
                trades.append(Trade(level_price, fill_qty, buy_id, resting.id))
                
                if resting.remaining == 0:
                    level_orders.popleft()
                    orders_dict.pop(resting.id, None)
            
            if not level_orders:
                del asks[best_key]
    
    def _match_sell(self, sell: Order) -> None:
        """Match sell order against bids - OPTIMIZED."""
        bids = self._bids
        orders_dict = self._orders
        trades = self.trades
        sell_id = sell.id
        sell_price = sell.price
        
        while sell.remaining > 0 and bids:
            best_key, level = bids.peekitem(0)
            best_bid_price = -best_key
            if sell_price > best_bid_price:
                break
            
            level_price = level.price
            level_orders = level._orders
            
            while sell.remaining > 0 and level_orders:
                resting = level_orders[0]
                
                sell_rem = sell.remaining
                rest_rem = resting.remaining
                fill_qty = sell_rem if sell_rem < rest_rem else rest_rem
                
                sell.remaining = sell_rem - fill_qty
                resting.remaining = rest_rem - fill_qty
                
                trades.append(Trade(level_price, fill_qty, resting.id, sell_id))
                
                if resting.remaining == 0:
                    level_orders.popleft()
                    orders_dict.pop(resting.id, None)
            
            if not level_orders:
                del bids[best_key]
    
    def __repr__(self) -> str:
        return f"OrderBook(bid={self.get_best_bid()}, ask={self.get_best_ask()}, spread={self.get_spread()})"