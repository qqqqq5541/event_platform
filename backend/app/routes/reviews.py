"""
Маршруты отзывов.

POST /api/reviews           — оставить отзыв
GET  /api/reviews/<event_id>— отзывы на мероприятие
DELETE /api/reviews/<id>    — удалить отзыв (автор или admin)
"""

import math
from flask import Blueprint, request, jsonify, g
from marshmallow import ValidationError

from app import db
from app.models.event import Event
from app.models.ticket import Ticket
from app.models.review import Review
from app.schemas.ticket_schema import CreateReviewSchema
from app.utils.auth_helpers import jwt_required, jwt_optional

reviews_bp = Blueprint("reviews", __name__)

review_schema = CreateReviewSchema()


# ─────────────────────────────────────────────
# POST /api/reviews
# ─────────────────────────────────────────────

@reviews_bp.route("/", methods=["POST"])
@jwt_required
def create_review():
    """
    Оставить отзыв о мероприятии.

    Правила:
    - Пользователь должен иметь билет на это мероприятие
    - Один пользователь — один отзыв на одно мероприятие
    - Мероприятие должно быть published

    Body (JSON): event_id, rating (1–5), text (опционально)
    """
    try:
        data = review_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    event = db.session.get(Event, data["event_id"])
    if event is None or event.status != "published":
        return jsonify({"error": "Мероприятие не найдено"}), 404

    user = g.current_user

    # Проверяем: есть ли билет у пользователя
    ticket = Ticket.query.filter_by(event_id=event.id, user_id=user.id).first()
    if ticket is None:
        return jsonify({
            "error": "Оставить отзыв можно только если вы зарегистрированы на мероприятие"
        }), 403

    # Проверяем: уже есть отзыв?
    existing = Review.query.filter_by(event_id=event.id, user_id=user.id).first()
    if existing:
        return jsonify({"error": "Вы уже оставляли отзыв на это мероприятие"}), 409

    review = Review(
        event_id = event.id,
        user_id  = user.id,
        rating   = data["rating"],
        text     = data.get("text"),
    )

    db.session.add(review)
    db.session.commit()

    return jsonify({
        "message": "Отзыв опубликован",
        "review":  review.to_dict(),
    }), 201


# ─────────────────────────────────────────────
# GET /api/reviews/<event_id>
# ─────────────────────────────────────────────

@reviews_bp.route("/<int:event_id>", methods=["GET"])
@jwt_optional
def get_reviews(event_id):
    """
    Список отзывов о мероприятии.
    Возвращает только видимые отзывы (is_visible=True),
    если запрашивает не администратор.

    Query params: page, per_page
    """
    event = db.session.get(Event, event_id)
    if event is None or event.status != "published":
        return jsonify({"error": "Мероприятие не найдено"}), 404

    try:
        page     = max(1, int(request.args.get("page",     1)))
        per_page = min(50, max(1, int(request.args.get("per_page", 10))))
    except ValueError:
        page, per_page = 1, 10

    query = Review.query.filter_by(event_id=event_id)

    # Администратор видит все отзывы, остальные — только видимые
    current_user = g.current_user
    if not (current_user and current_user.role == "admin"):
        query = query.filter_by(is_visible=True)

    query = query.order_by(Review.created_at.desc())

    total   = query.count()
    reviews = query.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "reviews":        [r.to_dict() for r in reviews],
        "total":          total,
        "page":           page,
        "per_page":       per_page,
        "pages":          math.ceil(total / per_page) if total else 0,
        "average_rating": event.average_rating,
    }), 200


# ─────────────────────────────────────────────
# DELETE /api/reviews/<id>
# ─────────────────────────────────────────────

@reviews_bp.route("/<int:review_id>", methods=["DELETE"])
@jwt_required
def delete_review(review_id):
    """
    Удаление отзыва.
    Автор может удалить свой отзыв.
    Администратор может удалить любой.
    """
    review = db.session.get(Review, review_id)
    if review is None:
        return jsonify({"error": "Отзыв не найден"}), 404

    user = g.current_user
    is_author = review.user_id == user.id
    is_admin  = user.role == "admin"

    if not (is_author or is_admin):
        return jsonify({"error": "Недостаточно прав"}), 403

    db.session.delete(review)
    db.session.commit()

    return jsonify({"message": "Отзыв удалён"}), 200
