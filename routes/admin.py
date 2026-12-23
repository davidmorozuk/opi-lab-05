"""Адмін-панель: замовлення (зі зміною статусу), відгуки та товари."""
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import models

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
def dashboard():
    return render_template("admin/dashboard.html",
                           orders=models.get_orders(), feedback=models.get_feedback())


# ------------------------------------------------------------- замовлення

@admin_bp.route("/orders/<int:order_id>")
def order(order_id):
    order, items = models.get_order(order_id)
    if order is None:
        abort(404)
    return render_template("admin/order.html", order=order, items=items,
                           statuses=models.ORDER_STATUSES)


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
def order_status(order_id):
    try:
        models.set_order_status(order_id, request.form.get("status", ""))
        flash(f"Статус замовлення №{order_id} змінено.", "success")
    except ValueError:
        flash("Такого статусу немає.", "error")
    return redirect(url_for("admin.order", order_id=order_id))


@admin_bp.route("/orders/<int:order_id>/delete", methods=["POST"])
def order_delete(order_id):
    models.delete_order(order_id)
    flash(f"Замовлення №{order_id} видалено.", "success")
    return redirect(url_for("admin.dashboard"))


# ---------------------------------------------------------------- відгуки

@admin_bp.route("/feedback/<int:feedback_id>/delete", methods=["POST"])
def feedback_delete(feedback_id):
    models.delete_feedback(feedback_id)
    flash("Відгук видалено.", "success")
    return redirect(url_for("admin.dashboard"))


# ----------------------------------------------------------------- товари

def product_from_form():
    """Читає поля товару з форми. Повертає (словник, текст помилки або None)."""
    data = {
        "name": request.form.get("name", "").strip(),
        "description": request.form.get("description", "").strip(),
        "image": request.form.get("image", "").strip(),
    }
    if not data["name"]:
        return data, "Назва гри обов'язкова."
    try:
        data["price"] = round(float(request.form.get("price", "").replace(",", ".")), 2)
    except ValueError:
        return data, "Ціна має бути числом."
    if data["price"] < 0:
        return data, "Ціна не може бути від'ємною."
    return data, None


@admin_bp.route("/products")
def products():
    return render_template("admin/products.html", products=models.get_products())


@admin_bp.route("/products/new", methods=["GET", "POST"])
def product_new():
    product = {}
    if request.method == "POST":
        product, error = product_from_form()
        if error is None:
            models.add_product(**product)
            flash(f"Гру «{product['name']}» додано.", "success")
            return redirect(url_for("admin.products"))
        flash(error, "error")
    return render_template("admin/product_form.html", product=product, is_new=True)


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def product_edit(product_id):
    product = models.get_product(product_id)
    if product is None:
        abort(404)
    if request.method == "POST":
        product, error = product_from_form()
        if error is None:
            models.update_product(product_id, **product)
            flash(f"Гру «{product['name']}» оновлено.", "success")
            return redirect(url_for("admin.products"))
        flash(error, "error")
    return render_template("admin/product_form.html", product=product, is_new=False)


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
def product_delete(product_id):
    try:
        models.delete_product(product_id)
        flash("Гру видалено з каталогу.", "success")
    except sqlite3.IntegrityError:
        flash("Цю гру не можна видалити: вона є в замовленнях.", "error")
    return redirect(url_for("admin.products"))
