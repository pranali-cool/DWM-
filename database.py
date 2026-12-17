import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).with_name("warehouse.db")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            contact TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT DEFAULT '',
            quantity INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
            unit_price REAL NOT NULL DEFAULT 0 CHECK(unit_price >= 0),
            reorder_level INTEGER NOT NULL DEFAULT 5 CHECK(reorder_level >= 0),
            supplier TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL CHECK(movement_type IN ('IN', 'OUT')),
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
        );
        """)


def add_product(sku, name, category, quantity, unit_price, reorder_level, supplier):
    try:
        with connect() as conn:
            cur = conn.execute(
                """INSERT INTO products
                (sku, name, category, quantity, unit_price, reorder_level, supplier)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (sku, name, category, quantity, unit_price, reorder_level, supplier)
            )
            if quantity > 0:
                conn.execute(
                    """INSERT INTO stock_movements
                    (product_id, movement_type, quantity, note, created_at)
                    VALUES (?, 'IN', ?, 'Opening stock', ?)""",
                    (cur.lastrowid, quantity, datetime.now().isoformat(timespec="seconds"))
                )
    except sqlite3.IntegrityError as exc:
        raise ValueError("That SKU already exists. Use a unique product code.") from exc


def update_product(product_id, name, category, unit_price, reorder_level):
    with connect() as conn:
        conn.execute(
            """UPDATE products SET name=?, category=?, unit_price=?, reorder_level=?
            WHERE id=?""",
            (name, category, unit_price, reorder_level, product_id)
        )


def delete_product(product_id):
    with connect() as conn:
        conn.execute("DELETE FROM products WHERE id=?", (product_id,))


def get_products():
    with connect() as conn:
        return conn.execute(
            """SELECT id, sku, name, category, quantity, unit_price, reorder_level, supplier
            FROM products ORDER BY name"""
        ).fetchall()


def add_supplier(name, contact):
    try:
        with connect() as conn:
            conn.execute("INSERT INTO suppliers (name, contact) VALUES (?, ?)", (name, contact))
    except sqlite3.IntegrityError as exc:
        raise ValueError("That supplier already exists.") from exc


def get_suppliers():
    with connect() as conn:
        return conn.execute("SELECT id, name, contact FROM suppliers ORDER BY name").fetchall()


def record_movement(product_id, movement_type, quantity, note):
    with connect() as conn:
        row = conn.execute("SELECT quantity FROM products WHERE id=?", (product_id,)).fetchone()
        if row is None:
            raise ValueError("Product not found.")
        current = row[0]
        if movement_type == "OUT" and quantity > current:
            raise ValueError(f"Insufficient stock. Available quantity: {current}.")
        delta = quantity if movement_type == "IN" else -quantity
        conn.execute("UPDATE products SET quantity = quantity + ? WHERE id=?", (delta, product_id))
        conn.execute(
            """INSERT INTO stock_movements
            (product_id, movement_type, quantity, note, created_at)
            VALUES (?, ?, ?, ?, ?)""",
            (product_id, movement_type, quantity, note, datetime.now().isoformat(timespec="seconds"))
        )


def get_movements(limit=100):
    with connect() as conn:
        return conn.execute(
            """SELECT sm.created_at, p.name, sm.movement_type, sm.quantity, sm.note
            FROM stock_movements sm JOIN products p ON p.id=sm.product_id
            ORDER BY sm.id DESC LIMIT ?""",
            (limit,)
        ).fetchall()


def get_dashboard_stats():
    with connect() as conn:
        products, units, value, low = conn.execute(
            """SELECT COUNT(*), COALESCE(SUM(quantity),0),
            COALESCE(SUM(quantity * unit_price),0),
            COALESCE(SUM(CASE WHEN quantity <= reorder_level THEN 1 ELSE 0 END),0)
            FROM products"""
        ).fetchone()
    return {"products": products, "units": units, "value": value, "low_stock": low}


def get_low_stock():
    with connect() as conn:
        return conn.execute(
            """SELECT name, sku, quantity, reorder_level FROM products
            WHERE quantity <= reorder_level ORDER BY quantity ASC"""
        ).fetchall()
