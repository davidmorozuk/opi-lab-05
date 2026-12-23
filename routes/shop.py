"""Каталог ігор, кошик і оформлення замовлення.

Кошик зберігається в сесії у вигляді {id товару: кількість}.
Назви й ціни щоразу беруться з бази.
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import models

shop_bp = Blueprint("shop", __name__)

MAX_QTY = 20  # більше 20 однакових ігор в одне замовлення не продаємо


def get_cart():
    # У сесії ключі зберігаються рядками, тому переводимо їх назад у числа
    return {int(k): v for k, v in session.get("cart", {}).items()}


def save_cart(cart):
    session["cart"] = {str(k): v for k, v in cart.items()}


def cart_lines():
    """Позиції кошика з даними товарів з бази та сумою по кожній позиції."""
    cart = get_cart()
    lines = []
    for p in models.get_products_by_ids(cart.keys()):
        qty = cart[p["id"]]
        lines.append({"product": p, "qty": qty, "sum": round(p["price"] * qty, 2)})
    return lines


@shop_bp.route("/shop")
def shop():
    return render_template("shop.html", products=models.get_products())


@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = models.get_product(product_id)
    if product is None:
        flash("Такої гри немає в каталозі.", "error")
        return redirect(url_for("shop.shop"))
    cart = get_cart()
    cart[product_id] = min(cart.get(product_id, 0) + 1, MAX_QTY)
    save_cart(cart)
    flash(f"«{product['name']}» додано в кошик.", "success")
    return redirect(url_for("shop.shop"))


@shop_bp.route("/cart")
def cart():
    lines = cart_lines()
    total = round(sum(line["sum"] for line in lines), 2)
    return render_template("cart.html", lines=lines, total=total, max_qty=MAX_QTY)


@shop_bp.route("/cart/update/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    cart = get_cart()
    try:
        qty = int(request.form.get("qty", 1))
    except ValueError:
        qty = 1
    qty = max(0, min(qty, MAX_QTY))
    if product_id in cart:
        if qty == 0:
            del cart[product_id]
        else:
            cart[product_id] = qty
        save_cart(cart)
    return redirect(url_for("shop.cart"))


@shop_bp.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(product_id, None)
    save_cart(cart)
    return redirect(url_for("shop.cart"))


@shop_bp.route("/checkout", methods=["POST"])
def checkout():
    customer = request.form.get("customer", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    if not customer or not phone or not address:
        flash("Вкажіть ім'я, телефон і адресу доставки.", "error")
        return redirect(url_for("shop.cart"))
    try:
        order_id = models.create_order(customer, phone, address, get_cart())
    except ValueError:
        flash("Кошик порожній.", "error")
        return redirect(url_for("shop.cart"))
    save_cart({})
    flash(f"Замовлення №{order_id} прийнято! Ми зателефонуємо для підтвердження.", "success")
    return redirect(url_for("shop.shop"))
