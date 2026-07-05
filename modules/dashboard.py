from database.database import get_connection
import pandas as pd
import sqlite3


class Dashboard:

    @staticmethod
    def statistics():
        try:
            conn = get_connection()
            
            # Use try-finally to ensure connection is always closed
            try:
                total_invoices = pd.read_sql(
                    "SELECT COUNT(*) AS count FROM invoices", conn
                )["count"].iloc[0] if not pd.read_sql("SELECT COUNT(*) AS count FROM invoices", conn).empty else 0

                total_vendors = pd.read_sql(
                    "SELECT COUNT(DISTINCT vendor_name) AS count FROM invoices", conn
                )["count"].iloc[0] if not pd.read_sql("SELECT COUNT(DISTINCT vendor_name) AS count FROM invoices", conn).empty else 0

                total_amount = pd.read_sql(
                    "SELECT SUM(total_amount) AS total FROM invoices", conn
                )["total"].iloc[0] if not pd.read_sql("SELECT SUM(total_amount) AS total FROM invoices", conn).empty else 0

                pending = pd.read_sql(
                    "SELECT COUNT(*) AS count FROM invoices WHERE payment_status='Pending'",
                    conn
                )["count"].iloc[0] if not pd.read_sql("SELECT COUNT(*) AS count FROM invoices WHERE payment_status='Pending'", conn).empty else 0

                errors = pd.read_sql(
                    "SELECT COUNT(*) AS count FROM invoices WHERE validation_status='Invalid'",
                    conn
                )["count"].iloc[0] if not pd.read_sql("SELECT COUNT(*) AS count FROM invoices WHERE validation_status='Invalid'", conn).empty else 0

            finally:
                conn.close()

            if pd.isna(total_amount) or total_amount is None:
                total_amount = 0

            return {
                "total_invoices": total_invoices,
                "total_vendors": total_vendors,
                "total_amount": total_amount,
                "pending": pending,
                "errors": errors
            }
        except Exception as e:
            print(f"Error in statistics: {e}")
            return {
                "total_invoices": 0,
                "total_vendors": 0,
                "total_amount": 0,
                "pending": 0,
                "errors": 0
            }

    @staticmethod
    def vendor_report():
        try:
            conn = get_connection()
            try:
                df = pd.read_sql("""
                    SELECT vendor_name,
                           COUNT(*) AS invoices
                    FROM invoices
                    GROUP BY vendor_name
                    ORDER BY invoices DESC
                """, conn)
            finally:
                conn.close()
            return df
        except Exception as e:
            print(f"Error in vendor_report: {e}")
            return pd.DataFrame(columns=['vendor_name', 'invoices'])

    @staticmethod
    def payment_report():
        try:
            conn = get_connection()
            try:
                df = pd.read_sql("""
                    SELECT payment_status,
                           COUNT(*) AS total
                    FROM invoices
                    GROUP BY payment_status
                """, conn)
            finally:
                conn.close()
            return df
        except Exception as e:
            print(f"Error in payment_report: {e}")
            return pd.DataFrame(columns=['payment_status', 'total'])

    @staticmethod
    def monthly_report():
        try:
            conn = get_connection()
            try:
                # Using SQLite date functions for proper month extraction
                df = pd.read_sql("""
                    SELECT 
                        strftime('%Y-%m', invoice_date) AS month,
                        SUM(total_amount) AS amount,
                        COUNT(*) AS invoice_count
                    FROM invoices
                    WHERE invoice_date IS NOT NULL AND invoice_date != ''
                    GROUP BY month
                    ORDER BY month
                """, conn)
            finally:
                conn.close()
            
            # Ensure proper data types
            if not df.empty:
                df['month'] = pd.to_datetime(df['month']).dt.strftime('%Y-%m')
                df['amount'] = df['amount'].fillna(0)
            
            return df
        except Exception as e:
            print(f"Error in monthly_report: {e}")
            return pd.DataFrame(columns=['month', 'amount'])