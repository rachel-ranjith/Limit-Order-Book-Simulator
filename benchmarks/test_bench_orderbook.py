"""Benchmarks for OrderBook operations.

Run with: pytest benchmarks/ -v
Run with comparison: pytest benchmarks/ --benchmark-compare
Save baseline: pytest benchmarks/ --benchmark-save=baseline
"""
import random
import pytest
from lob_v2 import OrderBook, Side

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def empty_book():
    return OrderBook()

@pytest.fixture
def populated_book():
    """Book with 1000 orders on each side, spread across 100 price levels."""
    book = OrderBook()
    for i in range(1000):
        book.add_order(Side.BUY, 9000 + (i % 100), 10)   # Bids: 9000-9099
        book.add_order(Side.SELL, 9100 + (i % 100), 10)  # Asks: 9100-9199
    return book

# ---------------------------------------------------------------------------
# Add Order Benchmarks
# ---------------------------------------------------------------------------

def test_add_order_empty_book(benchmark, empty_book):
    """Measure add_order on empty book (no matching)."""
    def add():
        empty_book.add_order(Side.BUY, 100, 10)
    benchmark(add)

def test_add_order_no_match(benchmark, populated_book):
    """Add order that doesn't cross spread."""
    price = 9050  # Inside bid range, won't match
    def add():
        populated_book.add_order(Side.BUY, price, 10)
    benchmark(add)

def test_add_order_with_match(benchmark):
    """Add order that triggers a match."""
    def setup_and_match():
        book = OrderBook()
        book.add_order(Side.SELL, 100, 10)
        book.add_order(Side.BUY, 100, 10)  # This triggers match
    benchmark(setup_and_match)

# ---------------------------------------------------------------------------
# Cancel Order Benchmarks
# ---------------------------------------------------------------------------

def test_cancel_order(benchmark):
    """Cancel an order by ID. Recreates book each round for consistent measurement."""
    def setup_and_cancel():
        book = OrderBook()
        # Add 100 orders across 10 price levels
        oids = [book.add_order(Side.BUY, 100 + (i % 10), 10) for i in range(100)]
        # Cancel one from the middle (worst case - O(n) deque removal)
        book.cancel_order(oids[50])
    benchmark(setup_and_cancel)

# ---------------------------------------------------------------------------
# Query Benchmarks
# ---------------------------------------------------------------------------

def test_get_best_bid(benchmark, populated_book):
    """Query best bid price."""
    benchmark(populated_book.get_best_bid)

def test_get_best_ask(benchmark, populated_book):
    """Query best ask price."""
    benchmark(populated_book.get_best_ask)

def test_get_spread(benchmark, populated_book):
    """Query spread."""
    benchmark(populated_book.get_spread)

def test_get_volume_at_price(benchmark, populated_book):
    """Query volume at a specific price."""
    def query():
        populated_book.get_volume_at_price(Side.BUY, 9050)
    benchmark(query)

# ---------------------------------------------------------------------------
# Throughput Test (not pytest-benchmark, raw measurement)
# ---------------------------------------------------------------------------

def test_throughput_orders_per_second():
    """Measure raw throughput: orders processed per second."""
    import time
    
    book = OrderBook()
    n_orders = 100_000
    
    # Pre-generate random orders
    orders = [
        (random.choice([Side.BUY, Side.SELL]), 
         random.randint(9000, 9200), 
         random.randint(1, 100))
        for _ in range(n_orders)
    ]
    
    start = time.perf_counter()
    for side, price, qty in orders:
        book.add_order(side, price, qty)
    elapsed = time.perf_counter() - start
    
    ops_per_sec = n_orders / elapsed
    print(f"\n{'='*50}")
    print(f"Throughput: {ops_per_sec:,.0f} orders/sec")
    print(f"Latency: {elapsed/n_orders*1e6:.2f} µs/order")
    print(f"Total time: {elapsed:.2f}s for {n_orders:,} orders")
    print(f"Trades executed: {len(book.trades):,}")
    print(f"{'='*50}")
    
    assert ops_per_sec > 10_000, "Throughput should exceed 10k orders/sec"

# ---------------------------------------------------------------------------
# Memory Profile (optional, run manually)
# ---------------------------------------------------------------------------

def memory_profile():
    """Run manually: python -c 'from benchmarks.bench_orderbook import memory_profile; memory_profile()'"""
    import tracemalloc
    
    tracemalloc.start()
    book = OrderBook()
    
    for i in range(100_000):
        book.add_order(Side.BUY, 9000 + (i % 1000), 10)
        book.add_order(Side.SELL, 10000 + (i % 1000), 10)
    
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    print(f"\n{'='*50}")
    print(f"Current memory: {current / 1e6:.1f} MB")
    print(f"Peak memory: {peak / 1e6:.1f} MB")
    print(f"Orders in book: {len(book._orders):,}")
    print(f"{'='*50}")

if __name__ == '__main__':
    memory_profile()