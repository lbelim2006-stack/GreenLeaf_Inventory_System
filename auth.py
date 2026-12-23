
import sqlite3
import hashlib
import hmac
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "greenleaf.db"


def verify_password(password, stored_hash):

    salt, original_hash = stored_hash.split("$")

    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()

    return hmac.compare_digest(new_hash, original_hash)


def login_user(username, password):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT user_id, username, password_hash, role
        FROM users
        WHERE username = ?
    """, (username,))

    user = cursor.fetchone()
    conn.close()

    if user is None:
        return None

    user_id, username, stored_hash, role = user

    if verify_password(password, stored_hash):

        return {
            "user_id": user_id,
            "username": username,
            "role": role
        }

    return None


if __name__ == "__main__":

    print("GREENLEAF LOGIN TEST")

    username = input("Enter username: ")
    password = input("Enter password: ")

    user = login_user(username, password)

    if user:
        print("\nLogin Successful!")
        print("Welcome:", user["username"])
        print("Role:", user["role"])

    else:
        print("\nInvalid username or password!")
