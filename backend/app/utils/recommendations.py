"""
Алгоритм персонализированных рекомендаций мероприятий.

Алгоритм:
  1. Получаем теги предпочтений пользователя
  2. Считаем количество совпадающих тегов для каждого мероприятия
  3. Pro-мероприятия (организатор с подпиской pro) получают буст x1.2
  4. Сортировка: score убывает → дата возрастает
"""

from app.models.tag import event_tags


def get_recommended_events(user, base_query) -> list:
    """
    Сортирует queryset мероприятий по релевантности для пользователя.

    Аргументы:
        user       — объект User с полем tags (список предпочтений)
        base_query — SQLAlchemy Query с уже применёнными фильтрами

    Возвращает: список объектов Event, отсортированный по релевантности.
    """
    user_tag_ids = {tag.id for tag in user.tags} if user and user.tags else set()

    # Без тегов — просто сортировка по дате
    if not user_tag_ids:
        from app.models.event import Event
        return base_query.order_by(Event.date.asc()).all()

    # Загружаем все события сразу (tags уже eager-loaded через lazy="subquery")
    events = base_query.all()

    def sort_key(event):
        # Считаем совпадения тегов
        event_tag_ids = {tag.id for tag in event.tags}
        match_count = len(event_tag_ids & user_tag_ids)

        # Буст x1.2 для Pro-организатора
        is_pro = (event.organizer is not None and
                  event.organizer.subscription == "pro")
        score = match_count * (1.2 if is_pro else 1.0)

        # Возвращаем кортеж для сортировки:
        # (-score, date) → сначала наибольший score, затем ближайшая дата
        return (-score, event.date)

    events.sort(key=sort_key)
    return events
