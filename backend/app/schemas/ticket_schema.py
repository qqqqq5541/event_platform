"""
Marshmallow-схемы для валидации данных билетов и отзывов.
"""

from marshmallow import Schema, fields, validate


class BuyTicketSchema(Schema):
    """Валидация тела запроса POST /api/tickets/buy."""

    event_id = fields.Int(
        required=True,
        error_messages={"required": "event_id обязателен"}
    )
    ticket_type = fields.Str(
        load_default="free",
        validate=validate.OneOf(["free", "paid", "vip"],
                                error="Тип билета: free, paid или vip")
    )


class CreateReviewSchema(Schema):
    """Валидация тела запроса POST /api/reviews."""

    event_id = fields.Int(
        required=True,
        error_messages={"required": "event_id обязателен"}
    )
    rating = fields.Int(
        required=True,
        validate=validate.Range(min=1, max=5, error="Оценка должна быть от 1 до 5"),
        error_messages={"required": "Оценка обязательна"}
    )
    text = fields.Str(
        validate=validate.Length(max=2000, error="Текст отзыва не более 2000 символов"),
        load_default=None
    )
