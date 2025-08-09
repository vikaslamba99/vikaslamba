import sys
import os

# Add the parent directory of 'backend' to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import engine, Base
from backend.models import Stock, StockPrice

def test_connection():
    try:
        # This will try to connect to the database.
        connection = engine.connect()
        print("Database connection successful!")
        connection.close()
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False

def create_tables():
    try:
        print("Creating tables...")
        Base.metadata.create_all(bind=engine)
        print("Tables created successfully (if they didn't exist).")
    except Exception as e:
        print(f"Could not create tables: {e}")

if __name__ == "__main__":
    if test_connection():
        create_tables()
