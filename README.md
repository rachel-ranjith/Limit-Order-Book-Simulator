# Limit Order Book Simulator

A high-performance limit order book implementation in Python, demonstrating market microstructure mechanics and performance optimization.

## Performance

**Tested on real AAPL market data (118,497 messages)**

| Metric | Result |
|--------|--------|
| Throughput | **1.95M msg/sec** |
| Latency | **0.51 µs/msg** |
| v1 → v2 Improvement | **65% faster** |

![Benchmark Results](docs/benchmark_1.png)
![Summary](docs/benchmark_2.png)

## Features

- Price-time priority matching (standard exchange semantics)
- Partial fills across multiple resting orders
- O(log n) order insertion, O(1) top-of-book queries
- LOBSTER format data replay for real market data

## Quick Start

```bash
pip install sortedcontainers pytest pytest-benchmark

# Run tests
pytest tests/ -v

# Run benchmarks on AAPL data
python benchmarks/run_benchmarks.py

# Replay market data
python -m examples.replay_data
```

## Project Structure

```
├── lob/                    # Order book engine
├── lob_v1/                 # Original implementation (for comparison)
├── data/                   # LOBSTER parser & replay engine
├── benchmarks/             # Performance testing
├── tests/                  # Unit tests (32 passing)
└── examples/               # Usage demos
```

## Design Decisions

| Component | Choice | Why |
|-----------|--------|-----|
| Bids/Asks | `SortedDict` | O(log n) insert + O(1) best price |
| Order lookup | `dict[id, Order]` | O(1) cancel by ID |
| Price levels | `deque[Order]` | FIFO for time priority |
| Prices | Integer (cents) | Avoid float comparison bugs |

## Optimization Journey

Profiled v1, found bottlenecks, optimized to v2:

| Change | Impact |
|--------|--------|
| `__slots__` on classes | ~40% memory reduction |
| Direct attributes (no `@property`) | Eliminated 900K+ calls |
| Inlined matching loop | Fewer function calls in hot path |
| Optional timestamps | Skip `time.time_ns()` overhead |

**Result: 65% throughput improvement on real market data**

## Data Format

Supports [LOBSTER](https://lobsterdata.com/) format (academic standard for market microstructure research). Download sample data from their website.