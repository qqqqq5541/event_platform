"""
Вспомогательные функции для работы с JWT-токенами.
Содержит: encode/decode токена, декоратор @jwt_required, @roles_required.
"""

import jwt
from functools import wraps
from datetime import datetime, timedelta, timezone

from flask import current_app, request, jsonify, g


# ─────────────────────────────────────────────
# Кодирование / декодирование токена
# ─────────────────────────────────────────────

def encode_token(user_id: int, role: str) -> str:
    """
    Создаёт JWT-токен для пользователя.
    Payload: sub (user_id), role, iat, exp.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub":  str(user_id),   # PyJWT 2.x требует sub как строку
        "role": role,
        "iat":  now,
        "exp":  now + timedelta(seconds=current_app.config["JWT_EXPIRATION_SECONDS"]),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def decode_token(token: str) -> dict:
    """
    Декодирует JWT-токен. Выбрасывает исключения PyJWT при ошибках.
    """
    return jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])


def _extract_token() -> str | None:
    """Извлекает Bearer-токен из заголовка Authorization."""
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:]
    return None


# ─────────────────────────────────────────────
# Декораторы для защиты маршрутов
# ───────────────────────────────��─────────────

def jwt_required(f):
    """
    Декоратор: требует валидный JWT.
    После проверки кладёт объект User в flask.g.current_user.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = _extract_token()
        if not token:
            return jsonify({"error": "Токен не передан"}), 401

        try:
            payload = decode_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Токен истёк, войдите снова"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Недействительный токен"}), 401

        from app.models.user import User
        from app import db

        user = db.session.get(User, int(payload["sub"]))
        if user is None:
            return jsonify({"error": "Пользователь не найден"}), 401
        if user.is_blocked:
            return jsonify({"error": "Аккаунт заблокирован"}), 403

        g.current_user = user
        return f(*args, **kwargs)

    return decorated


def jwt_optional(f):
    """
    Декоратор: токен необязателен.
    Если токен передан и валиден — кладёт User в g.current_user.
    Если не передан или невалиден — g.current_user = None.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        g.current_user = None
        token = _extract_token()
        if token:
            try:
                payload = decode_token(token)
                from app.models.user import User
                from app import db
                user = db.session.get(User, int(payload["sub"]))
                if user and not user.is_blocked:
                    g.current_user = user
            except jwt.InvalidTokenError:
                pass  # Невалидный токен — просто игнорируем
        return f(*args, **kwargs)

    return decorated


def roles_required(*roles):
    """
    Декоратор: требует jwt_required + конкретную роль.
    Пример: @roles_required('organizer', 'admin')
    """
    def decorator(f):
        @wraps(f)
        @jwt_required
        def decorated(*args, **kwargs):
            if g.current_user.role not in roles:
                return jsonify({"error": "Недостаточно прав"}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator
