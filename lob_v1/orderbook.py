"""Limit Order Book with price-time priority matching."""
from typing import Optional
from sortedcontainers import SortedDict
from .order import Order, Side
from .price_level import PriceLevel
from .trade import Trade

class OrderBook:
    """Limit order book with matching engine.
    
    Design choices:
    - SortedDict for bids/asks: O(log n) insert, O(1) best price
    - Dict for order lookup: O(1) cancel by ID
    - Price stored as int (cents/ticks) to avoid float issues
    """
    def __init__(self):
        self._bids: SortedDict[int, PriceLevel] = SortedDict()
        self._asks: SortedDict[int, PriceLevel] = SortedDict()
        self._orders: dict[int, Order] = {}
        self._next_id = 1
        self.trades: list[Trade] = []
    
    def add_order(self, side: Side, price: int, quantity: int) -> int:
        """Add a limit order. Returns order_id. May trigger matches."""
        order = Order(
            id=self._next_id,
            side=side,
            price=price,
            quantity=quantity
        )
        self._next_id += 1
        
        self._match(order)
        
        if not order.is_filled:
            self._add_to_book(order)
        
        return order.id
    
    def cancel_order(self, order_id: int) -> bool:
        """Cancel an order by ID. Returns True if found and cancelled."""
        order = self._orders.get(order_id)
        if order is None or order.is_filled:
            return False
        
        book = self._bids if order.side == Side.BUY else self._asks
        key = -order.price if order.side == Side.BUY else order.price
        
        if key in book:
            level = book[key]
            if level.remove(order):
                if level.is_empty():
                    del book[key]
                del self._orders[order_id]
                return True
        return False
    
    def get_best_bid(self) -> Optional[int]:
        """Highest bid price, or None if no bids."""
        if not self._bids:
            return None
        return -self._bids.peekitem(0)[0]
    
    def get_best_ask(self) -> Optional[int]:
        """Lowest ask price, or None if no asks."""
        if not self._asks:
            return None
        return self._asks.peekitem(0)[0]
    
    def get_spread(self) -> Optional[int]:
        """Best ask - best bid, or None if no two-sided market."""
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
        """Look up order by ID."""
        return self._orders.get(order_id)
    
    def _add_to_book(self, order: Order) -> None:
        """Add order to appropriate side of book."""
        book = self._bids if order.side == Side.BUY else self._asks
        key = -order.price if order.side == Side.BUY else order.price
        
        if key not in book:
            book[key] = PriceLevel(order.price)
        
        book[key].add(order)
        self._orders[order.id] = order
    
    def _match(self, incoming: Order) -> None:
        """Match incoming order against resting orders."""
        if incoming.side == Side.BUY:
            self._match_buy(incoming)
        else:
            self._match_sell(incoming)
    
    def _match_buy(self, buy: Order) -> None:
        """Match buy order against asks."""
        while buy.remaining > 0 and self._asks:
            best_ask_key = self._asks.peekitem(0)[0]
            if buy.price < best_ask_key:
                break
            
            level = self._asks[best_ask_key]
            self._execute_against_level(buy, level, Side.SELL)
            
            if level.is_empty():
                del self._asks[best_ask_key]
    
    def _match_sell(self, sell: Order) -> None:
        """Match sell order against bids."""
        while sell.remaining > 0 and self._bids:
            best_bid_key = self._bids.peekitem(0)[0]
            best_bid_price = -best_bid_key
            if sell.price > best_bid_price:
                break
            
            level = self._bids[best_bid_key]
            self._execute_against_level(sell, level, Side.BUY)
            
            if level.is_empty():
                del self._bids[best_bid_key]
    
    def _execute_against_level(self, aggressor: Order, level: PriceLevel, resting_side: Side) -> None:
        """Execute aggressor against orders at a price level."""
        while aggressor.remaining > 0 and not level.is_empty():
            resting = level.peek()
            fill_qty = min(aggressor.remaining, resting.remaining)
            
            aggressor.fill(fill_qty)
            resting.fill(fill_qty)
            level.update_volume(-fill_qty)
            
            if aggressor.side == Side.BUY:
                trade = Trade(level.price, fill_qty, aggressor.id, resting.id)
            else:
                trade = Trade(level.price, fill_qty, resting.id, aggressor.id)
            self.trades.append(trade)
            
            if resting.is_filled:
                level.pop()
                if resting.id in self._orders:
                    del self._orders[resting.id]
    
    def __repr__(self) -> str:
        bid = self.get_best_bid()
        ask = self.get_best_ask()
        return f"OrderBook(bid={bid}, ask={ask}, spread={self.get_spread()})"