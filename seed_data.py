"""Заповнює базу тестовими даними: ігри, одне замовлення і два відгуки.
Запуск: python seed_data.py (якщо товари вже є — нічого не робить)."""
import models
from app import app

GAMES = [
    ("Каркасон", "Класика про будівництво міст, доріг і монастирів з плиток. 2–5 гравців, 35 хв.", 1150, "carcassonne"),
    ("Колонізатори", "Збирайте ресурси, торгуйте з сусідами та розбудовуйте поселення. 3–4 гравці.", 1490, "catan"),
    ("Діксіт", "Гра асоціацій з казковими ілюстраціями. Для компанії 3–8 осіб.", 1250, "dixit"),
    ("Кодові імена", "Командна гра в слова: капітан підказує одним словом, команда вгадує агентів.", 690, "codenames"),
    ("Пандемія", "Кооператив: разом зупиніть чотири епідемії, поки вони не охопили світ.", 1390, "pandemic"),
    ("Кінгдоміно", "Швидка сімейна гра про королівства з доміно-плиток. 15 хвилин на партію.", 790, "kingdomino"),
    ("Шакал", "Пірати шукають скарби на острові, повному пасток. 2–4 гравці.", 1050, "jackal"),
    ("Мафія. Класика", "Набір карт для легендарної вечіркової гри на 8–16 гравців.", 320, "mafia"),
]

COLORS = ["#c0392b", "#d68910", "#7d3c98", "#1f618d", "#117a65", "#b9770e", "#2e4053", "#922b21"]


def make_cover(slug, title, color):
    """Малює просту SVG-обкладинку коробки гри."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300">
<rect width="400" height="300" fill="{color}"/>
<circle cx="330" cy="60" r="90" fill="#ffffff" opacity=".12"/>
<circle cx="60" cy="260" r="70" fill="#000000" opacity=".12"/>
<rect x="30" y="30" width="340" height="240" rx="16" fill="none" stroke="#ffffff" stroke-opacity=".5" stroke-width="3"/>
<text x="200" y="165" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="34" font-weight="800" fill="#ffffff">{title}</text>
</svg>"""
    with open(f"static/img/games/{slug}.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    return f"img/games/{slug}.svg"


def seed():
    models.init_db()
    if models.get_products():
        print("Товари вже є в базі — пропускаю.")
        return
    for (name, desc, price, slug), color in zip(GAMES, COLORS):
        models.add_product(name, desc, price, make_cover(slug, name, color))

    p = models.get_products()
    models.create_order("Андрій Коваленко", "+380671234567", "м. Луцьк, НП №5",
                        {p[0]["id"]: 1, p[3]["id"]: 2})
    models.add_feedback("Олена", "olena@example.com", "Купили Діксіт на день народження — всі в захваті!")
    models.add_feedback("Максим", "max@example.com", "Швидка доставка, гра була добре запакована.")
    print("Тестові дані додано.")


if __name__ == "__main__":
    with app.app_context():
        seed()
