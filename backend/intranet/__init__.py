from flask import Flask
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from .config import ai_settings, database_url
from .modules.chatbot.ai_client import OpenAICompatibleClient
from .modules.chatbot.api import create_blueprint as create_chatbot_blueprint
from .modules.money_flow.api import create_blueprint
from .modules.money_flow.repository import PostgresRepository


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
    engine = create_engine(database_url(), pool_pre_ping=True)
    app.register_blueprint(create_blueprint(PostgresRepository(engine)))
    engine = create_engine(database_url(), pool_pre_ping=True)
    repo = PostgresRepository(engine)
    app.register_blueprint(create_blueprint(repo))
    ai = ai_settings()
    app.register_blueprint(
        create_chatbot_blueprint(repo, OpenAICompatibleClient(**ai) if ai else None)
    )

    @app.get("/health")
    def health():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return {"status": "unavailable"}, 503
        return {"status": "ok"}

    return app
