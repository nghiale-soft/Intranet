FROM ghcr.io/astral-sh/uv:0.13.1 AS uv
FROM python:3.13-slim-bookworm

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY intranet ./intranet
COPY alembic.ini ./
COPY migrations ./migrations
EXPOSE 5500
CMD ["flask", "--app", "intranet:create_app", "run", "--host", "0.0.0.0", "--port", "5500"]
