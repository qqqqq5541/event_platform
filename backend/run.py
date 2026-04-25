"""
Точка входа для запуска Flask-сервера.
Использование: python run.py
"""

from app import create_app

app = create_app("development")

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
