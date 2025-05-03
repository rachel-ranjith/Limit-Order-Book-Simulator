"""Tests for matching engine edge cases."""
import pytest
from lob_v2 import OrderBook, Side


class TestMatchingEdgeCases:
    def test_aggressive_buy_sweeps_multiple_levels(self):
        """Large buy order matches through several ask levels."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 10)
        book.add_order(Side.SELL, 101, 10)
        book.add_order(Side.SELL, 102, 10)
        
        book.add_order(Side.BUY, 102, 25)
        
        assert len(book.trades) == 3
        assert book.trades[0].price == 100
        assert book.trades[1].price == 101
        assert book.trades[2].price == 102
        assert book.get_volume_at_price(Side.SELL, 102) == 5
    
    def test_aggressive_sell_sweeps_multiple_levels(self):
        """Large sell order matches through several bid levels."""
        book = OrderBook()
        book.add_order(Side.BUY, 102, 10)
        book.add_order(Side.BUY, 101, 10)
        book.add_order(Side.BUY, 100, 10)
        
        book.add_order(Side.SELL, 100, 25)
        
        assert len(book.trades) == 3
        assert book.trades[0].price == 102
        assert book.trades[1].price == 101
        assert book.trades[2].price == 100
    
    def test_multiple_orders_same_price_fifo(self):
        """Orders at same price fill in FIFO order."""
        book = OrderBook()
        oid1 = book.add_order(Side.SELL, 100, 10)
        oid2 = book.add_order(Side.SELL, 100, 10)
        oid3 = book.add_order(Side.SELL, 100, 10)
        
        book.add_order(Side.BUY, 100, 15)
        
        assert len(book.trades) == 2
        assert book.trades[0].sell_order_id == oid1
        assert book.trades[0].quantity == 10
        assert book.trades[1].sell_order_id == oid2
        assert book.trades[1].quantity == 5
    
    def test_self_crossing_not_possible(self):
        """New order matches against existing, not itself."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 50)
        book.add_order(Side.BUY, 100, 50)
        
        assert len(book.trades) == 1
        assert book.get_best_bid() is None
        assert book.get_best_ask() is None
    
    def test_exact_fill_removes_from_book(self):
        """Fully filled orders are removed from book."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 100)
        book.add_order(Side.BUY, 100, 100)
        
        assert book.get_volume_at_price(Side.SELL, 100) == 0
        assert len(book._orders) == 0
    
    def test_partial_fill_stays_in_book(self):
        """Partially filled resting order stays in book."""
        book = OrderBook()
        oid = book.add_order(Side.SELL, 100, 100)
        book.add_order(Side.BUY, 100, 30)
        
        assert book.get_volume_at_price(Side.SELL, 100) == 70
        order = book.get_order(oid)
        assert order is not None
        assert order.remaining == 70


class TestPriceImprovement:
    def test_buy_gets_better_price(self):
        """Buy order willing to pay 105 gets filled at 100."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 50)
        book.add_order(Side.BUY, 105, 50)
        
        assert book.trades[0].price == 100
    
    def test_sell_gets_better_price(self):
        """Sell order willing to accept 95 gets filled at 100."""
        book = OrderBook()
        book.add_order(Side.BUY, 100, 50)
        book.add_order(Side.SELL, 95, 50)
        
        assert book.trades[0].price == 100