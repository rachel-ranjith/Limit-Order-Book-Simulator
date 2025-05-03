"""Tests for Order class."""
import pytest
from lob_v2 import Order, Side


class TestOrder:
    def test_create_order(self):
        order = Order(1, Side.BUY, 10000, 100)
        assert order.id == 1
        assert order.side == Side.BUY
        assert order.price == 10000
        assert order.quantity == 100
        assert order.remaining == 100
    
    def test_fill_partial(self):
        order = Order(1, Side.BUY, 10000, 100)
        filled = order.fill(30)
        assert filled == 30
        assert order.remaining == 70
    
    def test_fill_exact(self):
        order = Order(1, Side.BUY, 10000, 100)
        filled = order.fill(100)
        assert filled == 100
        assert order.remaining == 0
    
    def test_fill_more_than_remaining(self):
        order = Order(1, Side.BUY, 10000, 100)
        filled = order.fill(150)
        assert filled == 100
        assert order.remaining == 0
    
    def test_multiple_fills(self):
        order = Order(1, Side.SELL, 10000, 100)
        order.fill(25)
        order.fill(25)
        order.fill(25)
        assert order.remaining == 25
    
    def test_side_enum(self):
        assert Side.BUY.value == "BUY"
        assert Side.SELL.value == "SELL"