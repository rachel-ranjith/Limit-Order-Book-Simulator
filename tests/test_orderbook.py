"""Tests for OrderBook functionality."""
import pytest
from lob_v2 import OrderBook, Side


class TestBasicOperations:
    def test_add_single_bid(self):
        """Adding a buy order updates best bid and volume."""
        book = OrderBook()
        oid = book.add_order(Side.BUY, 100, 10)
        assert oid == 1
        assert book.get_best_bid() == 100
        assert book.get_best_ask() is None
        assert book.get_volume_at_price(Side.BUY, 100) == 10
    
    def test_add_single_ask(self):
        """Adding a sell order updates best ask."""
        book = OrderBook()
        book.add_order(Side.SELL, 101, 5)
        assert book.get_best_ask() == 101
        assert book.get_best_bid() is None
    
    def test_spread_calculation(self):
        """Spread is best ask minus best bid."""
        book = OrderBook()
        book.add_order(Side.BUY, 100, 10)
        book.add_order(Side.SELL, 102, 10)
        assert book.get_spread() == 2
    
    def test_cancel_order(self):
        """Cancelling an order removes it from the book."""
        book = OrderBook()
        oid = book.add_order(Side.BUY, 100, 10)
        assert book.cancel_order(oid) is True
        assert book.get_best_bid() is None
        assert book.cancel_order(oid) is False


class TestMatching:
    """Tests for order matching and trade execution."""
    
    def test_full_match(self):
        """Crossing order fully matches and clears both sides."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 10)
        book.add_order(Side.BUY, 100, 10)
        
        assert book.get_best_bid() is None
        assert book.get_best_ask() is None
        assert len(book.trades) == 1
        assert book.trades[0].quantity == 10
        assert book.trades[0].price == 100
    
    def test_partial_fill_aggressor(self):
        """Aggressor order partially fills, remainder rests on book."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 5)
        book.add_order(Side.BUY, 100, 10)
        
        assert len(book.trades) == 1
        assert book.trades[0].quantity == 5
        assert book.get_best_bid() == 100
        assert book.get_volume_at_price(Side.BUY, 100) == 5
    
    def test_partial_fill_resting(self):
        """Resting order partially fills, remainder stays on book."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 10)
        book.add_order(Side.BUY, 100, 5)
        
        assert len(book.trades) == 1
        assert book.get_best_ask() == 100
        assert book.get_volume_at_price(Side.SELL, 100) == 5
    
    def test_price_improvement(self):
        """Buy at higher price executes at resting ask price."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 10)
        book.add_order(Side.BUY, 105, 10)
        
        assert book.trades[0].price == 100
    
    def test_time_priority(self):
        """Orders at same price fill in FIFO order."""
        book = OrderBook()
        oid1 = book.add_order(Side.SELL, 100, 5)
        oid2 = book.add_order(Side.SELL, 100, 5)
        book.add_order(Side.BUY, 100, 5)
        
        assert book.trades[0].sell_order_id == oid1
        assert book.get_volume_at_price(Side.SELL, 100) == 5
    
    def test_multiple_price_levels(self):
        """Aggressive order sweeps through multiple price levels."""
        book = OrderBook()
        book.add_order(Side.SELL, 100, 5)
        book.add_order(Side.SELL, 101, 5)
        book.add_order(Side.BUY, 101, 8)
        
        assert len(book.trades) == 2
        assert book.trades[0].price == 100
        assert book.trades[1].price == 101
        assert book.get_best_ask() == 101
        assert book.get_volume_at_price(Side.SELL, 101) == 2


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_no_match_prices_dont_cross(self):
        """Orders that don't cross the spread remain on book."""
        book = OrderBook()
        book.add_order(Side.SELL, 101, 10)
        book.add_order(Side.BUY, 100, 10)
        
        assert len(book.trades) == 0
        assert book.get_spread() == 1
    
    def test_empty_book(self):
        """Empty book returns None for all queries."""
        book = OrderBook()
        assert book.get_best_bid() is None
        assert book.get_best_ask() is None
        assert book.get_spread() is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])