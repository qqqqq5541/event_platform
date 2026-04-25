"""
Модель мероприятия.

Статусы:
  draft     — черновик (видит только организатор)
  pending   — ожидает модерации администратором
  published — опубликовано, видно всем
  rejected  — отклонено администратором
"""

from datetime import datetime, timezone
from app import db
from app.models.tag import event_tags


class Event(db.Model):
    """Таблица events."""

    __tablename__ = "events"

    # --- Основные поля ---
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text,        nullable=True)
    city        = db.Column(db.String(128), nullable=True)

    # Дата и время проведения мероприятия
    date = db.Column(db.DateTime, nullable=False)

    # Организатор (FK на users)
    organizer_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"),
                             nullable=True, index=True)

    # Статус прохождения модерации
    status = db.Column(
        db.Enum("draft", "pending", "published", "rejected", name="event_status"),
        nullable=False,
        default="draft"
    )

    # Лимит участников (None = безлимитно, для Pro-организаторов)
    max_participants = db.Column(db.Integer, nullable=True)

    # Платное ли мероприятие
    is_paid = db.Column(db.Boolean, nullable=False, default=False)

    # Обложка мероприятия (URL)
    cover_url = db.Column(db.String(512), nullable=True)

    # Место проведения (адрес)
    location = db.Column(db.String(512), nullable=True)

    # Счётчик просмотров
    views_count = db.Column(db.Integer, nullable=False, default=0)

    created_at  = db.Column(db.DateTime, nullable=False,
                            default=lambda: datetime.now(timezone.utc))
    updated_at  = db.Column(db.DateTime, nullable=True,
                            onupdate=lambda: datetime.now(timezone.utc))

    # --- Связи ---
    # Теги мероприятия (many-to-many через event_tags)
    tags = db.relationship("Tag", secondary=event_tags,
                           backref=db.backref("events", lazy="dynamic"),
                           lazy="subquery")

    # Билеты на мероприятие (one-to-many)
    tickets = db.relationship("Ticket", backref="event", lazy="dynamic",
                              cascade="all, delete-orphan")

    # Отзывы о мероприятии (one-to-many)
    reviews = db.relationship("Review", backref="event", lazy="dynamic",
                              cascade="all, delete-orphan")

    # --- Вычисляемые свойства ---

    @property
    def participants_count(self) -> int:
        """Количество купленных билетов (= участников)."""
        return self.tickets.count()

    @property
    def average_rating(self) -> float | None:
        """Средняя оценка из отзывов, или None если отзывов нет."""
        reviews = self.reviews.all()
        if not reviews:
            return None
        return round(sum(r.rating for r in reviews) / len(reviews), 1)

    # --- Сериализация ---

    def to_dict(self, short=False):
        """
        short=True  — краткая карточка для ленты
        short=False — полная карточка мероприятия
        """
        data = {
            "id":                self.id,
            "title":             self.title,
            "city":              self.city,
            "date":              self.date.isoformat(),
            "is_paid":           self.is_paid,
            "status":            self.status,
            "cover_url":         self.cover_url,
            "tags":              [tag.to_dict() for tag in self.tags],
            "participants_count": self.participants_count,
            "average_rating":    self.average_rating,
            "views_count":       self.views_count,
            "organizer": {
                "id":   self.organizer_id,
                "name": self.organizer.name if self.organizer else None,
            },
        }
        if not short:
            data.update({
                "description":    self.description,
                "location":       self.location,
                "max_participants": self.max_participants,
                "created_at":     self.created_at.isoformat(),
            })
        return data

    def __repr__(self):
        return f"<Event '{self.title}' [{self.status}]>"
