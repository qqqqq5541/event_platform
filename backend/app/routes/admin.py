"""
Маршруты администратора платформы.

GET  /api/admin/users             — список всех пользователей
PUT  /api/admin/users/<id>        — изменить роль / заблокировать
GET  /api/admin/events            — все мероприятия (очередь модерации)
PUT  /api/admin/events/<id>/moderate — одобрить / отклонить
GET  /api/admin/analytics         — общая статистика платформы
"""

import math
from flask import Blueprint, request, jsonify, g
from sqlalchemy import func

from app import db
from app.models.user import User
from app.models.event import Event
from app.models.ticket import Ticket
from app.models.review import Review
from app.utils.auth_helpers import roles_required

admin_bp = Blueprint("admin", __name__)


# ─────────────────────────────────────────────
# GET /api/admin/users
# ─────────────────────────────────────────────

@admin_bp.route("/users", methods=["GET"])
@roles_required("admin")
def list_users():
    """
    Список всех пользователей платформы.

    Query params:
      search   — поиск по имени / email
      role     — фильтр по роли
      page, per_page
    """
    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    except ValueError:
        page, per_page = 1, 20

    query = User.query

    search = request.args.get("search", "").strip()
    if search:
        from sqlalchemy import or_
        query = query.filter(
            or_(
                User.name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
            )
        )

    role = request.args.get("role", "").strip()
    if role:
        query = query.filter_by(role=role)

    query = query.order_by(User.created_at.desc())

    total = query.count()
    users = query.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "users":    [u.to_dict(include_private=True) for u in users],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    math.ceil(total / per_page) if total else 0,
    }), 200


# ─────────────────────────────────────────────
# PUT /api/admin/users/<id>
# ─────────────────────────────────────────────

@admin_bp.route("/users/<int:user_id>", methods=["PUT"])
@roles_required("admin")
def update_user(user_id):
    """
    Изменение пользователя администратором.
    Допустимые действия: смена роли, блокировка/разблокировка, смена подписки.

    Body (JSON): role, is_blocked, subscription
    """
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404

    # Администратор не может изменить сам себя (защита от самоблокировки)
    if user_id == g.current_user.id:
        return jsonify({"error": "Нельзя изменить собственный аккаунт"}), 403

    body = request.get_json(silent=True) or {}

    # Смена роли
    valid_roles = {"participant", "organizer", "admin"}
    if "role" in body:
        if body["role"] not in valid_roles:
            return jsonify({"error": f"Допустимые роли: {', '.join(valid_roles)}"}), 400
        user.role = body["role"]

    # Блокировка / разблокировка
    if "is_blocked" in body:
        if not isinstance(body["is_blocked"], bool):
            return jsonify({"error": "is_blocked должен быть boolean"}), 400
        user.is_blocked = body["is_blocked"]

    # Смена подписки
    valid_subs = {"free", "pro"}
    if "subscription" in body:
        if body["subscription"] not in valid_subs:
            return jsonify({"error": f"Допустимые подписки: {', '.join(valid_subs)}"}), 400
        user.subscription = body["subscription"]

    db.session.commit()

    action_parts = []
    if "role"         in body: action_parts.append(f"роль → {user.role}")
    if "is_blocked"   in body: action_parts.append("заблокирован" if user.is_blocked else "разблокирован")
    if "subscription" in body: action_parts.append(f"подписка → {user.subscription}")

    return jsonify({
        "message": f"Пользователь обновлён: {', '.join(action_parts)}",
        "user":    user.to_dict(include_private=True),
    }), 200


# ─────────────────────────────────────────────
# GET /api/admin/events
# ─────────────────────────────────────────────

@admin_bp.route("/events", methods=["GET"])
@roles_required("admin")
def list_events_admin():
    """
    Список всех мероприятий для модерации.
    По умолчанию возвращает только pending (очередь модерации).

    Query params: status, page, per_page
    """
    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    except ValueError:
        page, per_page = 1, 20

    # По умолчанию — очередь модерации
    status = request.args.get("status", "pending").strip()

    query = Event.query
    if status:
        query = query.filter_by(status=status)

    query = query.order_by(Event.created_at.asc())

    total  = query.count()
    events = query.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "events":   [e.to_dict(short=False) for e in events],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    math.ceil(total / per_page) if total else 0,
    }), 200


# ─────────────────────────────────────────────
# PUT /api/admin/events/<id>/moderate
# ─────────────────────────────────────────────

@admin_bp.route("/events/<int:event_id>/moderate", methods=["PUT"])
@roles_required("admin")
def moderate_event(event_id):
    """
    Модерация мероприятия: одобрить (published) или отклонить (rejected).

    Body (JSON): { action: "approve" | "reject", reason: "..." }
    """
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({"error": "Мероприятие не найдено"}), 404

    body   = request.get_json(silent=True) or {}
    action = body.get("action", "").strip()

    if action not in ("approve", "reject"):
        return jsonify({"error": "action должен быть 'approve' или 'reject'"}), 400

    event.status = "published" if action == "approve" else "rejected"
    db.session.commit()

    status_label = "опубликовано" if action == "approve" else "отклонено"
    return jsonify({
        "message": f"Мероприятие {status_label}",
        "event":   event.to_dict(),
    }), 200


# ─────────────────────────────────────────────
# GET /api/admin/analytics
# ─────────────────────────────────────────────

@admin_bp.route("/analytics", methods=["GET"])
@roles_required("admin")
def analytics():
    """
    Общая аналитика платформы.
    Возвращает ключевые метрики: пользователи, события, билеты, отзывы.
    """
    # Счётчики пользователей по ролям
    users_by_role = dict(
        db.session.query(User.role, func.count(User.id))
        .group_by(User.role)
        .all()
    )

    # Счётчики событий по статусам
    events_by_status = dict(
        db.session.query(Event.status, func.count(Event.id))
        .group_by(Event.status)
        .all()
    )

    # Счётчики билетов по типам
    tickets_by_type = dict(
        db.session.query(Ticket.ticket_type, func.count(Ticket.id))
        .group_by(Ticket.ticket_type)
        .all()
    )

    # Топ-5 мероприятий по просмотрам
    top_events = (
        Event.query
        .filter_by(status="published")
        .order_by(Event.views_count.desc())
        .limit(5)
        .all()
    )

    # Топ-5 городов по количеству событий
    top_cities = (
        db.session.query(Event.city, func.count(Event.id).label("count"))
        .filter(Event.status == "published", Event.city.isnot(None))
        .group_by(Event.city)
        .order_by(func.count(Event.id).desc())
        .limit(5)
        .all()
    )

    # Средний рейтинг платформы
    avg_rating = db.session.query(func.avg(Review.rating)).scalar()

    return jsonify({
        "users": {
            "total":      User.query.count(),
            "blocked":    User.query.filter_by(is_blocked=True).count(),
            "by_role":    users_by_role,
            "pro_count":  User.query.filter_by(subscription="pro").count(),
        },
        "events": {
            "total":      Event.query.count(),
            "by_status":  events_by_status,
            "total_views": db.session.query(func.sum(Event.views_count)).scalar() or 0,
        },
        "tickets": {
            "total":      Ticket.query.count(),
            "by_type":    tickets_by_type,
        },
        "reviews": {
            "total":        Review.query.count(),
            "hidden":       Review.query.filter_by(is_visible=False).count(),
            "avg_rating":   round(float(avg_rating), 2) if avg_rating else None,
        },
        "top_events": [
            {"id": e.id, "title": e.title, "views": e.views_count}
            for e in top_events
        ],
        "top_cities": [
            {"city": city, "events_count": count}
            for city, count in top_cities
        ],
    }), 200


# ─────────────────────────────────────────────
# GET /api/admin/reviews  — скрытие/восстановление отзыва
# ─────────────────────────────────────────────

@admin_bp.route("/reviews/<int:review_id>/visibility", methods=["PUT"])
@roles_required("admin")
def toggle_review_visibility(review_id):
    """
    Скрыть или показать отзыв.
    Body (JSON): { is_visible: true | false }
    """
    review = db.session.get(Review, review_id)
    if review is None:
        return jsonify({"error": "Отзыв не найден"}), 404

    body = request.get_json(silent=True) or {}
    if "is_visible" not in body:
        return jsonify({"error": "Поле is_visible обязательно"}), 400

    review.is_visible = bool(body["is_visible"])
    db.session.commit()

    action = "восстановлен" if review.is_visible else "скрыт"
    return jsonify({
        "message":    f"Отзыв {action}",
        "review":     review.to_dict(),
    }), 200
