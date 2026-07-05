from database.database import get_connection
from modules.logger import log_info, log_error


class InvoiceManager:

    @staticmethod
    def add_invoice(data):
        """
        Insert a new invoice into the database.
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            # Check duplicate invoice number
            cursor.execute(
                "SELECT invoice_number FROM invoices WHERE invoice_number = ?",
                (data["invoice_number"],)
            )

            if cursor.fetchone():
                log_error(f"Duplicate Invoice: {data['invoice_number']}")
                conn.close()
                return False, "Invoice number already exists."

            cursor.execute("""
                INSERT INTO invoices (
                    invoice_number,
                    vendor_name,
                    customer_name,
                    invoice_date,
                    due_date,
                    tax_amount,
                    total_amount,
                    currency,
                    payment_status,
                    processing_date,
                    validation_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data["invoice_number"],
                data["vendor_name"],
                data["customer_name"],
                data["invoice_date"],
                data["due_date"],
                data["tax_amount"],
                data["total_amount"],
                data["currency"],
                data.get("payment_status", "Pending"),
                data.get("processing_date", ""),
                data.get("validation_status", "Valid")
            ))

            conn.commit()
            conn.close()

            log_info(f"Invoice Added: {data['invoice_number']}")

            return True, "Invoice added successfully."

        except Exception as e:
            log_error(str(e))
            return False, str(e)

    @staticmethod
    def get_all_invoices():
        """
        Retrieve all invoices.
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM invoices")

            invoices = cursor.fetchall()

            conn.close()

            return invoices

        except Exception as e:
            log_error(str(e))
            return []

    @staticmethod
    def delete_invoice(invoice_number):
        """
        Delete invoice using invoice number.
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "DELETE FROM invoices WHERE invoice_number=?",
                (invoice_number,)
            )

            conn.commit()

            deleted = cursor.rowcount

            conn.close()

            if deleted:
                log_info(f"Invoice Deleted: {invoice_number}")
                return True

            return False

        except Exception as e:
            log_error(str(e))
            return False

    @staticmethod
    def update_payment_status(invoice_number, status):
        """
        Update payment status.
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE invoices
                SET payment_status=?
                WHERE invoice_number=?
            """, (status, invoice_number))

            conn.commit()
            conn.close()

            log_info(f"Payment Updated: {invoice_number}")

            return True

        except Exception as e:
            log_error(str(e))
            return False

    @staticmethod
    def update_invoice(invoice_number, payment_status, validation_status):
        """
        Update payment status and validation status.
        """
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE invoices
                SET payment_status=?,
                    validation_status=?
                WHERE invoice_number=?
            """, (
                payment_status,
                validation_status,
                invoice_number
            ))

            conn.commit()

            updated = cursor.rowcount

            conn.close()

            if updated:
                log_info(f"Invoice Updated: {invoice_number}")
                return True

            return False

        except Exception as e:
            log_error(str(e))
            return False