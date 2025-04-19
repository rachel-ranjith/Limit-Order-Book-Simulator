"""Replay LOBSTER market data through the order book."""
import sys
from pathlib import Path

from data import replay_lobster_data

def main():
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = 'data/sample/AAPL_2012-06-21_34200000_57600000_message_1.csv'
    
    if not Path(filepath).exists():
        print(f"File not found: {filepath}")
        print("\nUsage: python examples/replay_data.py <path_to_lobster_messages.csv>")
        print("\nDownload sample data from: https://lobsterdata.com/info/DataSamples.php")
        sys.exit(1)
    
    # Replay the data
    book, stats = replay_lobster_data(filepath, verbose=True)
    
    # Show some additional stats
    print(f"\nBook depth:")
    print(f"  Bid levels: {len(book._bids)}")
    print(f"  Ask levels: {len(book._asks)}")
    
    if book.trades:
        prices = [t.price for t in book.trades]
        print(f"\nTrade statistics:")
        print(f"  Total trades: {len(book.trades):,}")
        print(f"  Price range: ${min(prices)/10000:.2f} - ${max(prices)/10000:.2f}")

if __name__ == '__main__':
    main()