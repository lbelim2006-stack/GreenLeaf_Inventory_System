
import streamlit as st
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

# Database connection
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "greenleaf.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def get_products():
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM products ORDER BY product_id",
        conn
    )
    conn.close()
    return df


# Page configuration
st.set_page_config(
    page_title="Product Management",
    page_icon="🛒",
    layout="wide"
)

st.title("🛒 Product Management")
st.write("Manage grocery products and inventory.")

# Admin access check (login integration will be added in app.py)
user = st.session_state.get("user")

if not user or user.get("role") != "admin":
    st.warning("Please login through the main application as Admin.")
    st.stop()


# Load products
df = get_products()

# Summary cards
today = date.today()
low_stock_count = len(
    df[df["stock_qty"] <= df["reorder_level"]]
)

if df.empty:
    expiry_count = 0
else:
    expiry_dates = pd.to_datetime(
        df["expiry_date"], errors="coerce"
    )
    expiry_count = int(
        (
            (expiry_dates.dt.date >= today) &
            (expiry_dates.dt.date <= today + timedelta(days=7))
        ).sum()
    )

c1, c2, c3 = st.columns(3)

c1.metric("Total Products", len(df))
c2.metric("Low Stock Products", low_stock_count)
c3.metric("Expiring in 7 Days", expiry_count)

st.divider()

# Inventory alerts
st.subheader("⚠️ Inventory Alerts")

low_stock = df[
    df["stock_qty"] <= df["reorder_level"]
]

if not low_stock.empty:
    st.warning("Some products have reached their reorder level.")
    st.dataframe(low_stock, use_container_width=True)
else:
    st.success("No low-stock alerts.")

expiry_dates = pd.to_datetime(
    df["expiry_date"], errors="coerce"
)

near_expiry = df[
    (expiry_dates.dt.date >= today) &
    (expiry_dates.dt.date <= today + timedelta(days=7))
] if not df.empty else df

expired = df[
    expiry_dates.dt.date < today
] if not df.empty else df

if not near_expiry.empty:
    st.warning("Products expiring within the next 7 days:")
    st.dataframe(near_expiry, use_container_width=True)

if not expired.empty:
    st.error("Expired products found:")
    st.dataframe(expired, use_container_width=True)

st.divider()

# Add Product
st.subheader("➕ Add New Product")

with st.form("add_product_form"):

    name = st.text_input("Product Name")
    category = st.text_input("Category")

    col1, col2 = st.columns(2)

    with col1:
        price = st.number_input(
            "Unit Price",
            min_value=0.01,
            value=10.0
        )

        stock = st.number_input(
            "Stock Quantity",
            min_value=0,
            step=1
        )

    with col2:
        reorder = st.number_input(
            "Reorder Level",
            min_value=0,
            step=1
        )

        expiry = st.date_input(
            "Expiry Date",
            value=None,
            min_value=date(2000, 1, 1)
        )

    add_button = st.form_submit_button("Add Product")

    if add_button:

        if not name.strip() or not category.strip():
            st.error("Product name and category are required.")

        else:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name.strip(),
                category.strip(),
                price,
                stock,
                reorder,
                expiry.isoformat() if expiry else None
            ))

            conn.commit()
            conn.close()

            st.success("Product added successfully!")
            st.rerun()


st.divider()

# Search and Filter
st.subheader("🔍 Search Products")

search = st.text_input("Search by product name")

categories = ["All"] + sorted(
    df["category"].dropna().unique().tolist()
)

selected_category = st.selectbox(
    "Filter by Category",
    categories
)

filtered_df = df.copy()

if search:
    filtered_df = filtered_df[
        filtered_df["name"].str.contains(
            search, case=False, na=False
        )
    ]

if selected_category != "All":
    filtered_df = filtered_df[
        filtered_df["category"] == selected_category
    ]

st.dataframe(
    filtered_df,
    use_container_width=True,
    hide_index=True
)

st.divider()

# Edit Product
st.subheader("✏️ Edit Product")

if not df.empty:

    product_options = {
        f"{row['product_id']} - {row['name']}": row["product_id"]
        for _, row in df.iterrows()
    }

    selected_product = st.selectbox(
        "Select Product to Edit",
        list(product_options.keys())
    )

    product_id = product_options[selected_product]

    selected_row = df[
        df["product_id"] == product_id
    ].iloc[0]

    current_expiry = pd.to_datetime(
        selected_row["expiry_date"], errors="coerce"
    )

    default_expiry = (
        current_expiry.date()
        if pd.notna(current_expiry)
        else None
    )

    with st.form("edit_product_form"):

        edit_name = st.text_input(
            "Product Name",
            value=selected_row["name"]
        )

        edit_category = st.text_input(
            "Category",
            value=selected_row["category"]
        )

        col1, col2 = st.columns(2)

        with col1:
            edit_price = st.number_input(
                "Unit Price",
                min_value=0.01,
                value=float(selected_row["unit_price"])
            )

            edit_stock = st.number_input(
                "Stock Quantity",
                min_value=0,
                value=int(selected_row["stock_qty"])
            )

        with col2:
            edit_reorder = st.number_input(
                "Reorder Level",
                min_value=0,
                value=int(selected_row["reorder_level"])
            )

            edit_expiry = st.date_input(
                "Expiry Date",
                value=default_expiry,
                min_value=date(2000, 1, 1)
            )

        update_button = st.form_submit_button(
            "Update Product"
        )

        if update_button:

            if not edit_name.strip() or not edit_category.strip():
                st.error("Name and category cannot be empty.")

            else:
                conn = get_connection()

                conn.execute("""
                    UPDATE products
                    SET name=?, category=?, unit_price=?,
                        stock_qty=?, reorder_level=?, expiry_date=?
                    WHERE product_id=?
                """, (
                    edit_name.strip(),
                    edit_category.strip(),
                    edit_price,
                    edit_stock,
                    edit_reorder,
                    edit_expiry.isoformat() if edit_expiry else None,
                    product_id
                ))

                conn.commit()
                conn.close()

                st.success("Product updated successfully!")
                st.rerun()

    # Delete Product
    st.subheader("🗑️ Delete Product")

    confirm_delete = st.checkbox(
        "I confirm that I want to delete the selected product."
    )

    if st.button(
        "Delete Selected Product",
        disabled=not confirm_delete
    ):

        conn = get_connection()

        try:
            
            conn.execute(
                "DELETE FROM products WHERE product_id=?",
                (product_id,)
            )

            conn.commit()
            st.success("Product deleted successfully!")
            st.rerun()

        except sqlite3.IntegrityError:
            st.error(
                "This product has sales history and cannot be deleted. "
                "Keep the product record for historical reports."
            )

        finally:
            conn.close()

else:
    st.info("No products available yet.")

st.divider()

# CSV Export
st.subheader("📥 Export Products to CSV")

export_df = get_products()

csv_data = export_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Products CSV",
    data=csv_data,
    file_name="greenleaf_products.csv",
    mime="text/csv"
)

# CSV Import
st.subheader("📤 Import Products from CSV")

st.write(
    "CSV columns required: name, category, unit_price, "
    "stock_qty, reorder_level, expiry_date"
)

uploaded_file = st.file_uploader(
    "Upload Products CSV",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        import_df = pd.read_csv(uploaded_file)

        required_columns = [
            "name",
            "category",
            "unit_price",
            "stock_qty",
            "reorder_level",
            "expiry_date"
        ]

        missing = [
            col for col in required_columns
            if col not in import_df.columns
        ]

        if missing:
            st.error(f"Missing columns: {missing}")

        else:
            import_df = import_df[required_columns].copy()

            import_df["unit_price"] = pd.to_numeric(
                import_df["unit_price"], errors="coerce"
            )
            import_df["stock_qty"] = pd.to_numeric(
                import_df["stock_qty"], errors="coerce"
            )
            import_df["reorder_level"] = pd.to_numeric(
                import_df["reorder_level"], errors="coerce"
            )

            valid = (
                import_df["name"].notna() &
                import_df["name"].astype(str).str.strip().ne("") &
                import_df["category"].notna() &
                import_df["category"].astype(str).str.strip().ne("") &
                import_df["unit_price"].notna() &
                (import_df["unit_price"] > 0) &
                import_df["stock_qty"].notna() &
                (import_df["stock_qty"] >= 0) &
                (import_df["stock_qty"] % 1 == 0) &
                import_df["reorder_level"].notna() &
                (import_df["reorder_level"] >= 0) &
                (import_df["reorder_level"] % 1 == 0)
            )

            expiry_values = import_df["expiry_date"].fillna("").astype(str).str.strip()

            parsed_dates = pd.to_datetime(
                expiry_values.replace("", pd.NA),
                errors="coerce"
            )

            valid = valid & (
                expiry_values.eq("") | parsed_dates.notna()
            )

            st.write("CSV Preview:")
            st.dataframe(import_df, use_container_width=True)

            if not valid.all():
                st.error(
                    f"{int((~valid).sum())} invalid rows found. "
                    "Please correct the CSV before importing."
                )

            elif st.button("Import Products"):

                conn = get_connection()

                records = []

                for _, row in import_df.iterrows():

                    expiry_text = str(row["expiry_date"]).strip()

                    expiry_value = (
                        pd.to_datetime(expiry_text).date().isoformat()
                        if expiry_text else None
                    )

                    records.append((
                        str(row["name"]).strip(),
                        str(row["category"]).strip(),
                        float(row["unit_price"]),
                        int(row["stock_qty"]),
                        int(row["reorder_level"]),
                        expiry_value
                    ))

                conn.executemany("""
                    INSERT INTO products
                    (name, category, unit_price, stock_qty,
                     reorder_level, expiry_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, records)

                conn.commit()
                conn.close()

                st.success(
                    f"{len(records)} products imported successfully!"
                )
                st.rerun()

    except Exception as error:
        st.error(f"CSV import error: {error}")
