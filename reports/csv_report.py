import os
import pandas as pd
from database.database import get_connection


def create_csv_report():

    conn = get_connection()

    query = "SELECT * FROM invoices"

    df = pd.read_sql_query(query, conn)

    conn.close()

    os.makedirs("exports", exist_ok=True)

    file_path = "exports/invoice_report.csv"

    df.to_csv(file_path, index=False)

    return file_path