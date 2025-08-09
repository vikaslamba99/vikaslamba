import sys
import os

# Add the parent directory to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import engine, Base
from backend.models import Stock, StockPrice # Import models to ensure they are registered with Base

def clear_all_data():
    """
    Drops all tables from the database and recreates them, effectively clearing all data.
    """
    print("--- WARNING: This will delete all data in the stocks and stock_prices tables. ---")
    # Taking a 5 second pause to allow for cancellation if run accidentally.
    # import time
    # time.sleep(5)

    try:
        print("Dropping all tables...")
        Base.metadata.drop_all(bind=engine)
        print("Tables dropped successfully.")

        print("Recreating all tables...")
        Base.metadata.create_all(bind=engine)
        print("Tables recreated successfully.")

        print("Database has been cleared.")

    except Exception as e:
        print(f"An error occurred while clearing the database: {e}")

if __name__ == "__main__":
    clear_all_data()
