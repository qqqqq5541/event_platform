"""
Модель тега и вспомогательные таблицы связей many-to-many.

Таблицы:
  tags        — справочник тегов (id, name)
  user_tags   — предпочтения пользователя (user_id, tag_id)
  event_tags  — теги мероприятия (event_id, tag_id)
"""

from app import db

# --- Вспомогательные таблицы связей (без самостоятельных моделей) ---

user_tags = db.Table(
    "user_tags",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
              primary_key=True),
    db.Column("tag_id",  db.Integer, db.ForeignKey("tags.id",  ondelete="CASCADE"),
              primary_key=True),
)

event_tags = db.Table(
    "event_tags",
    db.Column("event_id", db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"),
              primary_key=True),
    db.Column("tag_id",   db.Integer, db.ForeignKey("tags.id",   ondelete="CASCADE"),
              primary_key=True),
)

# Таблица избранного (user ↔ event)
favourites = db.Table(
    "favourites",
    db.Column("user_id",  db.Integer, db.ForeignKey("users.id",  ondelete="CASCADE"),
              primary_key=True),
    db.Column("event_id", db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"),
              primary_key=True),
)


class Tag(db.Model):
    """Тег — метка для мероприятий и предпочтений пользователей."""

    __tablename__ = "tags"

    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)

    def __repr__(self):
        return f"<Tag {self.name}>"

    def to_dict(self):
        return {"id": self.id, "name": self.name}
