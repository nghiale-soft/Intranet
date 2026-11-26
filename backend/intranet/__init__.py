from flask import Flask
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from .config import database_url
from .modules.money_flow.api import create_blueprint
from .modules.money_flow.repository import PostgresRepository


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
    engine = create_engine(database_url(), pool_pre_ping=True)
    app.register_blueprint(create_blueprint(PostgresRepository(engine)))

    @app.get("/health")
    def health():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return {"status": "unavailable"}, 503
        return {"status": "ok"}

    return app
