"""
Marshmallow-схемы для валидации данных пользователя.
"""

from marshmallow import Schema, fields, validate, validates, ValidationError


class RegisterSchema(Schema):
    """Валидация тела запроса POST /api/auth/register."""

    email = fields.Email(
        required=True,
        error_messages={"required": "Email обязателен", "invalid": "Некорректный email"}
    )
    password = fields.Str(
        required=True,
        validate=validate.Length(min=6, error="Пароль должен быть не менее 6 символов"),
        error_messages={"required": "Пароль обязателен"},
        load_only=True   # Никогда не сериализуем пароль обратно
    )
    name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=128,
                                 error="Имя должно быть от 2 до 128 символов"),
        error_messages={"required": "Имя обязательно"}
    )
    # Роль при регистрации: только participant или organizer
    role = fields.Str(
        load_default="participant",
        validate=validate.OneOf(
            ["participant", "organizer"],
            error="Роль должна быть participant или organizer"
        )
    )


class LoginSchema(Schema):
    """Валидация тела запроса POST /api/auth/login."""

    email = fields.Email(
        required=True,
        error_messages={"required": "Email обязателен"}
    )
    password = fields.Str(
        required=True,
        load_only=True,
        error_messages={"required": "Пароль обязателен"}
    )


class UpdateProfileSchema(Schema):
    """Валидация тела запроса PUT /api/users/profile."""

    name = fields.Str(
        validate=validate.Length(min=2, max=128)
    )
    city       = fields.Str(validate=validate.Length(max=128))
    bio        = fields.Str(validate=validate.Length(max=1000))
    avatar_url = fields.Url(allow_none=True)
