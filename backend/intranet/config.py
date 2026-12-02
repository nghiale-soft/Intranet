from os import environ
from pathlib import Path

from sqlalchemy import URL


def ai_settings():
    base_url = environ.get("AI_BASE_URL")
    if not base_url:
        return None
    api_key = environ.get("AI_API_KEY")
    if not api_key and environ.get("AI_API_KEY_FILE"):
        key_path = Path(environ["AI_API_KEY_FILE"])
        if key_path.is_file():
            api_key = key_path.read_text(encoding="utf-8").strip()
    model = environ.get("AI_MODEL")
    if not model:
        raise RuntimeError("Thiếu cấu hình AI: AI_MODEL")
    return {
        "base_url": base_url,
        "api_key": api_key or "none",
        "model": model,
        "timeout": float(environ.get("AI_TIMEOUT", "60")),
    }


def ocr_settings():
    base_url = (environ.get("OCR_MCP_URL") or "").strip().rstrip("/")
    if not base_url:
        return None
    token = (environ.get("OCR_MCP_TOKEN") or "").strip()
    if not token and environ.get("OCR_MCP_TOKEN_FILE"):
        key_path = Path(environ["OCR_MCP_TOKEN_FILE"])
        if key_path.is_file():
            token = key_path.read_text(encoding="utf-8").strip()
    return {
        "base_url": base_url,
        "token": token,
        "timeout": float(environ.get("OCR_MCP_TIMEOUT", "1200")),
    }


def database_url():
    url = environ.get("DATABASE_URL")
    if url:
        if not url.startswith("postgresql+psycopg://"):
            raise RuntimeError(
                "DATABASE_URL phải dùng trình điều khiển postgresql+psycopg."
            )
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
    query = {
        "connect_timeout": "15",
        "sslmode": environ.get("POSTGRES_SSLMODE", "disable"),
    }
    if environ.get("POSTGRES_SSLNEGOTIATION"):
        query["sslnegotiation"] = environ["POSTGRES_SSLNEGOTIATION"]
    return URL.create(
        "postgresql+psycopg",
        username=environ["POSTGRES_USER"],
        password=password,
        host=environ["POSTGRES_HOST"],
        port=int(environ["POSTGRES_PORT"]),
        database=environ["POSTGRES_DB"],
        query=query,
    )
