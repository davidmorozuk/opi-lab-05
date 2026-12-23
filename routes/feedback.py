"""Сторінка відгуків: форма, яку може заповнити будь-який відвідувач."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

import models

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/feedback", methods=["GET", "POST"])
def feedback():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        # Перевіряємо на сервері, бо атрибут required у HTML легко обійти
        if not name or not message or "@" not in email:
            flash("Заповніть усі поля та вкажіть правильний email.", "error")
            return render_template("feedback.html", form=request.form)

        models.add_feedback(name, email, message)
        flash("Дякуємо! Ваш відгук надіслано.", "success")
        return redirect(url_for("feedback.feedback"))

    return render_template("feedback.html", form={})
