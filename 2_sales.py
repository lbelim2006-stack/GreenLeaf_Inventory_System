import streamlit as st
import pandas as pd
from datetime import datetime
from utils.database import get_connection

st.title("Sales & Billing")
st.subheader("GreenLeaf Grocery Store")
st.divider()
st.header("New Sale")

conn = get_connection()

try:
    # Add customer columns if they do not exist
    sales_columns = [
        row[1] for row in conn.execute("PRAGMA table_info(sales)").fetchall()
    ]

    if "customer_name" not in sales_columns:
        conn.execute("ALTER TABLE sales ADD COLUMN customer_name TEXT")

    if "customer_phone" not in sales_columns:
        conn.execute("ALTER TABLE sales ADD COLUMN customer_phone TEXT")

    conn.commit()

    products = pd.read_sql_query(
        """
        SELECT product_id, name, unit_price, stock_qty
        FROM products
        ORDER BY name
        """,
        conn
    )

    if products.empty:
        st.warning("No products available. Please add products first.")
    else:
        # Use product IDs internally so products with similar names remain distinct.
        product_ids = products["product_id"].astype(int).tolist()
        product_lookup = {
            int(row["product_id"]): row
            for _, row in products.iterrows()
        }

        selected_ids = st.multiselect(
            "Select Products",
            options=product_ids,
            format_func=lambda product_id: product_lookup[product_id]["name"],
            help="You can select more than one product for the same sale."
        )

        cart = []
        grand_total = 0.0

        if selected_ids:
            st.subheader("Selected Products")
            for product_id in selected_ids:
                product = product_lookup[product_id]
                st.markdown(f"**{product['name']}**")
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"Unit Price: ₹{float(product['unit_price']):.2f}")
                with col2:
                    st.write(f"Available Stock: {int(product['stock_qty'])}")

                quantity = st.number_input(
                    f"Quantity - {product['name']}",
                    min_value=1,
                    value=1,
                    step=1,
                    key=f"sale_quantity_{product_id}"
                )

                unit_price = float(product["unit_price"])
                subtotal = unit_price * int(quantity)
                grand_total += subtotal
                cart.append({
                    "product_id": product_id,
                    "name": product["name"],
                    "unit_price": unit_price,
                    "stock_qty": int(product["stock_qty"]),
                    "quantity": int(quantity),
                    "subtotal": subtotal
                })

            cart_df = pd.DataFrame([
                {
                    "Product": item["name"],
                    "Quantity": item["quantity"],
                    "Unit Price (₹)": item["unit_price"],
                    "Subtotal (₹)": item["subtotal"]
                }
                for item in cart
            ])
            st.dataframe(cart_df, use_container_width=True, hide_index=True)
            st.metric("Grand Total", f"₹{grand_total:,.2f}")
        else:
            st.info("Select one or more products to add them to this sale.")

        st.divider()
        st.subheader("Customer Details")
        customer_name = st.text_input("Customer Name")
        customer_phone = st.text_input("Customer Phone Number")

        if st.button("Confirm Sale", type="primary", disabled=not selected_ids):
            # Check all quantities before saving anything.
            stock_errors = [
                f"{item['name']}: requested {item['quantity']}, available {item['stock_qty']}"
                for item in cart
                if item["quantity"] > item["stock_qty"]
            ]

            if stock_errors:
                st.error("Not enough stock for the following product(s):\n\n" + "\n".join(stock_errors))
            else:
                cursor = conn.cursor()
                try:
                    now = datetime.now()
                    cursor.execute("""
                        INSERT INTO sales
                        (sale_date, sale_time, user_id, total_amount,
                         customer_name, customer_phone)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        now.strftime("%Y-%m-%d"),
                        now.strftime("%H:%M:%S"),
                        st.session_state.get("user", {}).get("user_id"),
                        grand_total,
                        customer_name,
                        customer_phone
                    ))

                    sale_id = cursor.lastrowid

                    for item in cart:
                        cursor.execute("""
                            INSERT INTO sale_items
                            (sale_id, product_id, quantity, price)
                            VALUES (?, ?, ?, ?)
                        """, (
                            sale_id,
                            item["product_id"],
                            item["quantity"],
                            item["unit_price"]
                        ))

                        cursor.execute("""
                            UPDATE products
                            SET stock_qty = stock_qty - ?
                            WHERE product_id = ?
                        """, (
                            item["quantity"],
                            item["product_id"]
                        ))

                    conn.commit()
                    st.success(f"Sale #{sale_id} completed successfully! All selected products were saved in one sale.")
                    st.rerun()
                except Exception as error:
                    conn.rollback()
                    st.error(f"Sale could not be completed. No changes were saved. Error: {error}")
finally:
    conn.close()
