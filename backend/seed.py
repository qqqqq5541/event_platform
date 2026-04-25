"""
Скрипт начального наполнения БД тестовыми данными.
Использование: python seed.py
"""

from datetime import datetime, timedelta, timezone
from app import create_app, db
from app.models.tag import Tag
from app.models.user import User
from app.models.event import Event

TAGS = [
    "Музыка", "Технологии", "Бизнес", "Спорт", "Кино",
    "Театр", "Арт", "Образование", "Нетворкинг", "Игры",
    "Здоровье", "Кулинария", "Путешествия", "Наука", "Дети",
]

USERS = [
    {
        "email": "admin@example.com",
        "password": "admin123",
        "name": "Администратор",
        "role": "admin",
        "subscription": "pro",
    },
    {
        "email": "organizer@example.com",
        "password": "organizer123",
        "name": "Иван Организатор",
        "role": "organizer",
        "subscription": "pro",
        "city": "Москва",
        "bio": "Организую крутые мероприятия с 2019 года.",
    },
    {
        "email": "user@example.com",
        "password": "user123",
        "name": "Мария Участник",
        "role": "participant",
        "city": "Санкт-Петербург",
    },
]

# Тестовые мероприятия — создаются от имени organizer@example.com
EVENTS = [
    {
        "title": "PyCon Russia 2026",
        "description": "Крупнейшая конференция Python-разработчиков в России. "
                       "Доклады, воркшопы, нетворкинг.",
        "city": "Москва",
        "location": "Цифровое деловое пространство, ул. Покровка, 47",
        "days_from_now": 30,
        "tags": ["Технологии", "Образование", "Нетворкинг"],
        "is_paid": True,
        "max_participants": 500,
        "status": "published",
    },
    {
        "title": "Джазовый вечер в Эрмитаже",
        "description": "Живая джазовая музыка в залах Эрмитажа. "
                       "Только 200 мест. Дресс-код приветствуется.",
        "city": "Санкт-Петербург",
        "location": "Государственный Эрмитаж, Дворцовая площадь, 2",
        "days_from_now": 14,
        "tags": ["Музыка", "Арт"],
        "is_paid": True,
        "max_participants": 200,
        "status": "published",
    },
    {
        "title": "Бесплатный воркшоп: Основы веб-разработки",
        "description": "Практический воркшоп для начинающих. "
                       "HTML, CSS, JavaScript с нуля за один день.",
        "city": "Москва",
        "location": "Коворкинг TechHub, ул. Льва Толстого, 16",
        "days_from_now": 7,
        "tags": ["Технологии", "Образование"],
        "is_paid": False,
        "max_participants": 50,
        "status": "published",
    },
    {
        "title": "Марафон «Москва 2026»",
        "description": "Ежегодный городской марафон. "
                       "Дистанции: 5 км, 10 км, 42 км. Регистрация обязательна.",
        "city": "Москва",
        "location": "Старт: Лужники",
        "days_from_now": 45,
        "tags": ["Спорт", "Здоровье"],
        "is_paid": False,
        "max_participants": None,
        "status": "published",
    },
    {
        "title": "Бизнес-завтрак: Масштабирование стартапов",
        "description": "Утренняя встреча предпринимателей. "
                       "Обсуждение инструментов роста, привлечение инвестиций.",
        "city": "Москва",
        "location": "Ресторан Selfie, ул. Новый Арбат, 28",
        "days_from_now": 10,
        "tags": ["Бизнес", "Нетворкинг"],
        "is_paid": True,
        "max_participants": 30,
        "status": "published",
    },
    {
        "title": "Кинопоказ под открытым небом",
        "description": "Летний кинотеатр на крыше. "
                       "Показ классики советского кино. Вход свободный.",
        "city": "Санкт-Петербург",
        "location": "Крыша ТРК «Галерея»",
        "days_from_now": 20,
        "tags": ["Кино", "Арт"],
        "is_paid": False,
        "max_participants": 100,
        "status": "published",
    },
    {
        "title": "Game Jam 48h: Сделай игру за выходные",
        "description": "Хакатон для геймдевелоперов. "
                       "48 часов на создание игры по заданной теме. Призы победителям.",
        "city": "Москва",
        "location": "Технопарк Сколково",
        "days_from_now": 60,
        "tags": ["Игры", "Технологии"],
        "is_paid": False,
        "max_participants": 80,
        "status": "pending",   # Ожидает модерации
    },
]


def seed():
    app = create_app()
    with app.app_context():
        print("Наполнение базы данных...\n")

        # --- Теги ---
        created_tags = 0
        for name in TAGS:
            if not Tag.query.filter_by(name=name).first():
                db.session.add(Tag(name=name))
                created_tags += 1
        db.session.commit()
        print(f"  Теги: +{created_tags} (всего {Tag.query.count()})")

        # --- Пользователи ---
        created_users = 0
        for data in USERS:
            if not User.query.filter_by(email=data["email"]).first():
                user = User(
                    email        = data["email"],
                    name         = data["name"],
                    role         = data["role"],
                    subscription = data.get("subscription", "free"),
                    city         = data.get("city"),
                    bio          = data.get("bio"),
                )
                user.set_password(data["password"])
                db.session.add(user)
                created_users += 1
        db.session.commit()
        print(f"  Пользователи: +{created_users} (всего {User.query.count()})")

        # --- Мероприятия ---
        organizer = User.query.filter_by(email="organizer@example.com").first()
        now = datetime.now(timezone.utc)
        created_events = 0

        for data in EVENTS:
            if not Event.query.filter_by(title=data["title"]).first():
                event_date = now + timedelta(days=data["days_from_now"])
                event = Event(
                    title            = data["title"],
                    description      = data["description"],
                    city             = data["city"],
                    location         = data["location"],
                    date             = event_date,
                    is_paid          = data["is_paid"],
                    max_participants = data["max_participants"],
                    status           = data["status"],
                    organizer_id     = organizer.id,
                )
                # Привязываем теги
                tags = Tag.query.filter(Tag.name.in_(data["tags"])).all()
                event.tags = tags

                db.session.add(event)
                created_events += 1

        db.session.commit()
        print(f"  Мероприятия: +{created_events} (всего {Event.query.count()})")

        print("\nТестовые аккаунты:")
        for data in USERS:
            print(f"  {data['role']:12s} | {data['email']:30s} | пароль: {data['password']}")

        print("\nГотово!")


if __name__ == "__main__":
    seed()
