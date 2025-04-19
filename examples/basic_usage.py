"""Basic order book usage example."""
from lob_v2 import OrderBook, Side

def main():
    book = OrderBook()
    
    book.add_order(Side.BUY, 9950, 100)
    book.add_order(Side.BUY, 9900, 200)
    book.add_order(Side.SELL, 10050, 150)
    book.add_order(Side.SELL, 10100, 100)
    
    print(f"Best bid: ${book.get_best_bid() / 100:.2f}")
    print(f"Best ask: ${book.get_best_ask() / 100:.2f}")
    print(f"Spread:   ${book.get_spread() / 100:.2f}")
    print()
    
    print("Submitting crossing buy order: 75 @ $100.50...")
    book.add_order(Side.BUY, 10050, 75)
    
    print(f"Trades executed: {len(book.trades)}")
    for trade in book.trades:
        print(f"  Filled {trade.quantity} @ ${trade.price / 100:.2f}")
    print()
    
    print("Updated book state:")
    print(f"Best bid: ${book.get_best_bid() / 100:.2f}")
    print(f"Best ask: ${book.get_best_ask() / 100:.2f}")
    print(f"Volume at best ask: {book.get_volume_at_price(Side.SELL, 10050)}")
    print()
    
    print("Cancelling order...")
    oid = book.add_order(Side.BUY, 9800, 500)
    print(f"Added order {oid}, volume at 9800: {book.get_volume_at_price(Side.BUY, 9800)}")
    book.cancel_order(oid)
    print(f"After cancel, volume at 9800: {book.get_volume_at_price(Side.BUY, 9800)}")

if __name__ == '__main__':
    main()