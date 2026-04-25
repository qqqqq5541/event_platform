"""
Маршруты мероприятий.

GET    /api/events           — лента с фильтрами и рекомендациями
POST   /api/events           — создать мероприятие (organizer/admin)
GET    /api/events/tags      — список всех тегов
GET    /api/events/<id>      — карточка мероприятия
PUT    /api/events/<id>      — обновить мероприятие
DELETE /api/events/<id>      — удалить мероприятие
POST   /api/events/<id>/favourite    — добавить/убрать из избранного
GET    /api/events/<id>/favourite    — статус избранного
"""

from flask import Blueprint, request, jsonify, g
from marshmallow import ValidationError
from sqlalchemy import or_

from app import db
from app.models.event import Event
from app.models.tag import Tag, event_tags
from app.models.user import User
from app.schemas.event_schema import CreateEventSchema, UpdateEventSchema
from app.utils.auth_helpers import jwt_required, jwt_optional, roles_required
from app.utils.recommendations import get_recommended_events

events_bp = Blueprint("events", __name__)

create_schema = CreateEventSchema()
update_schema = UpdateEventSchema()


# ─────────────────────────────────────────────
# GET /api/events  — лента
# ─────────────────────────────────────────────

@events_bp.route("/", methods=["GET"])
@jwt_optional
def list_events():
    """
    Лента мероприятий с фильтрацией и пагинацией.

    Query params:
      tags      — ID тегов через запятую: ?tags=1,2,3
      city      — фильтр по городу: ?city=Москва
      date_from — начало диапазона дат: ?date_from=2026-01-01
      date_to   — конец диапазона дат: ?date_to=2026-12-31
      search    — поиск по названию/описанию
      is_paid   — фильтр по типу: ?is_paid=true|false
      status    — только для admin: ?status=pending
      page      — номер страницы (default: 1)
      per_page  — элементов на странице (default: 12, max: 50)

    Returns:
      { events, total, page, per_page, pages }
    """
    current_user = g.current_user

    # --- Пагинация ---
    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 12))))
    except ValueError:
        page, per_page = 1, 12

    # --- Базовый запрос: видимость зависит от роли ---
    query = Event.query

    if current_user and current_user.role == "admin":
        # Администратор видит все мероприятия
        status_filter = request.args.get("status")
        if status_filter:
            query = query.filter(Event.status == status_filter)
    elif current_user and current_user.role == "organizer":
        # Организатор видит published + свои draft/pending
        query = query.filter(
            or_(
                Event.status == "published",
                Event.organizer_id == current_user.id
            )
        )
    else:
        # Гости и участники видят только опубликованные
        query = query.filter(Event.status == "published")

    # --- Фильтры ---
    # По тегам (событие должно содержать хотя бы один из указанных тегов)
    tags_param = request.args.get("tags", "").strip()
    if tags_param:
        try:
            tag_ids = [int(t) for t in tags_param.split(",") if t.strip()]
            if tag_ids:
                query = query.filter(
                    Event.tags.any(Tag.id.in_(tag_ids))
                )
        except ValueError:
            pass

    # По городу (нечувствительно к регистру)
    city = request.args.get("city", "").strip()
    if city:
        query = query.filter(Event.city.ilike(f"%{city}%"))

    # По диапазону дат
    date_from = request.args.get("date_from", "").strip()
    if date_from:
        try:
            from datetime import datetime
            query = query.filter(Event.date >= datetime.fromisoformat(date_from))
        except ValueError:
            pass

    date_to = request.args.get("date_to", "").strip()
    if date_to:
        try:
            from datetime import datetime
            query = query.filter(Event.date <= datetime.fromisoformat(date_to))
        except ValueError:
            pass

    # По типу оплаты
    is_paid_param = request.args.get("is_paid", "").strip().lower()
    if is_paid_param in ("true", "false"):
        query = query.filter(Event.is_paid == (is_paid_param == "true"))

    # Полнотекстовый поиск по названию и описанию
    search = request.args.get("search", "").strip()
    if search:
        query = query.filter(
            or_(
                Event.title.ilike(f"%{search}%"),
                Event.description.ilike(f"%{search}%")
            )
        )

    # --- Подсчёт total до пагинации ---
    total = query.count()

    # --- Сортировка и рекомендации ---
    if current_user and current_user.tags:
        # Для авторизованных с тегами — персонализированные рекомендации
        all_events = get_recommended_events(current_user, query)
        # Ручная пагинация после сортировки в Python
        start = (page - 1) * per_page
        events = all_events[start:start + per_page]
    else:
        # Без тегов — сортировка по дате
        events = (query
                  .order_by(Event.date.asc())
                  .offset((page - 1) * per_page)
                  .limit(per_page)
                  .all())

    import math
    return jsonify({
        "events":   [e.to_dict(short=True) for e in events],
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    math.ceil(total / per_page) if total else 0,
    }), 200


# ─────────────────────────────────────────────
# GET /api/events/tags  — справочник тегов
# ─────────────────────────────────────────────

@events_bp.route("/tags", methods=["GET"])
def list_tags():
    """Возвращает полный список тегов платформы."""
    tags = Tag.query.order_by(Tag.name).all()
    return jsonify({"tags": [t.to_dict() for t in tags]}), 200


# ─────────────────────────────────────────────
# POST /api/events  — создать мероприятие
# ─────────────────────────────────────────────

@events_bp.route("/", methods=["POST"])
@roles_required("organizer", "admin")
def create_event():
    """
    Создание нового мероприятия.

    Freemium-ограничения для free-организаторов:
      - is_paid = false (нельзя создавать платные)
      - max_participants ≤ 100

    Новое мероприятие получает статус 'pending' (ожидает модерации).
    Администратор может сразу указать любой статус.
    """
    try:
        data = create_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    organizer = g.current_user

    # --- Проверка Freemium-ограничений ---
    if organizer.role == "organizer" and organizer.subscription == "free":
        if data.get("is_paid"):
            return jsonify({
                "error": "Платные мероприятия доступны только на тарифе Pro"
            }), 403
        max_p = data.get("max_participants")
        if max_p and max_p > 100:
            return jsonify({
                "error": "На тарифе Free лимит участников не может превышать 100"
            }), 403

    # --- Создаём мероприятие ---
    event = Event(
        title            = data["title"],
        description      = data.get("description"),
        city             = data.get("city"),
        location         = data.get("location"),
        cover_url        = data.get("cover_url"),
        date             = data["date"],
        max_participants = data.get("max_participants"),
        is_paid          = data.get("is_paid", False),
        organizer_id     = organizer.id,
        # Администратор может передать status явно, иначе pending
        status           = "pending",
    )

    # Привязываем теги
    tag_ids = data.get("tag_ids", [])
    if tag_ids:
        tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
        event.tags = tags

    db.session.add(event)
    db.session.commit()

    return jsonify({
        "message": "Мероприятие создано и отправлено на модерацию",
        "event":   event.to_dict(),
    }), 201


# ─────────────────────────────────────────────
# GET /api/events/<id>  — карточка мероприятия
# ─────────────────────────────────────────────

@events_bp.route("/<int:event_id>", methods=["GET"])
@jwt_optional
def get_event(event_id):
    """
    Возвращает полную карточку мероприятия.
    Гости видят только published.
    Организатор видит своё мероприятие в любом статусе.
    Администратор видит любое.

    Каждый просмотр увеличивает views_count на 1.
    """
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({"error": "Мероприятие не найдено"}), 404

    current_user = g.current_user

    # Проверяем доступ
    if event.status != "published":
        if current_user is None:
            return jsonify({"error": "Мероприятие не найдено"}), 404
        if current_user.role == "admin":
            pass  # Администратор видит всё
        elif current_user.role == "organizer" and event.organizer_id == current_user.id:
            pass  # Организатор видит своё
        else:
            return jsonify({"error": "Мероприятие не найдено"}), 404

    # Увеличиваем счётчик просмотров (только для published)
    if event.status == "published":
        event.views_count += 1
        db.session.commit()

    # Признак "в избранном" для текущего пользователя
    is_favourite = False
    if current_user:
        is_favourite = current_user.favourite_events.filter_by(id=event_id).first() is not None

    data = event.to_dict(short=False)
    data["is_favourite"] = is_favourite

    return jsonify({"event": data}), 200


# ─────────────────────────────────────────────
# PUT /api/events/<id>  — обновить
# ─────────────────────────────────────────────

@events_bp.route("/<int:event_id>", methods=["PUT"])
@jwt_required
def update_event(event_id):
    """
    Обновление мероприятия.
    Организатор может редактировать только своё мероприятие.
    Администратор может редактировать любое и менять статус.
    """
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({"error": "Мероприятие не найдено"}), 404

    current_user = g.current_user

    # Проверка прав доступа
    is_admin     = current_user.role == "admin"
    is_own_event = (current_user.role == "organizer" and
                    event.organizer_id == current_user.id)

    if not (is_admin or is_own_event):
        return jsonify({"error": "Недостаточно прав для редактирования"}), 403

    try:
        data = update_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    # Freemium-проверки при обновлении
    if is_own_event and current_user.subscription == "free":
        if data.get("is_paid"):
            return jsonify({
                "error": "Платные мероприятия доступны только на тарифе Pro"
            }), 403
        max_p = data.get("max_participants")
        if max_p and max_p > 100:
            return jsonify({
                "error": "На тарифе Free лимит участников не может превышать 100"
            }), 403

    # Только администратор может менять статус
    if "status" in data and not is_admin:
        return jsonify({"error": "Изменение статуса доступно только администратору"}), 403

    # Применяем изменения
    for field in ("title", "description", "city", "location",
                  "cover_url", "date", "max_participants", "is_paid"):
        if field in data:
            setattr(event, field, data[field])

    if "status" in data and is_admin:
        event.status = data["status"]

    # Обновляем теги
    if "tag_ids" in data:
        tags = Tag.query.filter(Tag.id.in_(data["tag_ids"])).all()
        event.tags = tags

    # При редактировании организатором — снова на модерацию,
    # если мероприятие было published
    if is_own_event and event.status == "published":
        event.status = "pending"

    db.session.commit()

    return jsonify({
        "message": "Мероприятие обновлено",
        "event":   event.to_dict(),
    }), 200


# ─────────────────────────────────────────────
# DELETE /api/events/<id>  — удалить
# ─────────────────────────────────────────────

@events_bp.route("/<int:event_id>", methods=["DELETE"])
@jwt_required
def delete_event(event_id):
    """
    Удаление мероприятия.
    Организатор может удалять только свои.
    Администратор — любые.
    """
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({"error": "Мероприятие не найдено"}), 404

    current_user = g.current_user
    is_admin     = current_user.role == "admin"
    is_own_event = (current_user.role == "organizer" and
                    event.organizer_id == current_user.id)

    if not (is_admin or is_own_event):
        return jsonify({"error": "Недостаточно прав для удаления"}), 403

    db.session.delete(event)
    db.session.commit()

    return jsonify({"message": "Мероприятие удалено"}), 200


# ─────────────────────────────────────────────
# POST /api/events/<id>/favourite  — избранное
# ─────────────────────────────────────────────

@events_bp.route("/<int:event_id>/favourite", methods=["POST"])
@jwt_required
def toggle_favourite(event_id):
    """
    Добавляет мероприятие в избранное или убирает из него (toggle).
    Доступно только авторизованным пользователям.
    """
    event = db.session.get(Event, event_id)
    if event is None or event.status != "published":
        return jsonify({"error": "Мероприятие не найдено"}), 404

    user = g.current_user
    already_fav = user.favourite_events.filter_by(id=event_id).first()

    if already_fav:
        user.favourite_events.remove(event)
        db.session.commit()
        return jsonify({"is_favourite": False, "message": "Убрано из избранного"}), 200
    else:
        user.favourite_events.append(event)
        db.session.commit()
        return jsonify({"is_favourite": True, "message": "Добавлено в избранное"}), 200


# ─────────────────────────────────────────────
# GET /api/events/<id>/favourite  — статус избранного
# ─────────────────────────────────────────────

@events_bp.route("/<int:event_id>/favourite", methods=["GET"])
@jwt_required
def get_favourite_status(event_id):
    """Возвращает, добавлено ли мероприятие в избранное текущим пользователем."""
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({"error": "Мероприятие не найдено"}), 404

    is_fav = g.current_user.favourite_events.filter_by(id=event_id).first() is not None
    return jsonify({"is_favourite": is_fav}), 200
