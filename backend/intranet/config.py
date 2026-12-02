from os import environ
from pathlib import Path

from sqlalchemy import URL


def database_url():
    url = environ.get("DATABASE_URL")
    if url:
        if not url.startswith("postgresql+psycopg://"):
            raise RuntimeError("DATABASE_URL phải dùng trình điều khiển postgresql+psycopg.")
        return url
    password = environ.get("POSTGRES_PASSWORD")
    if not password and environ.get("POSTGRES_PASSWORD_FILE"):
        secret_path = Path(environ["POSTGRES_PASSWORD_FILE"])
        if secret_path.is_file():
            password = secret_path.read_text(encoding="utf-8").strip()
    names = ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER")
    missing = [name for name in names if not environ.get(name)]
    if not password:
        missing.append("POSTGRES_PASSWORD")
    if missing:
        raise RuntimeError("Thiếu cấu hình PostgreSQL: " + ", ".join(missing))
    return URL.create("postgresql+psycopg", username=environ["POSTGRES_USER"], password=password,
                      host=environ["POSTGRES_HOST"], port=int(environ["POSTGRES_PORT"]),
                      database=environ["POSTGRES_DB"], query={"connect_timeout": "15", "sslmode": "disable"})
