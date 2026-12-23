
import streamlit as st
from utils.auth import login_user
import pandas as pd
from utils.database import get_connection

st.set_page_config(
    page_title="GreenLeaf Inventory System",
    page_icon="🛒",
    layout="wide"
)

# Login page
def login_page():

    st.title("🌿 GreenLeaf Grocers")
    st.subheader("Inventory & Sales Management System")

    st.write("Please login to continue.")

    with st.form("login_form"):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        login_button = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if login_button:

            if not username or not password:
                st.error("Please enter username and password.")

            else:
                user = login_user(username, password)

                if user:
                    st.session_state["user"] = user
                    st.success("Login successful!")
                    st.rerun()

                else:
                    st.error("Invalid username or password!")


# Main dashboard
def dashboard():

    user = st.session_state.get("user")

    st.sidebar.title("🌿 GreenLeaf")

    st.sidebar.write(
        f"Welcome, {user['username']}"
    )

    st.sidebar.write(
        f"Role: {user['role'].title()}"
    )

    if st.sidebar.button("Logout"):

        st.session_state.pop("user", None)
        st.rerun()

    st.title("🌿 GreenLeaf Dashboard")

    st.success(
        f"Welcome {user['username']}!"
    )

    if user["role"] == "admin":

        st.subheader("Admin Dashboard")

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM products")
        total_products = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM sales")
        total_sales = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM suppliers")
        total_suppliers = cursor.fetchone()[0]


        # Total Revenue
        cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM sales")
        total_revenue = cursor.fetchone()[0]

        # Low Stock Products
        cursor.execute("""
            SELECT COUNT(*) FROM products
            WHERE stock_qty <= reorder_level
        """)
        low_stock = cursor.fetchone()[0]

        # Recent Sales
        cursor.execute("""
            SELECT sale_id, sale_date, total_amount
            FROM sales
            ORDER BY sale_id DESC
            LIMIT 5
        """)
        recent_sales = cursor.fetchall()


        conn.close()

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Total Products", total_products)
        col2.metric("Total Sales", total_sales)
        col3.metric("Suppliers", total_suppliers)
        col4.metric("Total Revenue", f"₹{total_revenue:,.2f}")
        col5.metric("Low Stock", low_stock)

        # Recent Sales Table
        st.divider()

        st.subheader("🧾 Recent Sales")

        if recent_sales:
            recent_sales_data = [
                {
                    "Sale ID": row[0],
                    "Sale Date": row[1],
                    "Total Amount": f"₹{row[2]:,.2f}"
                }
                for row in recent_sales
            ]

            st.dataframe(
                recent_sales_data,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No recent sales available.")

        # Daily Sales Chart
        st.divider()

        st.subheader("📊 Daily Sales Analytics")

        conn = get_connection()

        daily_sales = pd.read_sql_query("""
            SELECT sale_date, SUM(total_amount) AS revenue
            FROM sales
            GROUP BY sale_date
            ORDER BY sale_date
        """, conn)

        conn.close()

        if not daily_sales.empty:
            st.line_chart(
                daily_sales,
                x="sale_date",
                y="revenue"
            )
            # Monthly Sales Analytics
            st.divider()
            st.subheader("📊 Monthly Sales Analytics")

            conn = get_connection()

            monthly_sales = pd.read_sql_query("""
                SELECT
                    strftime('%Y-%m', sale_date) AS month,
                    SUM(total_amount) AS revenue
                FROM sales
                GROUP BY month
                ORDER BY month
            """, conn)

            conn.close()

            if not monthly_sales.empty:
                st.bar_chart(
                    monthly_sales,
                    x="month",
                    y="revenue"
                )
            else:
                st.info("No monthly sales data available.")
        else:
            st.info("No sales data available.")
        
        st.info(
            "Use Product Management from the sidebar "
            "to manage grocery products."
        )

        if st.button("Open Product Management"):

            st.switch_page("pages/1_Products.py")

    elif user["role"] == "cashier":

        st.subheader("Cashier Dashboard")

        st.info(
            "Welcome to the cashier section. "
            "The billing module will be added next."
        )


# Application routing
if "user" not in st.session_state:

    login_page()

else:

    dashboard()
