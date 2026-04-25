"""
Маршруты билетов.

POST /api/tickets/buy    — купить/взять билет на мероприятие
GET  /api/tickets/my     — мои билеты (история посещений)
"""

import uuid
from flask import Blueprint, request, jsonify, g
from marshmallow import ValidationError

from app import db
from app.models.event import Event
from app.models.ticket import Ticket
from app.schemas.ticket_schema import BuyTicketSchema
from app.utils.auth_helpers import jwt_required

tickets_bp = Blueprint("tickets", __name__)

buy_schema = BuyTicketSchema()


# ─────────────────────────────────────────────
# POST /api/tickets/buy
# ─────────────────────────────────────────────

@tickets_bp.route("/buy", methods=["POST"])
@jwt_required
def buy_ticket():
    """
    Получение билета на мероприятие.

    Правила:
    - Мероприятие должно быть published
    - Нельзя взять билет дважды на одно мероприятие
    - Платный билет можно взять только если мероприятие is_paid
    - Freemium: нельзя превысить лимит max_participants
    - Pro-организатор может взять билет на любое платное

    Body (JSON): event_id, ticket_type (free|paid|vip)

    Returns:
      201 — { ticket }
      400 — ошибки валидации / бизнес-логика
      404 — мероприятие не найдено
    """
    try:
        data = buy_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"error": "Ошибка валидации", "details": err.messages}), 400

    event = db.session.get(Event, data["event_id"])
    if event is None or event.status != "published":
        return jsonify({"error": "Мероприятие не найдено"}), 404

    user = g.current_user

    # Проверяем: уже есть билет?
    existing = Ticket.query.filter_by(
        event_id=event.id, user_id=user.id
    ).first()
    if existing:
        return jsonify({"error": "Вы уже зарегистрированы на это мероприятие"}), 409

    # Проверяем лимит участников
    if event.max_participants is not None:
        current_count = Ticket.query.filter_by(event_id=event.id).count()
        if current_count >= event.max_participants:
            return jsonify({"error": "Все места уже заняты"}), 409

    # Проверяем тип билета
    ticket_type = data.get("ticket_type", "free")
    if ticket_type in ("paid", "vip") and not event.is_paid:
        return jsonify({"error": "Это мероприятие бесплатное — выберите тип 'free'"}), 400
    if ticket_type == "free" and event.is_paid:
        # Разрешаем взять бесплатный билет на платное — это "промо" билет
        pass

    # Определяем цену (упрощённо: берём из типа)
    price_map = {"free": 0, "paid": 500, "vip": 1500}
    price = price_map.get(ticket_type, 0) if event.is_paid else 0

    ticket = Ticket(
        event_id    = event.id,
        user_id     = user.id,
        ticket_type = ticket_type,
        price       = price,
        code        = str(uuid.uuid4()).replace("-", "")[:16].upper(),
    )

    db.session.add(ticket)
    db.session.commit()

    return jsonify({
        "message": "Билет успешно получен",
        "ticket":  ticket.to_dict(),
    }), 201


# ─────────────────────────────────────────────
# GET /api/tickets/my
# ─────────────────────────────────────────────

@tickets_bp.route("/my", methods=["GET"])
@jwt_required
def my_tickets():
    """
    Список билетов текущего пользователя (история посещений).

    Query params:
      page     — номер страницы (default: 1)
      per_page — элементов на странице (default: 10)

    Returns:
      { tickets, total, page, per_page, pages }
    """
    import math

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
