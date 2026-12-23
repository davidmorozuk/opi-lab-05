"""REST API магазину «Кубик».

Усі адреси починаються з /api і повертають JSON.
API не використовує сесію: кожен запит самодостатній (stateless).
"""
import sqlite3

from flask import Blueprint, jsonify, request

import models

api_bp = Blueprint("api", __name__, url_prefix="/api")


def error(message, status):
    """Однаковий формат помилки для всіх ендпоінтів: {"error": "..."}."""
    return jsonify({"error": message}), status


def product_from_json():
    """Перевіряє JSON товару. Повертає (дані, None) або (None, текст помилки)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, "Тіло запиту має бути JSON-об'єктом."
    name = data.get("name")
    price = data.get("price")
    if not isinstance(name, str) or not name.strip():
        return None, "Поле name обов'язкове."
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
        return None, "Поле price обов'язкове і має бути числом ≥ 0."
    return {
        "name": name.strip(),
        "description": str(data.get("description", "")).strip(),
        "price": round(float(price), 2),
        "image": str(data.get("image", "")).strip(),
    }, None


# ----------------------------------------------------------------- товари

@api_bp.get("/products")
def list_products():
    return jsonify([dict(p) for p in models.get_products()])


@api_bp.get("/products/<int:product_id>")
def get_product(product_id):
    product = models.get_product(product_id)
    if product is None:
        return error("Гру не знайдено", 404)
    return jsonify(dict(product))


@api_bp.post("/products")
def create_product():
    data, message = product_from_json()
    if message:
        return error(message, 400)
    product_id = models.add_product(**data)
    return jsonify({"id": product_id, **data}), 201


@api_bp.put("/products/<int:product_id>")
def update_product(product_id):
    if models.get_product(product_id) is None:
        return error("Гру не знайдено", 404)
    data, message = product_from_json()
    if message:
        return error(message, 400)
    models.update_product(product_id, **data)
    return jsonify({"id": product_id, **data})


@api_bp.delete("/products/<int:product_id>")
def delete_product(product_id):
    if models.get_product(product_id) is None:
        return error("Гру не знайдено", 404)
    try:
        models.delete_product(product_id)
    except sqlite3.IntegrityError:
        return error("Гру не можна видалити: вона є в замовленнях", 409)
    return "", 204


# ------------------------------------------------------------- замовлення

@api_bp.get("/orders")
def list_orders():
    return jsonify([dict(o) for o in models.get_orders()])


@api_bp.get("/orders/<int:order_id>")
def get_order(order_id):
    order, items = models.get_order(order_id)
    if order is None:
        return error("Замовлення не знайдено", 404)
    return jsonify({**dict(order), "items": [dict(i) for i in items]})


@api_bp.post("/orders")
def create_order():
    """Очікує JSON: {"customer", "phone", "address", "items": [{"product_id", "quantity"}]}."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Тіло запиту має бути JSON-об'єктом.", 400)
    for field in ("customer", "phone", "address"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            return error(f"Поле {field} обов'язкове.", 400)
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return error("Поле items має бути непорожнім списком.", 400)

    cart = {}
    for item in items:
        pid, qty = (item.get("product_id"), item.get("quantity")) if isinstance(item, dict) else (None, None)
        if not isinstance(pid, int) or not isinstance(qty, int) or qty < 1:
            return error("Кожна позиція має містити product_id і quantity (ціле число ≥ 1).", 400)
        if models.get_product(pid) is None:
            return error(f"Гри з id {pid} не існує.", 400)
        cart[pid] = cart.get(pid, 0) + qty

    order_id = models.create_order(data["customer"].strip(), data["phone"].strip(),
                                   data["address"].strip(), cart)
    order, order_items = models.get_order(order_id)
    return jsonify({**dict(order), "items": [dict(i) for i in order_items]}), 201


@api_bp.patch("/orders/<int:order_id>")
def update_order_status(order_id):
    """Змінює лише статус замовлення: {"status": "Відправлене"}."""
    order, _ = models.get_order(order_id)
    if order is None:
        return error("Замовлення не знайдено", 404)
    data = request.get_json(silent=True) or {}
    try:
        models.set_order_status(order_id, data.get("status", ""))
    except ValueError:
        return error(f"Статус має бути одним з: {', '.join(models.ORDER_STATUSES)}", 400)
    order, _ = models.get_order(order_id)
    return jsonify(dict(order))


# ------------------------------------------------------- обробка помилок

@api_bp.app_errorhandler(404)
def not_found(e):
    """Для адрес /api/... віддаємо 404 у JSON, для сайту — звичайну сторінку."""
    if request.path.startswith("/api/"):
        return error("Ресурс не знайдено", 404)
    return e


@api_bp.app_errorhandler(405)
def method_not_allowed(e):
    if request.path.startswith("/api/"):
        return error("Метод не підтримується для цієї адреси", 405)
    return e
