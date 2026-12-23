import io
from xml.sax.saxutils import escape

import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from utils.database import get_connection


st.title("📊 Sales History")
st.subheader("GreenLeaf Grocery Store")
st.divider()

# Fetch sales, customer details, and sale items.
conn = get_connection()

sales = pd.read_sql_query(
    """
    SELECT
        sale_id,
        sale_date,
        sale_time,
        total_amount,
        customer_name,
        customer_phone
    FROM sales
    ORDER BY sale_date DESC, sale_time DESC
    """,
    conn,
)

items = pd.read_sql_query(
    """
    SELECT
        si.sale_id,
        p.name AS product_name,
        si.quantity,
        si.price
    FROM sale_items si
    JOIN products p
        ON si.product_id = p.product_id
    """,
    conn,
)

conn.close()


if not sales.empty:
    col1, col2 = st.columns(2)
    col1.metric("Total Sales", len(sales))
    col2.metric(
        "Total Revenue",
        f"₹{sales['total_amount'].sum():,.2f}",
    )

    st.divider()
    st.subheader("All Transactions")

    for sale in sales.itertuples(index=False):
        customer_name = (
            str(sale.customer_name).strip()
            if pd.notna(sale.customer_name) and str(sale.customer_name).strip()
            else "Not provided"
        )
        customer_phone = (
            str(sale.customer_phone).strip()
            if pd.notna(sale.customer_phone) and str(sale.customer_phone).strip()
            else "Not provided"
        )

        with st.expander(
            f"Sale #{sale.sale_id} | "
            f"{sale.sale_date} | "
            f"₹{sale.total_amount:.2f}"
        ):
            st.write("**Sale Date:**", sale.sale_date)
            st.write("**Sale Time:**", sale.sale_time)
            st.write("**Customer Name:**", customer_name)
            st.write("**Customer Phone:**", customer_phone)
            st.write("**Total Amount:**", f"₹{sale.total_amount:.2f}")

            st.write("### Purchased Products")

            sale_details = items[
                items["sale_id"] == sale.sale_id
            ].copy()

            if sale_details.empty:
                st.info("No product details found.")
                continue

            sale_details["Subtotal"] = (
                sale_details["quantity"] * sale_details["price"]
            )

            display_details = sale_details.rename(
                columns={
                    "product_name": "Product",
                    "quantity": "Quantity",
                    "price": "Unit Price",
                }
            )

            st.dataframe(
                display_details[
                    ["Product", "Quantity", "Unit Price", "Subtotal"]
                ],
                use_container_width=True,
                hide_index=True,
            )

            # Build invoice PDF.
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4)
            styles = getSampleStyleSheet()
            elements = [
                Paragraph("GreenLeaf Grocery Store", styles["Title"]),
                Spacer(1, 15),
                Paragraph(
                    f"Invoice Number: {escape(str(sale.sale_id))}",
                    styles["Normal"],
                ),
                Paragraph(
                    f"Sale Date: {escape(str(sale.sale_date))}",
                    styles["Normal"],
                ),
                Paragraph(
                    f"Sale Time: {escape(str(sale.sale_time))}",
                    styles["Normal"],
                ),
                Spacer(1, 10),
                Paragraph("Customer Details", styles["Heading2"]),
                Paragraph(
                    f"Customer Name: {escape(customer_name)}",
                    styles["Normal"],
                ),
                Paragraph(
                    f"Customer Phone: {escape(customer_phone)}",
                    styles["Normal"],
                ),
                Spacer(1, 20),
            ]

            invoice_data = [
                ["Product", "Quantity", "Unit Price", "Subtotal"]
            ]

            for _, item in sale_details.iterrows():
                invoice_data.append(
                    [
                        str(item["product_name"]),
                        str(item["quantity"]),
                        f"Rs. {float(item['price']):.2f}",
                        f"Rs. {float(item['Subtotal']):.2f}",
                    ]
                )

            invoice_table = Table(
                invoice_data,
                colWidths=[190, 75, 105, 105],
                repeatRows=1,
            )
            invoice_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.darkgreen),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                        ("PADDING", (0, 0), (-1, -1), 8),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]
                )
            )

            elements.append(invoice_table)
            elements.append(Spacer(1, 20))
            elements.append(
                Paragraph(
                    f"Total Amount: Rs. {float(sale.total_amount):.2f}",
                    styles["Heading2"],
                )
            )

            doc.build(elements)
            pdf_bytes = buffer.getvalue()

            st.download_button(
                label="Download Invoice PDF",
                data=pdf_bytes,
                file_name=f"Invoice_{sale.sale_id}.pdf",
                mime="application/pdf",
                key=f"invoice_{sale.sale_id}",
            )

else:
    st.info("No sales records available yet.")
