"""
Модель отзыва о мероприятии.

Правила:
- Оставить отзыв может только участник, у которого есть билет на это мероприятие
- Один пользователь — один отзыв на одно мероприятие
- Рейтинг: целое число от 1 до 5
"""

from datetime import datetime, timezone
from app import db


class Review(db.Model):
    """Таблица reviews."""

    __tablename__ = "reviews"

    id       = db.Column(db.Integer, primary_key=True)

    # Мероприятие
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    # Автор отзыва
    user_id  = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    # Текст отзыва (необязательный)
    text   = db.Column(db.Text, nullable=True)

    # Оценка 1–5
    rating = db.Column(db.SmallInteger, nullable=False)

    # Виден ли отзыв (может быть скрыт при модерации)
    is_visible = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    # Уникальность: один пользователь — один отзыв на мероприятие
    __table_args__ = (
        db.UniqueConstraint("user_id", "event_id", name="uq_user_event_review"),
        db.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_rating_range"),
    )

    # --- Сериализация ---

    def to_dict(self):
        return {
            "id":         self.id,
            "event_id":   self.event_id,
            "user_id":    self.user_id,
            "text":       self.text,
            "rating":     self.rating,
            "is_visible": self.is_visible,
            "created_at": self.created_at.isoformat(),
            "user": {
                "id":        self.user.id,
                "name":      self.user.name,
                "avatar_url": self.user.avatar_url,
            } if self.user else None,
        }

    def __repr__(self):
        return f"<Review event={self.event_id} user={self.user_id} rating={self.rating}>"
