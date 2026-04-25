"""
Маршруты профиля пользователя.

GET  /api/users/profile      — получить профиль
PUT  /api/users/profile      — обновить профиль
PUT  /api/users/tags         — обновить теги предпочтений
GET  /api/users/favourites   — избранные мероприятия
GET  /api/users/history      — история посещений (купленные билеты)
GET  /api/users/my-events    — мероприятия организатора
"""

import math
from flask import Blueprint, request, jsonify, g
from marshmallow import ValidationError

from app import db
from app.models.tag import Tag
from app.models.ticket import Ticket
from app.schemas.user_schema import UpdateProfileSchema
from app.utils.auth_helpers import jwt_required

users_bp = Blueprint("users", __name__)

profile_schema = UpdateProfileSchema()


# ─────────────────────────────────────────────
# GET /api/users/profile
# ─────────────────────────────────────────────

@users_bp.route("/profile", methods=["GET"])
@jwt_required
def get_profile():
    """Возвращает полный профиль текущего пользователя."""
    return jsonify({"user": g.current_user.to_dict(include_private=True)}), 200


# ─────────────────────────────────────────────
# PUT /api/users/profile
# ─────────────────────────────────────────────

@users_bp.route("/profile", methods=["PUT"])
@jwt_required
def update_profile():
    """
    Обновление профиля пользователя.
    Допустимые поля: name, city, bio, avatar_url.
    Email и role изменить через этот эндпоинт нельзя.
    """
    try:
        data = profile_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    if not data:
        return jsonify({"error": "Нет данных для обновления"}), 400

    user = g.current_user
    for field in ("name", "city", "bio", "avatar_url"):
        if field in data:
            setattr(user, field, data[field])

    db.session.commit()
    return jsonify({
        "message": "Профиль обновлён",
        "user":    user.to_dict(include_private=True),
    }), 200


# ─────────────────────────────────────────────
# PUT /api/users/tags
# ─────────────────────────────────────────────

@users_bp.route("/tags", methods=["PUT"])
@jwt_required
def update_tags():
    """
    Обновление тегов предпочтений пользователя.
    Полностью заменяет текущий список тегов.

    Body (JSON): { tag_ids: [1, 3, 7] }
    """
    body = request.get_json(silent=True) or {}
    tag_ids = body.get("tag_ids")

    if tag_ids is None:
        return jsonify({"error": "Поле tag_ids обязательно"}), 400

    if not isinstance(tag_ids, list):
        return jsonify({"error": "tag_ids должен быть массивом"}), 400

    # Проверяем что все ID существуют
    if tag_ids:
        tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
        if len(tags) != len(set(tag_ids)):
            return jsonify({"error": "Один или несколько тегов не найдены"}), 400
    else:
        tags = []

    user = g.current_user
    user.tags = tags
    db.session.commit()

    return jsonify({
        "message": "Теги предпочтений обновлены",
        "tags":    [t.to_dict() for t in tags],
    }), 200


# ─────────────────────────────────────────────
# GET /api/users/favourites
# ─────────────────────────────────────────────

@users_bp.route("/favourites", methods=["GET"])
@jwt_required
def get_favourites():
    """
    Список избранных мероприятий пользователя.
    Возвращает только опубликованные (published) мероприятия.
    """
    from app.models.event import Event

    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 12))))
    except ValueError:
        page, per_page = 1, 12

    user = g.current_user

    # Фильтруем только опубликованные избранные
    query = (user.favourite_events
             .filter(Event.status == "published")
             .order_by(Event.date.asc()))

    total  = query.count()
    events = query.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "events":   [e.to_dict(short=True) for e in events],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    math.ceil(total / per_page) if total else 0,
    }), 200


# ─────────────────────────────────────────────
# GET /api/users/history
# ─────────────────────────────────────────────

@users_bp.route("/history", methods=["GET"])
@jwt_required
def get_history():
    """
    История посещений: все мероприятия, на которые пользователь
    получил билеты. Сортировка: дата покупки по убыванию.
    """
    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 10))))
    except ValueError:
        page, per_page = 1, 10

    user = g.current_user

    query = (Ticket.query
             .filter_by(user_id=user.id)
             .order_by(Ticket.purchased_at.desc()))

    total   = query.count()
    tickets = query.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "tickets":  [t.to_dict() for t in tickets],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    math.ceil(total / per_page) if total else 0,
    }), 200


# ─────────────────────────────────────────────
# GET /api/users/my-events
# ─────────────────────────────────────────────

@users_bp.route("/my-events", methods=["GET"])
@jwt_required
def get_my_events():
    """
    Мероприятия, созданные текущим организатором.
    Доступно только для organizer и admin.

    Query params: status (draft|pending|published|rejected), page, per_page
    """
    from app.models.event import Event

    user = g.current_user
    if user.role not in ("organizer", "admin"):
        return jsonify({"error": "Доступно только организаторам"}), 403

    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 12))))
    except ValueError:
        page, per_page = 1, 12

    query = Event.query.filter_by(organizer_id=user.id)

    # Фильтр по статусу
    status = request.args.get("status", "").strip()
    if status:
        query = query.filter_by(status=status)

    query = query.order_by(Event.created_at.desc())

    total  = query.count()
    events = query.offset((page - 1) * per_page).limit(per_page).all()

    # Для каждого события добавляем статистику
    result = []
    for e in events:
        data = e.to_dict(short=True)
        data["stats"] = {
            "tickets_sold": e.participants_count,
            "views":        e.views_count,
            "avg_rating":   e.average_rating,
        }
        result.append(data)

    return jsonify({
        "events":   result,
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    math.ceil(total / per_page) if total else 0,
    }), 200
