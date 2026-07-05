from database.database import get_connection


class InvoiceSearch:

    @staticmethod
    def search_by_invoice(invoice_number):

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM invoices WHERE invoice_number=?",
            (invoice_number,)
        )

        result = cursor.fetchone()

        conn.close()

        return result

    @staticmethod
    def search_by_vendor(vendor):

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM invoices WHERE vendor_name LIKE ?",
            ('%' + vendor + '%',)
        )

        result = cursor.fetchall()

        conn.close()

        return result

    @staticmethod
    def search_by_payment(status):

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM invoices WHERE payment_status=?",
            (status,)
        )

        result = cursor.fetchall()

        conn.close()

        return result