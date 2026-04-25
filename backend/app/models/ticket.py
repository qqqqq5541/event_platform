"""
Модель билета на мероприятие.

Типы билетов:
  free    — бесплатный
  paid    — платный (только для Pro-организаторов)
  vip     — VIP (расширенные возможности, опционально)
"""

from datetime import datetime, timezone
from app import db


class Ticket(db.Model):
    """Таблица tickets."""

    __tablename__ = "tickets"

    id       = db.Column(db.Integer, primary_key=True)

    # Мероприятие
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    # Покупатель
    user_id  = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    # Тип и цена билета
    ticket_type = db.Column(
        db.Enum("free", "paid", "vip", name="ticket_type"),
        nullable=False,
        default="free"
    )
    price = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    # Уникальный код для QR-чека
    code = db.Column(db.String(64), nullable=True, unique=True)

    # Использован ли билет (чекин на входе)
    is_used = db.Column(db.Boolean, nullable=False, default=False)

    purchased_at = db.Column(db.DateTime, nullable=False,
                             default=lambda: datetime.now(timezone.utc))

    # Уникальность: один пользователь — один билет на одно мероприятие
    __table_args__ = (
        db.UniqueConstraint("user_id", "event_id", name="uq_user_event_ticket"),
    )

    # --- Сериализация ---

    def to_dict(self):
        return {
            "id":           self.id,
            "event_id":     self.event_id,
            "user_id":      self.user_id,
            "ticket_type":  self.ticket_type,
            "price":        float(self.price),
            "code":         self.code,
            "is_used":      self.is_used,
            "purchased_at": self.purchased_at.isoformat(),
            # Краткая инфа о мероприятии (загружается через backref)
            "event": {
                "id":    self.event.id,
                "title": self.event.title,
                "date":  self.event.date.isoformat(),
                "city":  self.event.city,
            } if self.event else None,
        }

    def __repr__(self):
        return f"<Ticket event={self.event_id} user={self.user_id} [{self.ticket_type}]>"
