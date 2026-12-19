import os
import time
import hashlib
import secrets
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


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(8)
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def check_password(password, stored):
    try:
        salt, _digest = stored.split("$", 1)
    except ValueError:
        return False
    return hash_password(password, salt) == stored


def init_db():
    wait_for_db()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(80) UNIQUE NOT NULL,
            password_hash VARCHAR(200) NOT NULL,
            full_name VARCHAR(120) NOT NULL,
            token VARCHAR(80)
        )
        """
    )
    conn.commit()
    cur.execute("SELECT id FROM users WHERE username = %s", ("student",))
    if cur.fetchone() is None:
        cur.execute(
            """
            INSERT INTO users (username, password_hash, full_name)
            VALUES (%s, %s, %s)
            """,
            ("student", hash_password("student123"), "Demo Student"),
        )
        conn.commit()
    cur.close()
    conn.close()


def create_user(username, password, full_name):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO users (username, password_hash, full_name)
            VALUES (%s, %s, %s)
            RETURNING id, username, full_name
            """,
            (username, hash_password(password), full_name),
        )
        user = cur.fetchone()
        conn.commit()
        return user
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return None
    finally:
        cur.close()
        conn.close()


def login_user(username, password):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = %s", (username,))
    user = cur.fetchone()
    if user is None or not check_password(password, user["password_hash"]):
        cur.close()
        conn.close()
        return None
    token = secrets.token_hex(16)
    cur.execute("UPDATE users SET token = %s WHERE id = %s", (token, user["id"]))
    conn.commit()
    cur.close()
    conn.close()
    return {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "token": token,
    }


def get_user_by_id(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username, full_name FROM users WHERE id = %s",
        (user_id,),
    )
    user = cur.fetchone()
    cur.close()
    conn.close()
    return user


def get_user_by_token(token):
    if not token:
        return None
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username, full_name FROM users WHERE token = %s",
        (token,),
    )
    user = cur.fetchone()
    cur.close()
    conn.close()
    return user
