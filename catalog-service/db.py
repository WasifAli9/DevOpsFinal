import os
import time
import psycopg2
from psycopg2.extras import RealDictCursor


SEED_PRODUCTS = [
    ("Notebook", "A4 ruled notebook for class notes", 250, 40),
    ("Blue Pen", "Smooth ball pen", 50, 100),
    ("USB Drive", "32GB USB flash drive", 1200, 25),
    ("Lab Manual", "DevOps lab manual printout", 400, 30),
    ("Water Bottle", "CampusMart steel bottle", 800, 20),
]


def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "campusmart"),
        user=os.getenv("DB_USER", "campus"),
        password=os.getenv("DB_PASSWORD", "campus123"),
        cursor_factory=RealDictCursor,
    )


def wait_for_db(retries=30, delay=2):
    last_error = None
    for _ in range(retries):
        try:
            conn = get_conn()
            conn.close()
            return
        except Exception as exc:
            last_error = exc
            time.sleep(delay)
    raise RuntimeError(f"Database is not ready: {last_error}")


def init_db():
    wait_for_db()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            id SERIAL PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            description TEXT NOT NULL,
            price INTEGER NOT NULL,
            stock INTEGER NOT NULL
        )
        """
    )
    conn.commit()
    cur.execute("SELECT COUNT(*) AS total FROM products")
    if cur.fetchone()["total"] == 0:
        for item in SEED_PRODUCTS:
            cur.execute(
                """
                INSERT INTO products (name, description, price, stock)
                VALUES (%s, %s, %s, %s)
                """,
                item,
            )
        conn.commit()
    cur.close()
    conn.close()


def list_products():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name, description, price, stock FROM products ORDER BY id")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def get_product(product_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, description, price, stock FROM products WHERE id = %s",
        (product_id,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def change_stock(product_id, quantity):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT stock FROM products WHERE id = %s FOR UPDATE", (product_id,))
    row = cur.fetchone()
    if row is None:
        conn.rollback()
        cur.close()
        conn.close()
        return None, "product not found"
    new_stock = row["stock"] - quantity
    if new_stock < 0:
        conn.rollback()
        cur.close()
        conn.close()
        return None, "not enough stock"
    cur.execute(
        "UPDATE products SET stock = %s WHERE id = %s RETURNING id, name, price, stock",
        (new_stock, product_id),
    )
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return updated, None
