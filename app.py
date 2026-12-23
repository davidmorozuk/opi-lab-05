"""Кубик — сайт магазину настільних ігор (лабораторна робота 05).

Запуск: python app.py → http://127.0.0.1:5000
Файл бази db.sqlite створюється автоматично під час першого запуску.
"""
import os
from datetime import datetime

from flask import Flask, render_template, session

import models
from routes import admin_bp, api_bp, feedback_bp, shop_bp

app = Flask(__name__)
app.json.ensure_ascii = False  # кирилиця в JSON без \u-кодів
app.config["DATABASE"] = os.environ.get("DATABASE", os.path.join(app.root_path, "db.sqlite"))
# Секретний ключ потрібен для сесії (кошик) і flash-повідомлень
app.secret_key = os.environ.get("SECRET_KEY", "kubyk-dev-key")

app.teardown_appcontext(models.close_db)
with app.app_context():
    models.init_db()

app.register_blueprint(shop_bp)
app.register_blueprint(feedback_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(api_bp)


@app.template_filter("uah")
def uah(value):
    """Форматує ціну: 1150 → '1 150 грн'."""
    return f"{value:,.0f}".replace(",", " ") + " грн"


@app.context_processor
def inject_globals():
    return {
        "current_year": datetime.now().year,
        "cart_count": sum(session.get("cart", {}).values()),
    }


@app.route("/")
def home():
    # На головній показуємо перші три гри з каталогу
    return render_template("home.html", games=models.get_products()[:3])


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    app.run(debug=True)
