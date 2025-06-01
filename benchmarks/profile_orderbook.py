"""Detailed profiling for identifying bottlenecks.

Usage:
    python benchmarks/profile_orderbook.py cpu
    python benchmarks/profile_orderbook.py memory
    python benchmarks/profile_orderbook.py both
    
Outputs saved to benchmarks/profiles/
"""
import cProfile
import pstats
import tracemalloc
import random
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from lob_v2 import OrderBook, Side

PROFILES_DIR = Path(__file__).parent / "profiles"
PROFILES_DIR.mkdir(exist_ok=True)

def generate_orders(n: int):
    """Pre-generate random orders."""
    return [
        (random.choice([Side.BUY, Side.SELL]),
         random.randint(9000, 9200),
         random.randint(1, 100))
        for _ in range(n)
    ]

def run_workload(orders):
    """Standard workload: add all orders."""
    book = OrderBook()
    for side, price, qty in orders:
        book.add_order(side, price, qty)
    return book

def profile_cpu(n_orders: int = 100_000):
    """Profile CPU usage, save to profiles/cpu_profile.txt"""
    print(f"Running CPU profile with {n_orders:,} orders...")
    orders = generate_orders(n_orders)
    
    profiler = cProfile.Profile()
    profiler.enable()
    book = run_workload(orders)
    profiler.disable()
    
    profile_path = PROFILES_DIR / "cpu_profile.prof"
    profiler.dump_stats(profile_path)
    
    stats_path = PROFILES_DIR / "cpu_profile.txt"
    with open(stats_path, "w") as f:
        stats = pstats.Stats(profiler, stream=f)
        stats.sort_stats("cumulative")
        f.write(f"=== CPU Profile: {n_orders:,} orders ===\n")
        f.write(f"Trades executed: {len(book.trades):,}\n\n")
        stats.print_stats(30)
    
    print(f"\nTop functions by cumulative time:")
    print("-" * 60)
    stats = pstats.Stats(profiler)
    stats.sort_stats("cumulative")
    stats.print_stats(15)
    
    print(f"\nFull results saved to: {stats_path}")
    print(f"Raw profile saved to: {profile_path}")
    print(f"  Visualize with: snakeviz {profile_path}")

def profile_memory(n_orders: int = 100_000):
    """Profile memory usage, save to profiles/memory_profile.txt"""
    print(f"Running memory profile with {n_orders:,} orders...")
    orders = generate_orders(n_orders)
    
    tracemalloc.start()
    snapshot1 = tracemalloc.take_snapshot()
    
    book = run_workload(orders)
    
    snapshot2 = tracemalloc.take_snapshot()
    tracemalloc.stop()
    
    top_stats = snapshot2.compare_to(snapshot1, "lineno")    
    mem_path = PROFILES_DIR / "memory_profile.txt"
    with open(mem_path, "w") as f:
        f.write(f"=== Memory Profile: {n_orders:,} orders ===\n")
        f.write(f"Orders in book: {len(book._orders):,}\n")
        f.write(f"Trades executed: {len(book.trades):,}\n\n")
        f.write("Top 20 memory allocations:\n")
        f.write("-" * 60 + "\n")
        for stat in top_stats[:20]:
            f.write(f"{stat}\n")
    
    # Print to console
    current, peak = tracemalloc.get_traced_memory() if tracemalloc.is_tracing() else (0, 0)
    
    print(f"\n{'='*60}")
    print(f"Orders in book: {len(book._orders):,}")
    print(f"Trades executed: {len(book.trades):,}")
    print(f"\nTop 10 memory allocations:")
    print("-" * 60)
    for stat in top_stats[:10]:
        print(stat)
    
    # Calculate total memory from snapshot
    total = sum(stat.size for stat in snapshot2.statistics("filename"))
    print(f"\nTotal traced memory: {total / 1e6:.1f} MB")
    print(f"Results saved to: {mem_path}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python profile_orderbook.py [cpu|memory|both]")
        sys.exit(1)
    
    mode = sys.argv[1].lower()
    n_orders = int(sys.argv[2]) if len(sys.argv) > 2 else 100_000
    
    if mode in ("cpu", "both"):
        profile_cpu(n_orders)
    if mode in ("memory", "both"):
        if mode == "both":
            print("\n" + "="*60 + "\n")
        profile_memory(n_orders)

if __name__ == "__main__":
    main()