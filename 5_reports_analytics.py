
import streamlit as st
import pandas as pd
from utils.database import get_connection

st.title("📊 Reports & Analytics")
st.subheader("GreenLeaf Grocery Store")

st.divider()

conn = get_connection()

sales = pd.read_sql_query("""
    SELECT
        sale_id,
        sale_date,
        total_amount
    FROM sales
    ORDER BY sale_date DESC
""", conn)

conn.close()


if sales.empty:
    st.warning("No sales records available yet.")

else:
    st.success("Sales data loaded successfully!")

    total_sales = len(sales)
    total_revenue = sales["total_amount"].sum()
    average_sale = sales["total_amount"].mean()

    st.subheader("Sales Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Sales", total_sales)

    col2.metric(
        "Total Revenue",
        f"₹{total_revenue:,.2f}"
    )

    col3.metric(
        "Average Sale",
        f"₹{average_sale:,.2f}"
    )

    st.divider()


    # Convert sale date
    sales["sale_date"] = pd.to_datetime(
        sales["sale_date"],
        errors="coerce"
    )

    # Daily Sales Analytics
    st.subheader("📈 Daily Sales Analytics")

    daily_sales = (
        sales.dropna(subset=["sale_date"])
        .groupby(
            sales.dropna(subset=["sale_date"])["sale_date"].dt.strftime("%Y-%m-%d")
        )["total_amount"]
        .sum()
    )

    st.line_chart(daily_sales)

    st.divider()

    # Monthly Sales Analytics
    st.subheader("📊 Monthly Sales Analytics")

    monthly_data = sales.dropna(subset=["sale_date"]).copy()

    monthly_data["month"] = (
        monthly_data["sale_date"].dt.strftime("%Y-%m")
    )

    monthly_sales = (
        monthly_data.groupby("month")["total_amount"].sum()
    )

    st.bar_chart(monthly_sales)

    st.divider()


    st.divider()

    st.subheader("🏆 Best Selling Products")

    conn = get_connection()

    best_products = pd.read_sql_query("""
        SELECT
            p.name AS Product,
            SUM(si.quantity) AS Total_Quantity_Sold,
            SUM(si.quantity * si.price) AS Total_Revenue
        FROM sale_items si
        JOIN products p
            ON si.product_id = p.product_id
        GROUP BY p.product_id, p.name
        ORDER BY Total_Quantity_Sold DESC
        LIMIT 10
    """, conn)

    conn.close()

    if not best_products.empty:
        st.dataframe(
            best_products,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No product sales available.")

    st.subheader("All Sales Records")

    st.dataframe(
        sales,
        use_container_width=True,
        hide_index=True
    )
    st.divider()

    st.subheader("📥 Download Sales Report")

    csv = sales.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Sales Report (CSV)",
        data=csv,
        file_name="GreenLeaf_Sales_Report.csv",
        mime="text/csv"
    )