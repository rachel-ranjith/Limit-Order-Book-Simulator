"""Message replay engine for order book reconstruction.

Replays historical order messages through the order book
to reconstruct market state at any point in time.
"""
import time
from typing import Iterator, Callable, Optional
from pathlib import Path
from dataclasses import dataclass, field

from lob_v2 import OrderBook, Side
from data.parsers.lobster import LobsterMessage, EventType, parse_lobster_file


@dataclass
class ReplayStats:
    """Statistics from a replay session."""
    messages_processed: int = 0
    orders_added: int = 0
    orders_cancelled: int = 0
    executions: int = 0
    errors: int = 0
    elapsed_time: float = 0.0
    
    @property
    def messages_per_second(self) -> float:
        if self.elapsed_time == 0:
            return 0
        return self.messages_processed / self.elapsed_time


class OrderBookReplayer:
    """Replays LOBSTER messages through an OrderBook.
    
    Handles the mapping between LOBSTER order IDs and our internal IDs.
    """
    
    def __init__(self, book: Optional[OrderBook] = None):
        self.book = book or OrderBook()
        self._id_map: dict[int, int] = {}
        self._reverse_id_map: dict[int, int] = {}
        self.stats = ReplayStats()
    
    def process_message(self, msg: LobsterMessage) -> bool:
        """Process a single LOBSTER message.
        
        Returns True if processed successfully.
        """
        try:
            if msg.event_type == EventType.NEW_ORDER:
                self._handle_new_order(msg)
            elif msg.event_type in (EventType.TOTAL_CANCEL, EventType.PARTIAL_CANCEL):
                self._handle_cancel(msg)
            elif msg.event_type in (EventType.EXECUTE_VISIBLE, EventType.EXECUTE_HIDDEN):
                self._handle_execution(msg)
            
            self.stats.messages_processed += 1
            return True
            
        except Exception as e:
            self.stats.errors += 1
            return False
    
    def _handle_new_order(self, msg: LobsterMessage) -> None:
        """Add a new limit order."""
        side = Side.BUY if msg.is_buy else Side.SELL
        our_id = self.book.add_order(side, msg.price, msg.size)
        
        self._id_map[msg.order_id] = our_id
        self._reverse_id_map[our_id] = msg.order_id
        self.stats.orders_added += 1
    
    def _handle_cancel(self, msg: LobsterMessage) -> None:
        """Cancel an existing order."""
        our_id = self._id_map.get(msg.order_id)
        if our_id is not None:
            self.book.cancel_order(our_id)
            del self._id_map[msg.order_id]
            self._reverse_id_map.pop(our_id, None)
            self.stats.orders_cancelled += 1
    
    def _handle_execution(self, msg: LobsterMessage) -> None:
        """Handle an execution message.
        
        Note: In LOBSTER, executions are reported separately from order adds.
        Our matching engine handles executions automatically, so we just
        track the stat here.
        """
        self.stats.executions += 1
    
    def replay_file(self, filepath: str | Path, 
                    progress_callback: Optional[Callable[[int], None]] = None,
                    max_messages: Optional[int] = None) -> ReplayStats:
        """Replay an entire LOBSTER message file.
        
        Args:
            filepath: Path to LOBSTER message file
            progress_callback: Called with message count periodically
            max_messages: Stop after this many messages (for testing)
            
        Returns:
            ReplayStats with summary
        """
        start_time = time.perf_counter()
        
        for i, msg in enumerate(parse_lobster_file(filepath)):
            if max_messages and i >= max_messages:
                break
                
            self.process_message(msg)
            
            if progress_callback and i % 10000 == 0:
                progress_callback(i)
        
        self.stats.elapsed_time = time.perf_counter() - start_time
        return self.stats
    
    def get_book_state(self) -> dict:
        """Get current order book state."""
        return {
            'best_bid': self.book.get_best_bid(),
            'best_ask': self.book.get_best_ask(),
            'spread': self.book.get_spread(),
            'trade_count': len(self.book.trades),
        }


def replay_lobster_data(message_file: str | Path,
                        max_messages: Optional[int] = None,
                        verbose: bool = True) -> tuple[OrderBook, ReplayStats]:
    """Convenience function to replay LOBSTER data.
    
    Args:
        message_file: Path to LOBSTER message CSV
        max_messages: Limit messages processed
        verbose: Print progress
        
    Returns:
        (OrderBook, ReplayStats)
    """
    replayer = OrderBookReplayer()
    
    def progress(count: int):
        if verbose:
            print(f"  Processed {count:,} messages...", end='\r')
    
    if verbose:
        print(f"Replaying: {message_file}")
    
    stats = replayer.replay_file(message_file, progress, max_messages)
    
    if verbose:
        print(f"\n{'='*50}")
        print(f"Messages processed: {stats.messages_processed:,}")
        print(f"Orders added:       {stats.orders_added:,}")
        print(f"Orders cancelled:   {stats.orders_cancelled:,}")
        print(f"Executions:         {stats.executions:,}")
        print(f"Errors:             {stats.errors:,}")
        print(f"Time:               {stats.elapsed_time:.2f}s")
        print(f"Throughput:         {stats.messages_per_second:,.0f} msg/sec")
        print(f"{'='*50}")
        
        state = replayer.get_book_state()
        print(f"Final book state:")
        print(f"  Best bid: {state['best_bid']}")
        print(f"  Best ask: {state['best_ask']}")
        print(f"  Spread:   {state['spread']}")
        print(f"  Trades:   {state['trade_count']:,}")
    
    return replayer.book, stats