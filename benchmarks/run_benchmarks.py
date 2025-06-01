#!/usr/bin/env python3
"""Benchmark suite using real AAPL market data.

Compares v1 (original) vs v2 (optimized) implementations.

Usage:
    python benchmarks/run_benchmarks.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Terminal colors
class C:
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    END = '\033[0m'

def print_header(text: str):
    width = 60
    print(f"\n{C.BOLD}{C.CYAN}{'═' * width}{C.END}")
    print(f"{C.BOLD}{C.CYAN}  {text.center(width - 4)}{C.END}")
    print(f"{C.BOLD}{C.CYAN}{'═' * width}{C.END}\n")

def print_metric(label: str, value: str, unit: str = "", bar_pct: float = None):
    label_width = 24
    value_str = f"{C.BOLD}{C.GREEN}{value}{C.END} {C.DIM}{unit}{C.END}"
    
    if bar_pct is not None:
        bar_width = 20
        filled = int(bar_pct * bar_width)
        bar = f"{C.GREEN}{'█' * filled}{C.DIM}{'░' * (bar_width - filled)}{C.END}"
        print(f"  {label:<{label_width}} {value_str:>30}  {bar}")
    else:
        print(f"  {label:<{label_width}} {value_str}")

def print_comparison(label: str, v1: float, v2: float, unit: str, lower_is_better: bool = True):
    if v1 == 0:
        return
    if lower_is_better:
        improvement = (v1 - v2) / v1 * 100
        better = v2 < v1
    else:
        improvement = (v2 - v1) / v1 * 100
        better = v2 > v1
    
    color = C.GREEN if better else C.RED
    arrow = "↓" if (better and lower_is_better) else "↑"
    sign = "+" if improvement > 0 else ""
    
    print(f"  {label:<20} {v1:>12,.0f} → {color}{v2:>12,.0f}{C.END} {unit:<6} {color}{sign}{improvement:>5.1f}% {arrow}{C.END}")

def load_aapl_messages():
    """Load AAPL message data."""
    lobster_file = Path("data/sample/AAPL_2012-06-21_34200000_57600000_message_1.csv")
    
    if not lobster_file.exists():
        print(f"  {C.RED}ERROR: AAPL data not found at {lobster_file}{C.END}")
        print(f"  {C.DIM}Download from: https://lobsterdata.com/info/DataSamples.php{C.END}")
        sys.exit(1)
    
    from data.parsers.lobster import parse_lobster_file, EventType
    
    messages = list(parse_lobster_file(lobster_file))
    print(f"  {C.DIM}Loaded {len(messages):,} AAPL messages{C.END}\n")
    return messages

def replay_with_v1(messages):
    """Replay messages using v1 (original) implementation."""
    from lob_v1 import OrderBook, Side
    from data.parsers.lobster import EventType
    
    book = OrderBook()
    id_map = {}
    
    start = time.perf_counter()
    
    for msg in messages:
        if msg.event_type == EventType.NEW_ORDER:
            side = Side.BUY if msg.is_buy else Side.SELL
            our_id = book.add_order(side, msg.price, msg.size)
            id_map[msg.order_id] = our_id
        elif msg.event_type == EventType.TOTAL_CANCEL:
            our_id = id_map.get(msg.order_id)
            if our_id:
                book.cancel_order(our_id)
                del id_map[msg.order_id]
    
    elapsed = time.perf_counter() - start
    
    return {
        'time': elapsed,
        'throughput': len(messages) / elapsed,
        'latency_ns': elapsed / len(messages) * 1e9,
        'trades': len(book.trades),
    }

def replay_with_v2(messages):
    """Replay messages using v2 (optimized) implementation."""
    from lob_v2 import OrderBook, Side
    from data.parsers.lobster import EventType
    
    book = OrderBook()
    id_map = {}
    
    start = time.perf_counter()
    
    for msg in messages:
        if msg.event_type == EventType.NEW_ORDER:
            side = Side.BUY if msg.is_buy else Side.SELL
            our_id = book.add_order(side, msg.price, msg.size)
            id_map[msg.order_id] = our_id
        elif msg.event_type == EventType.TOTAL_CANCEL:
            our_id = id_map.get(msg.order_id)
            if our_id:
                book.cancel_order(our_id)
                del id_map[msg.order_id]
    
    elapsed = time.perf_counter() - start
    
    return {
        'time': elapsed,
        'throughput': len(messages) / elapsed,
        'latency_ns': elapsed / len(messages) * 1e9,
        'trades': len(book.trades),
        'book': book,
    }

def run_operation_benchmarks(messages):
    """Benchmark individual operations using real message patterns."""
    print_header("OPERATION LATENCY")
    
    from lob_v2 import OrderBook, Side
    from data.parsers.lobster import EventType
    
    # Extract different operation types from real data
    new_orders = [m for m in messages if m.event_type == EventType.NEW_ORDER][:10000]
    
    # Benchmark: Add orders (no matching - use wide spread)
    book = OrderBook()
    add_times = []
    for msg in new_orders[:5000]:
        # Offset prices to prevent matching
        price = msg.price - 100000 if msg.is_buy else msg.price + 100000
        side = Side.BUY if msg.is_buy else Side.SELL
        
        start = time.perf_counter_ns()
        book.add_order(side, price, msg.size)
        add_times.append(time.perf_counter_ns() - start)
    
    avg_add = sum(add_times) / len(add_times)
    print_metric("add_order (no match)", f"{avg_add:.0f}", "ns", min(avg_add / 5000, 1.0))
    
    # Benchmark: Add orders (with matching)
    book2 = OrderBook()
    match_times = []
    for i, msg in enumerate(new_orders[:2000]):
        side = Side.BUY if msg.is_buy else Side.SELL
        
        # First add resting order, then crossing order
        if i % 2 == 0:
            book2.add_order(side, msg.price, msg.size)
        else:
            # Cross the spread
            cross_side = Side.SELL if msg.is_buy else Side.BUY
            start = time.perf_counter_ns()
            book2.add_order(cross_side, msg.price, msg.size)
            match_times.append(time.perf_counter_ns() - start)
    
    avg_match = sum(match_times) / len(match_times) if match_times else 0
    print_metric("add_order (match)", f"{avg_match:.0f}", "ns", min(avg_match / 10000, 1.0))
    
    # Benchmark: Cancel orders
    book3 = OrderBook()
    order_ids = []
    for msg in new_orders[:2000]:
        side = Side.BUY if msg.is_buy else Side.SELL
        oid = book3.add_order(side, msg.price, msg.size)
        order_ids.append(oid)
    
    cancel_times = []
    for oid in order_ids[:1000]:
        start = time.perf_counter_ns()
        book3.cancel_order(oid)
        cancel_times.append(time.perf_counter_ns() - start)
    
    avg_cancel = sum(cancel_times) / len(cancel_times)
    print_metric("cancel_order", f"{avg_cancel:.0f}", "ns", min(avg_cancel / 100000, 1.0))
    
    # Benchmark: Queries on populated book
    query_book = OrderBook()
    for msg in new_orders[:5000]:
        side = Side.BUY if msg.is_buy else Side.SELL
        query_book.add_order(side, msg.price, msg.size)
    
    # Best bid
    times = []
    for _ in range(10000):
        start = time.perf_counter_ns()
        query_book.get_best_bid()
        times.append(time.perf_counter_ns() - start)
    print_metric("get_best_bid", f"{sum(times)/len(times):.0f}", "ns", 0.1)
    
    # Best ask
    times = []
    for _ in range(10000):
        start = time.perf_counter_ns()
        query_book.get_best_ask()
        times.append(time.perf_counter_ns() - start)
    print_metric("get_best_ask", f"{sum(times)/len(times):.0f}", "ns", 0.1)
    
    # Spread
    times = []
    for _ in range(10000):
        start = time.perf_counter_ns()
        query_book.get_spread()
        times.append(time.perf_counter_ns() - start)
    print_metric("get_spread", f"{sum(times)/len(times):.0f}", "ns", 0.15)

def main():
    print(f"\n{C.BOLD}{C.CYAN}")
    print("  ╔═══════════════════════════════════════════════════════╗")
    print("  ║         LIMIT ORDER BOOK - BENCHMARK SUITE            ║")
    print("  ╚═══════════════════════════════════════════════════════╝")
    print(f"{C.END}")
    
    # Load real market data
    print_header("LOADING DATA")
    messages = load_aapl_messages()
    
    # Operation latency benchmarks
    run_operation_benchmarks(messages)
    
    # V1 vs V2 comparison on full replay
    print_header("V1 vs V2 FULL REPLAY COMPARISON")
    
    print(f"  {C.DIM}Running v1 (original)...{C.END}")
    v1_results = replay_with_v1(messages)
    print(f"  {C.DIM}Running v2 (optimized)...{C.END}\n")
    v2_results = replay_with_v2(messages)
    
    print(f"  {'Metric':<20} {'v1 (original)':>14} {'v2 (optimized)':>14} {'Change':>14}")
    print(f"  {C.DIM}{'-' * 65}{C.END}")
    
    print_comparison("Time", v1_results['time'] * 1000, v2_results['time'] * 1000, "ms", True)
    print_comparison("Throughput", v1_results['throughput'], v2_results['throughput'], "msg/s", False)
    print_comparison("Latency", v1_results['latency_ns'], v2_results['latency_ns'], "ns", True)
    
    # Final book state
    print_header("FINAL BOOK STATE")
    book = v2_results['book']
    best_bid = book.get_best_bid()
    best_ask = book.get_best_ask()
    
    print_metric("Messages processed", f"{len(messages):,}", "")
    print_metric("Trades executed", f"{v2_results['trades']:,}", "")
    print_metric("Best bid", f"${best_bid/10000:.2f}" if best_bid else "N/A", "")
    print_metric("Best ask", f"${best_ask/10000:.2f}" if best_ask else "N/A", "")
    if best_bid and best_ask:
        print_metric("Spread", f"${(best_ask-best_bid)/10000:.4f}", "")
    
    # Summary
    print_header("SUMMARY")
    
    improvement = (v1_results['throughput'] - v2_results['throughput']) / v1_results['throughput'] * -100
    
    print(f"""
  {C.BOLD}Limit Order Book Simulator{C.END}
  {C.DIM}Tested on AAPL 2012-06-21 ({len(messages):,} messages){C.END}
  {C.DIM}{'─' * 48}{C.END}
  
  {C.CYAN}►{C.END} v2 Throughput:    {C.BOLD}{C.GREEN}{v2_results['throughput']:>12,.0f} msg/sec{C.END}
  {C.CYAN}►{C.END} v2 Latency:       {C.BOLD}{C.GREEN}{v2_results['latency_ns']/1000:>12.2f} µs/msg{C.END}
  {C.CYAN}►{C.END} Improvement:      {C.BOLD}{C.GREEN}{improvement:>12.1f}%{C.END} faster than v1
  
  {C.DIM}{'─' * 48}{C.END}
  
  {C.BOLD}Optimizations Applied:{C.END}
    • __slots__ on Order/Trade classes
    • Direct attribute access (removed @property overhead)
    • Inlined hot path in matching loop
    • Optional timestamps (skip time.time_ns())
  
  {C.DIM}{'─' * 48}{C.END}
  {C.DIM}Platform: Apple M4, Python 3.13{C.END}
""")

if __name__ == "__main__":
    main()