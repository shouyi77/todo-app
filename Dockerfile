FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
COPY src/ ./src/
COPY tests/ ./tests/

RUN pip install --no-cache-dir . pytest && mkdir -p /data

ENV TODO_DATA_FILE=/data/tasks.json

VOLUME ["/data"]

CMD ["python", "-m", "todo", "--help"]
