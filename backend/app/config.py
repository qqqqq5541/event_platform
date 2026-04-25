"""
Конфигурация Flask-приложения.
Использует переменные окружения из .env через python-dotenv.
"""

import os
from dotenv import load_dotenv

# Загружаем переменные из .env в корне backend/
load_dotenv()


class BaseConfig:
    """Базовая конфигурация — общие параметры для всех окружений."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")
    JWT_SECRET = os.environ.get("JWT_SECRET", "jwt-change-me-in-production")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Время жизни JWT-токена (в секундах): 24 часа
    JWT_EXPIRATION_SECONDS = int(os.environ.get("JWT_EXPIRATION_SECONDS", 86400))


class DevelopmentConfig(BaseConfig):
    """Конфигурация для разработки."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/event_platform_dev"
    )
    # Подробные SQL-запросы в консоли при разработке
    SQLALCHEMY_ECHO = False


class ProductionConfig(BaseConfig):
    """Конфигурация для продакшна."""

    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_ECHO = False

    # В продакшне обязательно задавать секреты через переменные окружения
    @classmethod
    def validate(cls):
        required = ["SECRET_KEY", "JWT_SECRET", "DATABASE_URL"]
        missing = [k for k in required if not os.environ.get(k)]
        if missing:
            raise ValueError(f"Отсутствуют обязательные переменные окружения: {missing}")


# Словарь для удобного выбора конфигурации по имени
config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}
