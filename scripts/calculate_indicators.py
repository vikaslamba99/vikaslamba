import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import and_
import sys
import os
from datetime import date

# Add the parent directory to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import SessionLocal
from backend.models import Stock, StockPrice

def calculate_rsi(data: pd.Series, window: int = 14) -> pd.Series:
    """Calculate the Relative Strength Index (RSI)."""
    delta = data.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.ewm(com=window - 1, min_periods=window).mean()
    avg_loss = loss.ewm(com=window - 1, min_periods=window).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calculate_and_store_indicators_yearly():
    """
    Calculates technical indicators for all stocks, processing year by year
    to keep transactions small and resilient to timeouts.
    """
    db_session: Session = SessionLocal()
    try:
        stocks = db_session.query(Stock).all()
        # Determine the range of years from the data
        min_date, max_date = db_session.query(db_session.func.min(StockPrice.date), db_session.func.max(StockPrice.date)).one()
        years = range(min_date.year, max_date.year + 1)

        for stock in stocks:
            for year in years:
                print(f"--- Checking {stock.ticker} for {year} ---")

                # IDEMPOTENCY: Check if the last day of this year is already calculated
                last_day_of_year = date(year, 12, 31)
                last_record = db_session.query(StockPrice.sma_50).filter(
                    and_(StockPrice.stock_id == stock.id, StockPrice.date <= last_day_of_year)
                ).order_by(StockPrice.date.desc()).first()

                if last_record and last_record.sma_50 is not None:
                    print(f"Indicators for {stock.ticker} in {year} seem complete. Skipping.")
                    continue

                print(f"Processing {stock.ticker} for {year}...")

                # Fetch data for the current year and the previous year for lookback
                start_date = date(year - 1, 1, 1)
                end_date = date(year, 12, 31)

                query = db_session.query(
                    StockPrice.id.label('price_id'),
                    StockPrice.date,
                    StockPrice.adj_close_price
                ).filter(
                    and_(StockPrice.stock_id == stock.id, StockPrice.date.between(start_date, end_date))
                ).order_by(StockPrice.date).statement

                df = pd.read_sql(query, db_session.bind, index_col='date')

                if len(df) < 200:
                    print(f"Not enough data points in period for {stock.ticker}, {year}. Skipping.")
                    continue

                # Calculate indicators
                df['sma_50'] = df['adj_close_price'].rolling(window=50).mean()
                df['sma_200'] = df['adj_close_price'].rolling(window=200).mean()
                df['rsi_14'] = calculate_rsi(df['adj_close_price'], window=14)

                # Filter DataFrame to only include the target year for updates
                df_year = df[df.index.year == year]

                # Prepare data for update
                df_year.dropna(subset=['sma_50', 'sma_200', 'rsi_14'], how='all', inplace=True)
                update_list = [
                    {
                        'id': int(row['price_id']),
                        'sma_50': row['sma_50'] if pd.notna(row['sma_50']) else None,
                        'sma_200': row['sma_200'] if pd.notna(row['sma_200']) else None,
                        'rsi_14': row['rsi_14'] if pd.notna(row['rsi_14']) else None
                    } for _, row in df_year.iterrows()
                ]

                if not update_list:
                    print(f"No indicators to update for {stock.ticker}, {year}.")
                    continue

                # Update in small chunks
                chunk_size = 200
                print(f"Updating {len(update_list)} records for {stock.ticker}, {year}...")
                for i in range(0, len(update_list), chunk_size):
                    chunk = update_list[i:i + chunk_size]
                    db_session.bulk_update_mappings(StockPrice, chunk)
                    db_session.commit()

                print(f"Successfully updated indicators for {stock.ticker}, {year}.")

    except Exception as e:
        print(f"An error occurred: {e}")
        db_session.rollback()
    finally:
        db_session.close()
        print("--- Database session closed ---")

if __name__ == "__main__":
    print("Starting technical indicator calculation process (yearly)...")
    calculate_and_store_indicators_yearly()
    print("Technical indicator calculation process finished.")
