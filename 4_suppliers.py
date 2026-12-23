
import streamlit as st
import sqlite3
from pathlib import Path
import pandas as pd

# Database Connection
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "greenleaf.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

st.title("🏪 Supplier Management")
st.subheader("GreenLeaf Grocery Store")

# --------------------------------
# ADD NEW SUPPLIER
# --------------------------------

st.markdown("### ➕ Add New Supplier")

with st.form("add_supplier"):
    name = st.text_input("Supplier Name")
    phone = st.text_input("Phone Number")
    email = st.text_input("Email Address")

    submitted = st.form_submit_button("Add Supplier")

    if submitted:
        if not name.strip():
            st.error("Please enter supplier name.")
        else:
            conn = get_connection()
            conn.execute(
                """INSERT INTO suppliers (name, phone, email)
                   VALUES (?, ?, ?)""",
                (name.strip(), phone.strip(), email.strip())
            )
            conn.commit()
            conn.close()

            st.success("Supplier added successfully!")
            st.rerun()

st.divider()

# --------------------------------
# ALL SUPPLIERS
# --------------------------------

st.markdown("### 📋 All Suppliers")

conn = get_connection()

df = pd.read_sql_query(
    "SELECT * FROM suppliers ORDER BY supplier_id",
    conn
)

conn.close()

st.metric("Total Suppliers", len(df))

if not df.empty:
    st.dataframe(df, use_container_width=True)

st.divider()

# --------------------------------
# EDIT SUPPLIER
# --------------------------------

st.markdown("### ✏️ Edit Supplier")

if not df.empty:

    supplier_options = {
        f"{row['supplier_id']} - {row['name']}": row['supplier_id']
        for _, row in df.iterrows()
    }

    selected_supplier = st.selectbox(
        "Select Supplier to Edit",
        list(supplier_options.keys())
    )

    supplier_id = supplier_options[selected_supplier]

    conn = get_connection()
    supplier = conn.execute(
        "SELECT * FROM suppliers WHERE supplier_id = ?",
        (supplier_id,)
    ).fetchone()
    conn.close()

    with st.form("edit_supplier"):

        edit_name = st.text_input(
            "Supplier Name",
            value=supplier[1] or ""
        )

        edit_phone = st.text_input(
            "Phone Number",
            value=supplier[2] or ""
        )

        edit_email = st.text_input(
            "Email Address",
            value=supplier[3] or ""
        )

        update = st.form_submit_button("Update Supplier")

        if update:
            if not edit_name.strip():
                st.error("Supplier name cannot be empty.")
            else:
                conn = get_connection()

                conn.execute(
                    """UPDATE suppliers
                       SET name = ?, phone = ?, email = ?
                       WHERE supplier_id = ?""",
                    (
                        edit_name.strip(),
                        edit_phone.strip(),
                        edit_email.strip(),
                        supplier_id
                    )
                )

                conn.commit()
                conn.close()

                st.success("Supplier updated successfully!")
                st.rerun()

st.divider()

# --------------------------------
# DELETE SUPPLIER
# --------------------------------

st.markdown("### 🗑️ Delete Supplier")

if not df.empty:

    delete_options = {
        f"{row['supplier_id']} - {row['name']}": row['supplier_id']
        for _, row in df.iterrows()
    }

    selected_delete = st.selectbox(
        "Select Supplier to Delete",
        list(delete_options.keys()),
        key="delete_supplier_select"
    )

    delete_id = delete_options[selected_delete]

    confirm = st.checkbox(
        "I confirm that I want to delete this supplier."
    )

    if st.button("Delete Selected Supplier"):

        if confirm:
            conn = get_connection()

            conn.execute(
                "DELETE FROM suppliers WHERE supplier_id = ?",
                (delete_id,)
            )

            conn.commit()
            conn.close()

            st.success("Supplier deleted successfully!")
            st.rerun()

        else:
            st.warning("Please confirm before deleting.")

else:
    st.info("No suppliers available.")
