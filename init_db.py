"""Створює порожні таблиці в db.sqlite. Запуск: python init_db.py"""
import models
from app import app

if __name__ == "__main__":
    with app.app_context():
        models.init_db()
    print("Таблиці створено:", app.config["DATABASE"])
