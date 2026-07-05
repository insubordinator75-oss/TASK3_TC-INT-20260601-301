import sqlite3
import os

DB_PATH = "invoices.db"

def get_connection():
    """Get database connection with proper settings"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"Database connection error: {e}")
        raise

def create_table():
    """Create invoices table if it doesn't exist"""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT UNIQUE,
                vendor_name TEXT,
                customer_name TEXT,
                invoice_date TEXT,
                due_date TEXT,
                tax_amount REAL DEFAULT 0,
                total_amount REAL DEFAULT 0,
                currency TEXT DEFAULT 'USD',
                payment_status TEXT DEFAULT 'Pending',
                processing_date TEXT,
                validation_status TEXT DEFAULT 'Valid',
                file_path TEXT
            )
        """)
        conn.commit()
        print("Database table created successfully.")
    except sqlite3.Error as e:
        print(f"Error creating table: {e}")
    finally:
        conn.close()