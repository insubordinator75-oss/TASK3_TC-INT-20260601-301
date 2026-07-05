import pdfplumber
import re
from datetime import datetime



class InvoiceExtractor:

    def extract_data(self, pdf_path):

        data = {
            "invoice_number": "",
            "vendor_name": "",
            "customer_name": "",
            "invoice_date": "",
            "due_date": "",
            "tax_amount": 0.0,
            "total_amount": 0.0,
            "currency": "USD",
            "payment_status": "Pending",
            "validation_status": "Valid"
        }

        text = ""

        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()

                if page_text:
                    text += page_text + "\n"

        # DEBUG: Print raw extracted text with special characters visible
        print("\n========== PDF TEXT ==========")
        print(repr(text))
        print("==============================\n")

        print("\n========== EXTRACTED TEXT ==========\n")
        print(text)
        print("\n====================================\n")

        lines = [line.strip() for line in text.split("\n") if line.strip()]

        # ---------------------------------------------------
        # Vendor Name
        # ---------------------------------------------------

        if lines:

            ignore = [
                "invoice",
                "tax invoice",
                "bill",
                "receipt"
            ]

            for line in lines:

                if line.lower() not in ignore \
                        and "invoice number" not in line.lower():

                    data["vendor_name"] = line
                    break

        # ---------------------------------------------------
        # Generic Field Extractor
        # ---------------------------------------------------

        def find_value(labels):

            for label in labels:

                pattern = rf"{label}\s*:?\s*(.+)"

                match = re.search(
                    pattern,
                    text,
                    re.IGNORECASE
                )

                if match:
                    return match.group(1).strip()

            return ""

        # ---------------------------------------------------
        # Invoice Number
        # ---------------------------------------------------

        data["invoice_number"] = find_value([
            "Invoice Number",
            "Invoice No",
            "Invoice #",
            "Invoice"
        ])

        # ---------------------------------------------------
        # Customer
        # ---------------------------------------------------

        data["customer_name"] = find_value([
            "Customer",
            "Bill To",
            "Billed To",
            "Client",
            "To"
        ])

        # ---------------------------------------------------
        # Invoice Date
        # ---------------------------------------------------

        raw_date = find_value([
            "Invoice Date",
            "Date"
        ])

        if raw_date:

            formats = [
                "%d/%m/%Y",
                "%m/%d/%Y",
                "%Y-%m-%d",
                "%b %d, %Y",
                "%B %d, %Y"
            ]

            for fmt in formats:

                try:

                    dt = datetime.strptime(raw_date, fmt)

                    data["invoice_date"] = dt.strftime("%d/%m/%Y")

                    break

                except:
                    pass

            if not data["invoice_date"]:
                data["invoice_date"] = raw_date

        # ---------------------------------------------------
        # Due Date
        # ---------------------------------------------------

        raw_due = find_value([
            "Due Date",
            "Payment Due"
        ])

        if raw_due:

            formats = [
                "%d/%m/%Y",
                "%m/%d/%Y",
                "%Y-%m-%d",
                "%b %d, %Y",
                "%B %d, %Y"
            ]

            for fmt in formats:

                try:

                    dt = datetime.strptime(raw_due, fmt)

                    data["due_date"] = dt.strftime("%d/%m/%Y")

                    break

                except:
                    pass

            if not data["due_date"]:
                data["due_date"] = raw_due

        # ---------------------------------------------------
        # Tax
        # ---------------------------------------------------

        tax = find_value([
            "Tax",
            "VAT",
            "Sales Tax"
        ])

        if tax:

            tax = re.sub(r"[^\d.]", "", tax)

            try:
                data["tax_amount"] = float(tax)
            except:
                pass

        # ---------------------------------------------------
        # Total
        # ---------------------------------------------------

        total = find_value([
            "Total Due",
            "Grand Total",
            "Invoice Total",
            "Total"
        ])

        if total:

            total = re.sub(r"[^\d.]", "", total)

            try:
                data["total_amount"] = float(total)
            except:
                pass

        # ---------------------------------------------------
        # Currency
        # ---------------------------------------------------

        if "$" in text:
            data["currency"] = "USD"

        elif "€" in text:
            data["currency"] = "EUR"

        elif "£" in text:
            data["currency"] = "GBP"

        elif "PKR" in text.upper():
            data["currency"] = "PKR"

        print("\n========== EXTRACTED DATA ==========")
        for key, value in data.items():
            print(f"{key}: {value}")
        print("====================================\n")
        
        return data