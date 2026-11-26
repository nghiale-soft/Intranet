from os import environ
from pathlib import Path

from sqlalchemy import URL


def database_url():
    url = environ.get("DATABASE_URL")
    if url:
        if not url.startswith("postgresql+psycopg://"):
            raise RuntimeError("DATABASE_URL phải dùng trình điều khiển postgresql+psycopg.")
        return url
    names = ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD_FILE")
    missing = [name for name in names if not environ.get(name)]
    if missing:
        raise RuntimeError("Thiếu cấu hình PostgreSQL: " + ", ".join(missing))
    password = Path(environ["POSTGRES_PASSWORD_FILE"]).read_text(encoding="utf-8").strip()
    if not password:
        raise RuntimeError("File PostgreSQL secret rỗng.")
    return URL.create("postgresql+psycopg", username=environ["POSTGRES_USER"], password=password,
                      host=environ["POSTGRES_HOST"], port=int(environ["POSTGRES_PORT"]),
                      database=environ["POSTGRES_DB"], query={"connect_timeout": "5"})
