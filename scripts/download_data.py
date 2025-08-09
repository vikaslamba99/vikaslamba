import yfinance as yf
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import func
import sys
import os

# Add the parent directory to the Python path to find the 'backend' module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import SessionLocal, engine
from backend.models import Stock, StockPrice, Base

# List of tickers to download
TICKERS = ['META', 'AAPL', 'AMZN', 'NFLX', 'GOOGL']
START_DATE = '2020-01-01'
END_DATE = '2023-12-31'

def download_and_store_data():
    """
    Downloads historical stock data for a list of tickers and stores it in the database.
    """
    db: Session = SessionLocal()

    try:
        for ticker_symbol in TICKERS:
            print(f"--- Processing ticker: {ticker_symbol} ---")

            # Find the stock in the database or create it if it doesn't exist.
            stock = db.query(Stock).filter(Stock.ticker == ticker_symbol).first()
            if not stock:
                print(f"Ticker {ticker_symbol} not found in the database. Adding it...")
                try:
                    company_info = yf.Ticker(ticker_symbol).info
                    company_name = company_info.get('longName', ticker_symbol)
                except Exception as e:
                    print(f"Could not fetch company info for {ticker_symbol}. Using ticker as name. Error: {e}")
                    company_name = ticker_symbol

                stock = Stock(ticker=ticker_symbol, company_name=company_name)
                db.add(stock)
                db.commit()
                db.refresh(stock)
                print(f"Added '{company_name}' to the stocks table.")

            # Get the ID of the stock for the foreign key relationship.
            stock_id = stock.id

            # Check the most recent date for this stock in the DB to avoid duplicates.
            last_date_in_db = db.query(func.max(StockPrice.date)).filter(StockPrice.stock_id == stock_id).scalar()

            # Determine the start date for the download
            if last_date_in_db:
                # If we have data, start downloading from the day after the last recorded date.
                start_fetch_date = last_date_in_db + pd.Timedelta(days=1)
            else:
                # If no data exists, start from the beginning.
                start_fetch_date = pd.to_datetime(START_DATE).date()


            if start_fetch_date > pd.to_datetime(END_DATE).date():
                print(f"All data for {ticker_symbol} is already up to date. Skipping download.")
                continue

            print(f"Downloading historical data for {ticker_symbol} from {start_fetch_date.strftime('%Y-%m-%d')} to {END_DATE}...")
            data = yf.download(ticker_symbol, start=start_fetch_date, end=END_DATE, auto_adjust=False)

            if data.empty:
                print(f"No new data downloaded for {ticker_symbol}. Skipping insertion.")
                continue

            print(f"Inserting {len(data)} new price points for {ticker_symbol}...")

            # Bulk insert the new data
            objects_to_insert = []
            for index, row in data.iterrows():
                # Skip rows with NaN values which can occur on non-trading days
                if row.isnull().any():
                    continue
                objects_to_insert.append(
                    StockPrice(
                        stock_id=stock_id,
                        date=index.date(),
                        open_price=float(row['Open']),
                        high_price=float(row['High']),
                        low_price=float(row['Low']),
                        close_price=float(row['Close']),
                        adj_close_price=float(row['Adj Close']),
                        volume=int(row['Volume'])
                    )
                )

            db.bulk_save_objects(objects_to_insert)
            db.commit()
            print(f"Successfully inserted data for {ticker_symbol}.")

    except Exception as e:
        print(f"An error occurred: {e}")
        db.rollback()
    finally:
        db.close()
        print("--- Database session closed ---")

if __name__ == "__main__":
    # Ensures tables exist before trying to insert data.
    # The `create_all` command is safe and will not re-create existing tables.
    print("Ensuring database tables exist...")
    Base.metadata.create_all(bind=engine)

    print("Starting data download process...")
    download_and_store_data()
    print("Data download process finished.")
