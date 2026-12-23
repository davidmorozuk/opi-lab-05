"""Робота з базою даних SQLite для сайту «Кубик».

Тут зібрано все, що стосується бази: підключення, створення таблиць
і функції для читання/запису відгуків, товарів і замовлень.
Маршрути (routes/*.py) не пишуть SQL самі, а викликають ці функції.
"""
import sqlite3
from datetime import datetime

from flask import current_app, g

# Статуси, які може мати замовлення. Нове замовлення отримує перший.
ORDER_STATUSES = ["Нове", "Підтверджене", "Відправлене", "Отримане", "Скасоване"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    email      TEXT NOT NULL,
    message    TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    price       REAL NOT NULL CHECK (price >= 0),
    image       TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    customer    TEXT NOT NULL,
    phone       TEXT NOT NULL,
    address     TEXT NOT NULL,
    total       REAL NOT NULL,
    status      TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

-- Позиції замовлення: зв'язує замовлення з товарами (багато-до-багатьох).
-- price — ціна на момент покупки, щоб зміна ціни товару не псувала старі замовлення.
CREATE TABLE IF NOT EXISTS order_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    INTEGER NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products (id) ON DELETE RESTRICT,
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    price       REAL NOT NULL
);
"""


def now():
    """Поточні дата й час у вигляді рядка для збереження в базі."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def get_db():
    """Повертає з'єднання з базою для поточного запиту.

    З'єднання створюється один раз і зберігається в g, тому всі функції
    в межах одного запиту працюють з тим самим підключенням.
    """
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # доступ до колонок за назвою: row["name"]
        g.db.execute("PRAGMA foreign_keys = ON")  # без цього SQLite не перевіряє зовнішні ключі
    return g.db


def close_db(exception=None):
    """Закриває з'єднання після завершення запиту."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Створює таблиці, якщо їх ще немає."""
    get_db().executescript(SCHEMA)


# ---------------------------------------------------------------- відгуки

def add_feedback(name, email, message):
    db = get_db()
    with db:  # with — це транзакція: commit, якщо все добре, rollback при помилці
        db.execute(
            "INSERT INTO feedback (name, email, message, created_at) VALUES (?, ?, ?, ?)",
            (name, email, message, now()),
        )


def get_feedback():
    return get_db().execute("SELECT * FROM feedback ORDER BY id DESC").fetchall()


def delete_feedback(feedback_id):
    db = get_db()
    with db:
        db.execute("DELETE FROM feedback WHERE id = ?", (feedback_id,))


# ----------------------------------------------------------------- товари

def get_products():
    return get_db().execute("SELECT * FROM products ORDER BY id").fetchall()


def get_product(product_id):
    return get_db().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()


def get_products_by_ids(ids):
    """Повертає товари, id яких є у списку ids."""
    ids = list(ids)
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    return get_db().execute(f"SELECT * FROM products WHERE id IN ({marks})", ids).fetchall()


def add_product(name, description, price, image):
    db = get_db()
    with db:
        cur = db.execute(
            "INSERT INTO products (name, description, price, image) VALUES (?, ?, ?, ?)",
            (name, description, price, image),
        )
    return cur.lastrowid


def update_product(product_id, name, description, price, image):
    db = get_db()
    with db:
        db.execute(
            "UPDATE products SET name = ?, description = ?, price = ?, image = ? WHERE id = ?",
            (name, description, price, image, product_id),
        )


def delete_product(product_id):
    """Видаляє товар. Якщо товар є в замовленнях, база не дасть його видалити
    (ON DELETE RESTRICT) і буде sqlite3.IntegrityError."""
    db = get_db()
    with db:
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))


# ------------------------------------------------------------- замовлення

def create_order(customer, phone, address, cart):
    """Створює замовлення з кошика {id товару: кількість} і повертає його id.

    Ціни беремо з бази, а не з браузера. Замовлення й позиції записуються
    в одній транзакції — або все, або нічого.
    """
    products = get_products_by_ids(cart.keys())
    if not products:
        raise ValueError("Кошик порожній")
    total = round(sum(p["price"] * cart[p["id"]] for p in products), 2)

    db = get_db()
    with db:
        cur = db.execute(
            "INSERT INTO orders (customer, phone, address, total, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (customer, phone, address, total, ORDER_STATUSES[0], now()),
        )
        order_id = cur.lastrowid
        for p in products:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                (order_id, p["id"], cart[p["id"]], p["price"]),
            )
    return order_id


def get_orders():
    return get_db().execute("SELECT * FROM orders ORDER BY id DESC").fetchall()


def get_order(order_id):
    """Повертає замовлення та список його позицій (через JOIN з товарами)."""
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    items = db.execute(
        "SELECT p.name, i.quantity, i.price FROM order_items i "
        "JOIN products p ON p.id = i.product_id WHERE i.order_id = ?",
        (order_id,),
    ).fetchall()
    return order, items


def set_order_status(order_id, status):
    if status not in ORDER_STATUSES:
        raise ValueError("Невідомий статус")
    db = get_db()
    with db:
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))


def delete_order(order_id):
    """Видаляє замовлення; його позиції база прибере сама (ON DELETE CASCADE)."""
    db = get_db()
    with db:
        db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
