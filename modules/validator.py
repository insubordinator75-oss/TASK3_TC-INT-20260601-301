class InvoiceValidator:
    
    @staticmethod
    def validate(invoice_data):
        """Validate invoice data with flexible rules"""
        errors = []
        
        # Required fields (but we'll be more lenient)
        required_fields = ['vendor_name', 'customer_name', 'invoice_date', 'total_amount']
        
        # Check for required fields with more flexibility
        for field in required_fields:
            value = invoice_data.get(field)
            if not value or value in ['None', 'null', '', ' ']:
                # Check if we can find it in the raw text
                raw_text = invoice_data.get('raw_text', '')
                if raw_text:
                    # Try to find it one more time
                    found = InvoiceValidator._find_missing_field(raw_text, field)
                    if found:
                        invoice_data[field] = found
                        continue
                errors.append(f"{field} is missing.")
        
        # Validate date format
        invoice_date = invoice_data.get('invoice_date')
        if invoice_date and invoice_date != 'None':
            if not InvoiceValidator._is_valid_date(invoice_date):
                errors.append("Invalid invoice date format.")
        elif not invoice_date or invoice_date in ['None', 'null', '']:
            # Try to find date in text
            raw_text = invoice_data.get('raw_text', '')
            if raw_text:
                date_found = InvoiceValidator._find_date(raw_text)
                if date_found:
                    invoice_data['invoice_date'] = date_found
        
        # Validate total amount
        total_amount = invoice_data.get('total_amount')
        if total_amount and total_amount != 'None':
            try:
                float(total_amount)
            except (ValueError, TypeError):
                errors.append("Invalid total amount format.")
        elif not total_amount or total_amount in ['None', 'null', '']:
            # Try to find total in text
            raw_text = invoice_data.get('raw_text', '')
            if raw_text:
                total_found = InvoiceValidator._find_total(raw_text)
                if total_found:
                    invoice_data['total_amount'] = total_found
        
        return errors
    
    @staticmethod
    def _is_valid_date(date_str):
        """Check if date string is valid"""
        try:
            from datetime import datetime
            # Try common date formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y-%m-%d', '%b %d, %Y']:
                try:
                    datetime.strptime(date_str, fmt)
                    return True
                except:
                    continue
            return False
        except:
            return False
    
    @staticmethod
    def _find_missing_field(text, field):
        """Try to find missing field in text"""
        import re
        patterns = {
            'vendor_name': [r'Vendor[:#]\s*(.+)', r'Supplier[:#]\s*(.+)', r'From[:#]\s*(.+)'],
            'customer_name': [r'Customer[:#]\s*(.+)', r'Client[:#]\s*(.+)', r'Bill To[:#]\s*(.+)'],
            'invoice_date': [r'Date[:#]\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', r'Invoice Date[:#]\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'],
            'total_amount': [r'Total[:#]\s*[\$]?\s*([\d,]+\.?\d*)', r'Grand Total[:#]\s*[\$]?\s*([\d,]+\.?\d*)']
        }
        
        if field in patterns:
            for pattern in patterns[field]:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    return match.group(1).strip()
        return None
    
    @staticmethod
    def _find_date(text):
        """Find date in text"""
        import re
        date_patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{4}-\d{2}-\d{2})',
            r'([A-Za-z]+\s+\d{1,2},\s+\d{4})'
        ]
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return None
    
    @staticmethod
    def _find_total(text):
        """Find total amount in text"""
        import re
        patterns = [
            r'Total[:#]\s*[\$]?\s*([\d,]+\.?\d*)',
            r'Grand Total[:#]\s*[\$]?\s*([\d,]+\.?\d*)',
            r'Amount Due[:#]\s*[\$]?\s*([\d,]+\.?\d*)'
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1).replace(',', ''))
                except:
                    continue
        return None