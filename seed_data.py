
import sqlite3
import random
import hashlib
import secrets
from pathlib import Path
from datetime import date, datetime, timedelta

# Database path
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "greenleaf.db"

random.seed(42)

# Password hashing
def hash_password(password):
    salt = secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()

    return f"{salt}${password_hash}"


# Grocery product data
products_data = [
    ("Rice 5kg", "Grains", 450),
    ("Wheat Flour 5kg", "Grains", 280),
    ("Basmati Rice 1kg", "Grains", 150),
    ("Sugar 1kg", "Grains", 50),
    ("Salt 1kg", "Grains", 25),
    ("Cooking Oil 1L", "Oils", 140),
    ("Olive Oil 500ml", "Oils", 350),
    ("Sunflower Oil 1L", "Oils", 160),
    ("Milk 1L", "Dairy", 60),
    ("Butter 500g", "Dairy", 250),
    ("Cheese 200g", "Dairy", 180),
    ("Yogurt 500g", "Dairy", 70),
    ("Paneer 200g", "Dairy", 100),
    ("Bread", "Bakery", 40),
    ("Brown Bread", "Bakery", 55),
    ("Biscuits", "Snacks", 30),
    ("Potato Chips", "Snacks", 20),
    ("Chocolate", "Snacks", 50),
    ("Instant Noodles", "Snacks", 25),
    ("Popcorn", "Snacks", 35),
    ("Apple 1kg", "Fruits", 180),
    ("Banana 1kg", "Fruits", 60),
    ("Orange 1kg", "Fruits", 90),
    ("Mango 1kg", "Fruits", 120),
    ("Grapes 1kg", "Fruits", 100),
    ("Potato 1kg", "Vegetables", 35),
    ("Tomato 1kg", "Vegetables", 40),
    ("Onion 1kg", "Vegetables", 45),
    ("Carrot 1kg", "Vegetables", 50),
    ("Spinach", "Vegetables", 30),
    ("Eggs 12pcs", "Dairy", 90),
    ("Chicken 1kg", "Meat", 250),
    ("Fish 1kg", "Meat", 300),
    ("Tea 250g", "Beverages", 120),
    ("Coffee 100g", "Beverages", 180),
    ("Orange Juice 1L", "Beverages", 110),
    ("Mineral Water 1L", "Beverages", 20),
    ("Soft Drink 750ml", "Beverages", 45),
    ("Green Tea", "Beverages", 150),
    ("Honey 500g", "Food Essentials", 220),
    ("Jam 500g", "Food Essentials", 130),
    ("Peanut Butter", "Food Essentials", 190),
    ("Ketchup 500g", "Food Essentials", 90),
    ("Mayonnaise", "Food Essentials", 110),
    ("Detergent 1kg", "Household", 160),
    ("Dishwash Liquid", "Household", 90),
    ("Toilet Cleaner", "Household", 120),
    ("Hand Wash", "Personal Care", 85),
    ("Shampoo 200ml", "Personal Care", 140),
    ("Toothpaste", "Personal Care", 70),
    ("Toothbrush", "Personal Care", 35),
    ("Bath Soap", "Personal Care", 40),
    ("Floor Cleaner", "Household", 130),
    ("Tissue Paper", "Household", 60),
    ("Almonds 250g", "Dry Fruits", 220),
    ("Cashews 250g", "Dry Fruits", 250),
    ("Raisins 250g", "Dry Fruits", 120),
    ("Corn Flakes", "Breakfast", 160),
    ("Oats 500g", "Breakfast", 110),
    ("Cereal 500g", "Breakfast", 180)
]


def generate_dataset():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Clear old sample data if script is run again
        cursor.execute("DELETE FROM sale_items")
        cursor.execute("DELETE FROM sales")
        cursor.execute("DELETE FROM products")
        cursor.execute("DELETE FROM suppliers")
        cursor.execute("DELETE FROM users")

        cursor.execute("DELETE FROM sqlite_sequence")

        # Generate users
        users = [
            ("admin", hash_password("Admin@123"), "admin"),
            ("cashier", hash_password("Cashier@123"), "cashier")
        ]

        cursor.executemany("""
            INSERT INTO users
            (username, password_hash, role)
            VALUES (?, ?, ?)
        """, users)

        user_ids = [
            row[0] for row in cursor.execute(
                "SELECT user_id FROM users"
            ).fetchall()
        ]

        # Generate suppliers
        suppliers = [
            (f"Supplier {i}", f"98765000{i:02d}",
             f"supplier{i}@greenleaf.com")
            for i in range(1, 11)
        ]

        cursor.executemany("""
            INSERT INTO suppliers (name, phone, email)
            VALUES (?, ?, ?)
        """, suppliers)

        # Generate 60 products
        today = date.today()
        product_ids = []
        stock_levels = {}

        for name, category, price in products_data:

            expiry = today + timedelta(
                days=random.randint(-10, 365)
            )

            stock = random.randint(150, 250)
            reorder_level = random.randint(10, 30)

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name,
                category,
                price,
                stock,
                reorder_level,
                expiry.isoformat()
            ))

            product_id = cursor.lastrowid
            product_ids.append(product_id)
            stock_levels[product_id] = stock

        # Generate 600 sales over the last 6 months
        sales_count = 600

        for _ in range(sales_count):

            sale_date = today - timedelta(
                days=random.randint(0, 179)
            )

            sale_time = (
                datetime.min + timedelta(
                    seconds=random.randint(0, 86399)
                )
            ).strftime("%H:%M:%S")

            user_id = random.choice(user_ids)

            cursor.execute("""
                INSERT INTO sales
                (sale_date, sale_time, user_id, total_amount)
                VALUES (?, ?, ?, ?)
            """, (
                sale_date.isoformat(),
                sale_time,
                user_id,
                0
            ))

            sale_id = cursor.lastrowid
            total_amount = 0

            # Multiple products in each sale
            available_products = [
                pid for pid in product_ids
                if stock_levels[pid] > 0
            ]

            selected_products = random.sample(
                available_products,
                k=min(random.randint(1, 3),
                      len(available_products))
            )

            for product_id in selected_products:

                product = cursor.execute("""
                    SELECT unit_price
                    FROM products
                    WHERE product_id = ?
                """, (product_id,)).fetchone()

                price = product[0]

                quantity = random.randint(
                    1,
                    min(3, stock_levels[product_id])
                )

                cursor.execute("""
                    INSERT INTO sale_items
                    (sale_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (
                    sale_id,
                    product_id,
                    quantity,
                    price
                ))

                total_amount += quantity * price
                stock_levels[product_id] -= quantity

            # Update sale total
            cursor.execute("""
                UPDATE sales
                SET total_amount = ?
                WHERE sale_id = ?
            """, (total_amount, sale_id))

        # Update current stock
        for product_id, remaining_stock in stock_levels.items():

            cursor.execute("""
                UPDATE products
                SET stock_qty = ?
                WHERE product_id = ?
            """, (remaining_stock, product_id))

        conn.commit()

        # Verify generated records
        print("\nDATASET GENERATED SUCCESSFULLY!")

        for table in [
            "users",
            "products",
            "suppliers",
            "sales",
            "sale_items"
        ]:
            count = cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count} records")

        print("\nDemo Login Details:")
        print("Admin: admin / Admin@123")
        print("Cashier: cashier / Cashier@123")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    generate_dataset()
