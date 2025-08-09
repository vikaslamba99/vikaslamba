import sys
import os
from sqlalchemy.orm import Session

# Add the parent directory to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import SessionLocal
from backend.models import Stock, StockPrice

def verify_data():
    """
    Connects to the DB and verifies if technical indicators have been populated.
    """
    db: Session = SessionLocal()
    try:
        # Get a stock to check, e.g., AAPL
        stock_ticker = 'AAPL'
        stock = db.query(Stock).filter(Stock.ticker == stock_ticker).first()
        if not stock:
            print(f"Could not find stock with ticker {stock_ticker} for verification.")
            return

        # Fetch the last 5 price records for this stock
        price_records = db.query(StockPrice)\
                          .filter(StockPrice.stock_id == stock.id)\
                          .order_by(StockPrice.date.desc())\
                          .limit(5)\
                          .all()

        if not price_records:
            print(f"No price data found for {stock_ticker}.")
            return

        print(f"--- Verification for {stock_ticker} ---")
        # Reverse the list to print in chronological order
        for p in reversed(price_records):
            sma_50_val = f"{p.sma_50:.2f}" if p.sma_50 is not None else "NULL"
            sma_200_val = f"{p.sma_200:.2f}" if p.sma_200 is not None else "NULL"
            rsi_14_val = f"{p.rsi_14:.2f}" if p.rsi_14 is not None else "NULL"

            print(
                f"Date: {p.date} | "
                f"Adj Close: {p.adj_close_price:.2f} | "
                f"SMA 50: {sma_50_val} | "
                f"SMA 200: {sma_200_val} | "
                f"RSI 14: {rsi_14_val}"
            )

    except Exception as e:
        # This will catch errors if, for example, the columns don't exist
        print(f"An error occurred during verification: {e}")

    finally:
        db.close()
        print("--- Verification complete ---")

if __name__ == "__main__":
    verify_data()
