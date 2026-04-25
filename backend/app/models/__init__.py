"""
Пакет моделей SQLAlchemy.
Импортируем все модели здесь, чтобы Flask-Migrate видел все таблицы
при генерации миграций.
"""

from app.models.tag    import Tag, user_tags, event_tags, favourites  # noqa: F401
from app.models.user   import User    # noqa: F401
from app.models.event  import Event   # noqa: F401
from app.models.ticket import Ticket  # noqa: F401
from app.models.review import Review  # noqa: F401
