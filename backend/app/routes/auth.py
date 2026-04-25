"""
Маршруты аутентификации.

POST /api/auth/register  — регистрация нового пользователя
POST /api/auth/login     — вход, получение JWT-токена
POST /api/auth/logout    — выход (клиент удаляет токен)
GET  /api/auth/me        — данные текущего пользователя по токену
"""

from flask import Blueprint, request, jsonify, g
from marshmallow import ValidationError

from app import db
from app.models.user import User
from app.schemas.user_schema import RegisterSchema, LoginSchema
from app.utils.auth_helpers import encode_token, jwt_required

auth_bp = Blueprint("auth", __name__)

# Экземпляры схем (переиспользуем между запросами)
register_schema = RegisterSchema()
login_schema    = LoginSchema()


# ─────────────────────────────────────────────
# POST /api/auth/register
# ─────────────────────────────────────────────

@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Регистрация нового пользователя.

    Body (JSON):
      email, password, name, role (participant|organizer, опционально)

    Returns:
      201 — { token, user }
      400 — ошибки валидации
      409 — email уже занят
    """
    # Валидация входных данных через Marshmallow
    try:
        data = register_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    # Проверяем уникальность email
    if User.query.filter_by(email=data["email"].lower()).first():
        return jsonify({"error": "Пользователь с таким email уже существует"}), 409

    # Создаём пользователя
    user = User(
        email=data["email"].lower(),
        name=data["name"],
        role=data.get("role", "participant"),
    )
    user.set_password(data["password"])

    db.session.add(user)
    db.session.commit()

    # Выдаём JWT
    token = encode_token(user.id, user.role)

    return jsonify({
        "token": token,
        "user":  user.to_dict(include_private=True),
    }), 201


# ─────────────────────────────────────────────
# POST /api/auth/login
# ─────────────────────────────────────────────

@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Вход пользователя.

    Body (JSON): email, password

    Returns:
      200 — { token, user }
      400 — ошибки валидации
      401 — неверный email или пароль
      403 — аккаунт заблокирован
    """
    try:
        data = login_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    # Ищем пользователя по email (нечувствительно к регистру)
    user = User.query.filter_by(email=data["email"].lower()).first()

    # Намеренно одно и то же сообщение об ошибке, чтобы не раскрывать,
    # существует ли аккаунт с таким email
    if user is None or not user.check_password(data["password"]):
        return jsonify({"error": "Неверный email или пароль"}), 401

    if user.is_blocked:
        return jsonify({"error": "Аккаунт заблокирован. Обратитесь к администратору"}), 403

    token = encode_token(user.id, user.role)

    return jsonify({
        "token": token,
        "user":  user.to_dict(include_private=True),
    }), 200


# ─────────────────────────────────────────────
# POST /api/auth/logout
# ─────────────────────────────────────────────

@auth_bp.route("/logout", methods=["POST"])
@jwt_required
def logout():
    """
    Выход пользователя.

    JWT stateless — реальная инвалидация токена на сервере не реализована.
    Клиент должен удалить токен из localStorage.
    Эндпоинт защищён @jwt_required, чтобы убедиться что токен ещё валиден.

    Returns:
      200 — { message }
      401 — токен отсутствует или недействителен
    """
    return jsonify({"message": "Вы успешно вышли из системы"}), 200


# ─────────────────────────────────────────────
# GET /api/auth/me
# ─────────────────────────────────────────────

@auth_bp.route("/me", methods=["GET"])
@jwt_required
def me():
    """
    Возвращает данные текущего авторизованного пользователя.
    Используется фронтендом при старте приложения для восстановления сессии.

    Returns:
      200 — { user }
      401 — токен отсутствует или недействителен
    """
    user = g.current_user
    return jsonify({"user": user.to_dict(include_private=True)}), 200
