"""
Фабрика приложения Flask.
Инициализирует все расширения и регистрирует blueprints.
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_cors import CORS

# Глобальные экземпляры расширений (без привязки к приложению)
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()


def create_app(config_name="development"):
    """
    Фабричная функция для создания Flask-приложения.
    Принимает имя конфигурации: 'development' или 'production'.
    """
    app = Flask(__name__)

    # --- Загрузка конфигурации ---
    from app.config import config_map
    app.config.from_object(config_map[config_name])

    # --- Инициализация расширений ---
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # CORS: разрешаем запросы только с фронтенда Vue (порт 5173)
    CORS(app, resources={r"/api/*": {"origins": "http://localhost:5173"}},
         supports_credentials=True)

    # --- Импорт моделей для Flask-Migrate (все модели должны быть видны) ---
    from app.models import (  # noqa: F401
        Tag, user_tags, event_tags, favourites,
        User, Event, Ticket, Review
    )

    # --- Регистрация blueprints (маршруты) ---
    from app.routes.auth import auth_bp
    from app.routes.events import events_bp
    from app.routes.tickets import tickets_bp
    from app.routes.reviews import reviews_bp
    from app.routes.users import users_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(events_bp, url_prefix="/api/events")
    app.register_blueprint(tickets_bp, url_prefix="/api/tickets")
    app.register_blueprint(reviews_bp, url_prefix="/api/reviews")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    # --- Настройка Flask-Login ---
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return db.session.get(User, int(user_id))

    # Flask-Login перенаправляет неавторизованных — мы используем JWT,
    # поэтому возвращаем JSON-ответ вместо редиректа
    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import jsonify
        return jsonify({"error": "Требуется авторизация"}), 401

    return app
