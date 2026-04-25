"""
Модель пользователя платформы.

Роли:
  guest       — незарегистрированный (используется как значение по умолчанию до выдачи роли)
  participant — зарегистрированный участник
  organizer   — организатор мероприятий
  admin       — администратор платформы

Подписка (для организаторов):
  free — бесплатный тариф (лимит 100 участников, только бесплатные события)
  pro  — Pro-тариф (без лимитов, платные билеты, буст в ленте)
"""

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app import db
from app.models.tag import user_tags, favourites


class User(UserMixin, db.Model):
    """Таблица users."""

    __tablename__ = "users"

    # --- Основные поля ---
    id            = db.Column(db.Integer, primary_key=True)
    email         = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name          = db.Column(db.String(128), nullable=False)

    # Роль пользователя на платформе
    role = db.Column(
        db.Enum("participant", "organizer", "admin", name="user_role"),
        nullable=False,
        default="participant"
    )

    # Тарифный план (актуален для организаторов)
    subscription = db.Column(
        db.Enum("free", "pro", name="subscription_type"),
        nullable=False,
        default="free"
    )

    # Дополнительные поля профиля
    avatar_url = db.Column(db.String(512), nullable=True)
    city       = db.Column(db.String(128), nullable=True)
    bio        = db.Column(db.Text, nullable=True)

    # Заблокирован ли аккаунт
    is_blocked = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    # --- Связи many-to-many ---
    # Теги предпочтений пользователя
    tags = db.relationship("Tag", secondary=user_tags,
                           backref=db.backref("users", lazy="dynamic"),
                           lazy="subquery")

    # Избранные мероприятия
    favourite_events = db.relationship("Event", secondary=favourites,
                                       backref=db.backref("favourited_by", lazy="dynamic"),
                                       lazy="dynamic")

    # --- Связи one-to-many ---
    # Мероприятия, созданные этим организатором
    events   = db.relationship("Event",  backref="organizer", lazy="dynamic",
                               foreign_keys="Event.organizer_id")
    # Купленные билеты
    tickets  = db.relationship("Ticket", backref="user", lazy="dynamic")
    # Оставленные отзывы
    reviews  = db.relationship("Review", backref="user", lazy="dynamic")

    # --- Методы работы с паролем ---

    def set_password(self, password: str):
        """Хэшируем пароль через bcrypt (werkzeug)."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Проверяем пароль против сохранённого хэша."""
        return check_password_hash(self.password_hash, password)

    # --- Сериализация ---

    def to_dict(self, include_private=False):
        """
        Возвращает словарь для JSON-ответа.
        include_private=True — добавляет email и дату регистрации
        (используется для ответа /api/auth/me и профиля).
        """
        data = {
            "id":           self.id,
            "name":         self.name,
            "role":         self.role,
            "subscription": self.subscription,
            "avatar_url":   self.avatar_url,
            "city":         self.city,
            "bio":          self.bio,
            "tags":         [tag.to_dict() for tag in self.tags],
        }
        if include_private:
            data["email"]      = self.email
            data["is_blocked"] = self.is_blocked
            data["created_at"] = self.created_at.isoformat()
        return data

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
