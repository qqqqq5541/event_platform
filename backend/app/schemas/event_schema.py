"""
Marshmallow-схемы для валидации данных мероприятий.
"""

from marshmallow import Schema, fields, validate, validates, ValidationError
from datetime import datetime, timezone


class CreateEventSchema(Schema):
    """Валидация тела запроса POST /api/events."""

    title = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=256, error="Название: от 3 до 256 символов"),
        error_messages={"required": "Название обязательно"}
    )
    description = fields.Str(validate=validate.Length(max=10000), load_default=None)
    city        = fields.Str(validate=validate.Length(max=128),   load_default=None)
    location    = fields.Str(validate=validate.Length(max=512),   load_default=None)
    cover_url   = fields.Url(allow_none=True, load_default=None)

    date = fields.DateTime(
        required=True,
        error_messages={"required": "Дата обязательна", "invalid": "Некорректный формат даты (ISO 8601)"}
    )

    max_participants = fields.Int(
        validate=validate.Range(min=1, error="Лимит участников должен быть больше 0"),
        load_default=None
    )
    is_paid = fields.Bool(load_default=False)

    # Список ID тегов
    tag_ids = fields.List(fields.Int(), load_default=[])

    @validates("date")
    def validate_date(self, value, **kwargs):
        """Дата мероприятия должна быть в будущем."""
        # Нормализуем к naive для сравнения
        val_naive = value.replace(tzinfo=None) if value.tzinfo else value
        now_naive = datetime.utcnow()
        if val_naive < now_naive:
            raise ValidationError("Дата мероприятия должна быть в будущем")


class UpdateEventSchema(Schema):
    """Валидация тела запроса PUT /api/events/<id> — все поля опциональны."""

    title       = fields.Str(validate=validate.Length(min=3, max=256))
    description = fields.Str(validate=validate.Length(max=10000))
    city        = fields.Str(validate=validate.Length(max=128))
    location    = fields.Str(validate=validate.Length(max=512))
    cover_url   = fields.Url(allow_none=True)
    date        = fields.DateTime()
    max_participants = fields.Int(validate=validate.Range(min=1))
    is_paid     = fields.Bool()
    tag_ids     = fields.List(fields.Int())

    # Только администратор может менять статус напрямую
    status = fields.Str(
        validate=validate.OneOf(
            ["draft", "pending", "published", "rejected"],
            error="Недопустимый статус"
        )
    )
