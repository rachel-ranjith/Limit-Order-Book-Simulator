"""LOBSTER data format parser.

LOBSTER (Limit Order Book System - The Efficient Reconstructor)
https://lobsterdata.com/

Message file format (CSV, no header):
  time, event_type, order_id, size, price, direction

Event types:
  1 = New limit order
  2 = Partial cancellation
  3 = Total cancellation  
  4 = Execution (visible)
  5 = Execution (hidden)
  6 = Cross trade
  7 = Trading halt

Direction:
  1 = Buy
  -1 = Sell
"""
from dataclasses import dataclass
from enum import IntEnum
from typing import Iterator, Optional
from pathlib import Path

class EventType(IntEnum):
    NEW_ORDER = 1
    PARTIAL_CANCEL = 2
    TOTAL_CANCEL = 3
    EXECUTE_VISIBLE = 4
    EXECUTE_HIDDEN = 5
    CROSS_TRADE = 6
    TRADING_HALT = 7

@dataclass
class LobsterMessage:
    """A single LOBSTER message."""
    timestamp: float
    event_type: EventType
    order_id: int
    size: int
    price: int
    direction: int
    
    @property
    def is_buy(self) -> bool:
        return self.direction == 1


def parse_lobster_file(filepath: str | Path) -> Iterator[LobsterMessage]:
    """Parse a LOBSTER message file.
    
    Args:
        filepath: Path to the _message_ CSV file
        
    Yields:
        LobsterMessage objects
    """
    with open(filepath, 'r') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            
            try:
                parts = line.split(',')
                yield LobsterMessage(
                    timestamp=float(parts[0]),
                    event_type=EventType(int(parts[1])),
                    order_id=int(parts[2]),
                    size=int(parts[3]),
                    price=int(parts[4]),
                    direction=int(parts[5])
                )
            except (ValueError, IndexError) as e:
                raise ValueError(f"Parse error line {line_num}: {line}") from e


def parse_lobster_orderbook(filepath: str | Path) -> dict:
    """Parse a LOBSTER orderbook snapshot file.
    
    Orderbook file format (CSV, no header):
      ask_price_1, ask_size_1, bid_price_1, bid_size_1, ...
      
    Returns:
        dict with 'asks' and 'bids' as lists of (price, size) tuples
    """
    with open(filepath, 'r') as f:
        line = f.readline().strip()
    
    parts = [int(x) for x in line.split(',')]
    
    asks = []
    bids = []
    
    for i in range(0, len(parts), 4):
        if i + 3 < len(parts):
            asks.append((parts[i], parts[i + 1]))
            bids.append((parts[i + 2], parts[i + 3]))
    
    return {'asks': asks, 'bids': bids}