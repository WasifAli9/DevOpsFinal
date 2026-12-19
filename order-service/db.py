import os
import time
import psycopg2
from psycopg2.extras import RealDictCursor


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
        CREATE TABLE IF NOT EXISTS orders (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL,
            total INTEGER NOT NULL,
            status VARCHAR(40) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS order_items (
            id SERIAL PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES orders(id),
            product_id INTEGER NOT NULL,
            product_name VARCHAR(120) NOT NULL,
            quantity INTEGER NOT NULL,
            price INTEGER NOT NULL
        )
        """
    )
    conn.commit()
    cur.close()
    conn.close()


def create_order(user_id, items, total):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO orders (user_id, total, status)
        VALUES (%s, %s, %s)
        RETURNING id, user_id, total, status, created_at
        """,
        (user_id, total, "PLACED"),
    )
    order = cur.fetchone()
    for item in items:
        cur.execute(
            """
            INSERT INTO order_items (order_id, product_id, product_name, quantity, price)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (order["id"], item["product_id"], item["product_name"], item["quantity"], item["price"]),
        )
    conn.commit()
    cur.close()
    conn.close()
    order["created_at"] = str(order["created_at"])
    return order


def list_orders(user_id=None):
    conn = get_conn()
    cur = conn.cursor()
    if user_id:
        cur.execute(
            "SELECT id, user_id, total, status, created_at FROM orders WHERE user_id = %s ORDER BY id DESC",
            (user_id,),
        )
    else:
        cur.execute(
            "SELECT id, user_id, total, status, created_at FROM orders ORDER BY id DESC"
        )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    for row in rows:
        row["created_at"] = str(row["created_at"])
    return rows


def get_order(order_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, user_id, total, status, created_at FROM orders WHERE id = %s",
        (order_id,),
    )
    order = cur.fetchone()
    if order is None:
        cur.close()
        conn.close()
        return None
    cur.execute(
        """
        SELECT product_id, product_name, quantity, price
        FROM order_items WHERE order_id = %s
        """,
        (order_id,),
    )
    items = cur.fetchall()
    cur.close()
    conn.close()
    order["created_at"] = str(order["created_at"])
    order["items"] = items
    return order
