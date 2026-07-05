import os
from datetime import datetime

import pandas as pd
import streamlit as st
import plotly.express as px

from reports.excel_report import create_excel_report
from reports.csv_report import create_csv_report
from modules.search import InvoiceSearch
from database.database import create_table, get_connection
from modules.dashboard import Dashboard
from modules.extractor import InvoiceExtractor
from modules.invoice_manager import InvoiceManager
from modules.logger import log_error, log_info
from modules.validator import InvoiceValidator


# -----------------------------
# Configuration
# -----------------------------
st.set_page_config(
    page_title="Smart Invoice Processing System",
    page_icon="📄",
    layout="wide"
)

# Initialize database and directories
create_table()
os.makedirs("uploads", exist_ok=True)

# Initialize extractor
extractor = InvoiceExtractor()

# -----------------------------
# UI Components
# -----------------------------
st.title("📄 Smart Invoice Processing System")
st.markdown("---")

# Sidebar Navigation
menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Upload Invoice",
        "View Invoices",
        "Search",
        "Manage Invoices",
        "Export Reports"
    ]
)


# -----------------------------
# Helper Functions
# -----------------------------
def convert_sqlite_rows_to_dict(rows):
    """Convert sqlite3.Row objects to dictionaries."""
    if not rows:
        return []
    
    # Check if rows are sqlite3.Row objects
    if rows and hasattr(rows[0], 'keys'):
        return [dict(row) for row in rows]
    return rows


def display_invoice_dataframe(invoices, columns):
    """Display invoices in a styled dataframe."""
    if not invoices:
        st.info("📭 No invoices found.")
        return
    
    # Convert sqlite3.Row objects to dictionaries if needed
    invoices = convert_sqlite_rows_to_dict(invoices)
    
    # Create DataFrame
    if invoices and isinstance(invoices[0], dict):
        df = pd.DataFrame(invoices)
        # Select only the columns that exist in the dataframe
        available_columns = [col for col in columns if col in df.columns]
        if available_columns:
            df = df[available_columns]
    else:
        # If it's a list of tuples/lists
        df = pd.DataFrame(invoices)
        # Use all columns but keep the specified ones as headers
        if len(df.columns) > len(columns):
            df.columns = columns + [f"col_{i}" for i in range(len(df.columns) - len(columns))]
        elif len(df.columns) < len(columns):
            df = pd.DataFrame(invoices, columns=columns[:len(df.columns)])
        else:
            df = pd.DataFrame(invoices, columns=columns)
    
    # Apply color coding for payment status if column exists
    if "Payment" in df.columns:
        def color_payment_status(val):
            if val == "Paid":
                return "background-color: #90EE90"
            elif val == "Pending":
                return "background-color: #FFB6C1"
            return ""
        
        # Use map instead of applymap (deprecated in newer pandas)
        styled_df = df.style.map(color_payment_status, subset=["Payment"])
    else:
        styled_df = df
    
    # Configure column display
    column_config = {}
    if "Total" in df.columns:
        column_config["Total"] = st.column_config.NumberColumn(format="$%.2f")
    if "Tax" in df.columns:
        column_config["Tax"] = st.column_config.NumberColumn(format="$%.2f")
    if "Invoice Date" in df.columns:
        column_config["Invoice Date"] = st.column_config.DateColumn(format="YYYY-MM-DD")
    if "Due Date" in df.columns:
        column_config["Due Date"] = st.column_config.DateColumn(format="YYYY-MM-DD")
    
    st.data_editor(
        styled_df,
        use_container_width=True,
        hide_index=True,
        column_config=column_config
    )


def render_dashboard_charts():
    """Render dashboard charts with error handling."""
    left, right = st.columns(2)
    
    # Vendor Chart
    try:
        vendor_df = Dashboard.vendor_report()
        if vendor_df is not None and not vendor_df.empty:
            fig = px.bar(
                vendor_df,
                x="vendor_name",
                y="invoices",
                title="Vendor-wise Invoices",
                color="vendor_name",
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            left.plotly_chart(fig, use_container_width=True)
        else:
            left.info("No vendor data available")
    except Exception as e:
        left.error(f"Error loading vendor chart: {str(e)}")
    
    # Payment Chart
    try:
        payment_df = Dashboard.payment_report()
        if payment_df is not None and not payment_df.empty:
            fig = px.pie(
                payment_df,
                values="total",
                names="payment_status",
                title="Payment Status",
                color_discrete_sequence=px.colors.qualitative.Set3
            )
            right.plotly_chart(fig, use_container_width=True)
        else:
            right.info("No payment data available")
    except Exception as e:
        right.error(f"Error loading payment chart: {str(e)}")
    
    # Monthly Chart
    try:
        monthly_df = Dashboard.monthly_report()
        if monthly_df is not None and not monthly_df.empty:
            fig = px.line(
                monthly_df,
                x="month",
                y="amount",
                markers=True,
                title="Monthly Invoice Amount",
                color_discrete_sequence=["#2E86AB"]
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No monthly data available")
    except Exception as e:
        st.error(f"Error loading monthly chart: {str(e)}")


def process_uploaded_files(uploaded_files):
    """Process uploaded PDF files and extract invoice data."""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for idx, uploaded_file in enumerate(uploaded_files):
        status_text.text(f"Processing: {uploaded_file.name}")
        
        file_path = os.path.join("uploads", uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        try:
            invoice = extractor.extract_data(file_path)
            errors = InvoiceValidator.validate(invoice)
            
            if errors:
                st.error(f"❌ {uploaded_file.name}")
                for error in errors:
                    st.write("•", error)
                log_error(uploaded_file.name)
            else:
                invoice["processing_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                invoice["file_path"] = file_path
                
                success, message = InvoiceManager.add_invoice(invoice)
                
                if success:
                    st.success(f"✅ {uploaded_file.name} processed successfully.")
                    with st.expander("View Invoice Details"):
                        st.json(invoice)
                    log_info(uploaded_file.name)
                else:
                    st.warning(f"⚠️ {message}")
                    
        except Exception as e:
            st.error(f"❌ Error processing {uploaded_file.name}: {str(e)}")
            log_error(str(e))
        
        progress_bar.progress((idx + 1) / len(uploaded_files))
    
    status_text.text("Processing complete!")


# -----------------------------
# Dashboard Page
# -----------------------------
if menu == "Dashboard":
    try:
        stats = Dashboard.statistics()
        
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("📊 Invoices", stats.get("total_invoices", 0))
        col2.metric("🏢 Vendors", stats.get("total_vendors", 0))
        col3.metric("💰 Total Amount", f"${stats.get('total_amount', 0):.2f}")
        col4.metric("⏳ Pending", stats.get("pending", 0))
        col5.metric("❌ Errors", stats.get("errors", 0))
        
        st.markdown("## 📋 Recently Processed Invoices")
        
        recent_invoices = InvoiceManager.get_all_invoices()
        if recent_invoices:
            columns = [
                "ID", "Invoice No", "Vendor", "Customer", 
                "Invoice Date", "Due Date", "Tax", "Total", 
                "Currency", "Payment", "Processed", "Validation"
            ]
            display_invoice_dataframe(recent_invoices[:10], columns)
        else:
            st.info("📭 No invoices processed yet.")
        
        render_dashboard_charts()
        
    except Exception as e:
        st.error(f"Error loading dashboard: {str(e)}")


# -----------------------------
# Upload Invoice Page
# -----------------------------
elif menu == "Upload Invoice":
    st.subheader("📤 Upload PDF Invoice")
    
    uploaded_files = st.file_uploader(
        "Choose PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )
    
    if uploaded_files:
        process_uploaded_files(uploaded_files)


# -----------------------------
# View Invoices Page
# -----------------------------
elif menu == "View Invoices":
    st.subheader("📋 Invoice Records")
    
    invoices = InvoiceManager.get_all_invoices()
    columns = [
        "ID", "Invoice No", "Vendor", "Customer", 
        "Invoice Date", "Due Date", "Tax", "Total", 
        "Currency", "Payment", "Processed", "Validation"
    ]
    
    # Display count for debugging
    if invoices:
        st.caption(f"Showing {len(invoices)} invoice(s)")
    
    display_invoice_dataframe(invoices, columns)


# -----------------------------
# Search Page
# -----------------------------
elif menu == "Search":
    st.subheader("🔍 Search Invoice")
    
    search_option = st.selectbox(
        "Search By",
        ["Invoice Number", "Vendor", "Payment Status"]
    )
    
    if search_option == "Invoice Number":
        invoice_num = st.text_input("Invoice Number")
        if st.button("Search", type="primary") and invoice_num:
            result = InvoiceSearch.search_by_invoice(invoice_num)
            if result:
                # Convert sqlite3.Row to dict if needed
                if hasattr(result, 'keys'):
                    result = dict(result)
                
                columns = [
                    "ID", "Invoice Number", "Vendor", "Customer",
                    "Invoice Date", "Due Date", "Tax", "Total",
                    "Currency", "Payment", "Processed", "Validation"
                ]
                
                if isinstance(result, dict):
                    df = pd.DataFrame([result])
                    # Filter columns that exist
                    available_cols = [col for col in columns if col in df.columns]
                    if available_cols:
                        df = df[available_cols]
                else:
                    df = pd.DataFrame([result], columns=columns[:len(result)])
                st.dataframe(df, use_container_width=True)
            else:
                st.warning("❌ Invoice not found.")
                
    elif search_option == "Vendor":
        vendor = st.text_input("Vendor Name")
        if st.button("Search Vendor", type="primary") and vendor:
            results = InvoiceSearch.search_by_vendor(vendor)
            if results:
                # Convert sqlite3.Row objects to dicts
                if hasattr(results[0], 'keys'):
                    results = [dict(row) for row in results]
                df = pd.DataFrame(results)
                st.dataframe(df, use_container_width=True)
            else:
                st.warning("❌ No invoices found for this vendor.")
                
    else:  # Payment Status
        status = st.selectbox("Payment Status", ["Pending", "Paid"])
        if st.button("Filter", type="primary"):
            results = InvoiceSearch.search_by_payment(status)
            if results:
                # Convert sqlite3.Row objects to dicts
                if hasattr(results[0], 'keys'):
                    results = [dict(row) for row in results]
                df = pd.DataFrame(results)
                st.dataframe(df, use_container_width=True)
            else:
                st.warning(f"❌ No {status} invoices found.")


# -----------------------------
# Manage Invoices Page
# -----------------------------
elif menu == "Manage Invoices":
    st.subheader("⚙️ Manage Invoice")
    
    invoice_number = st.text_input("Invoice Number")
    
    col1, col2 = st.columns(2)
    with col1:
        payment_status = st.selectbox("Payment Status", ["Pending", "Paid"])
    with col2:
        validation_status = st.selectbox("Validation Status", ["Valid", "Invalid"])
    
    if st.button("🔄 Update Invoice", type="primary") and invoice_number:
        if InvoiceManager.update_invoice(invoice_number, payment_status, validation_status):
            st.success("✅ Invoice Updated Successfully")
        else:
            st.error("❌ Unable to update invoice.")
    
    st.divider()
    
    st.subheader("🗑️ Delete Invoice")
    delete_invoice = st.text_input("Invoice Number to Delete")
    
    if st.button("🗑️ Delete Invoice", type="secondary") and delete_invoice:
        if InvoiceManager.delete_invoice(delete_invoice):
            st.success("✅ Invoice Deleted Successfully")
        else:
            st.error("❌ Invoice Not Found")


# -----------------------------
# Export Reports Page
# -----------------------------
elif menu == "Export Reports":
    st.subheader("📊 Export Reports")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📥 Export Excel", type="primary"):
            try:
                with st.spinner("Generating Excel report..."):
                    file_path = create_excel_report()
                    if file_path and os.path.exists(file_path):
                        with open(file_path, "rb") as f:
                            st.download_button(
                                label="⬇️ Download Excel",
                                data=f,
                                file_name="invoice_report.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                    else:
                        st.error("Failed to generate Excel report.")
            except Exception as e:
                st.error(f"Error generating Excel report: {str(e)}")
    
    with col2:
        if st.button("📥 Export CSV", type="primary"):
            try:
                with st.spinner("Generating CSV report..."):
                    file_path = create_csv_report()
                    if file_path and os.path.exists(file_path):
                        with open(file_path, "rb") as f:
                            st.download_button(
                                label="⬇️ Download CSV",
                                data=f,
                                file_name="invoice_report.csv",
                                mime="text/csv"
                            )
                    else:
                        st.error("Failed to generate CSV report.")
            except Exception as e:
                st.error(f"Error generating CSV report: {str(e)}")