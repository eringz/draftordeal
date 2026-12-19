FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend/src \
    DRAFTORDEAL_REPO_ROOT=/app

# Install runtime dependencies
COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir fastapi uvicorn pydantic openpyxl fpdf2

# Copy backend source
COPY backend/src /app/backend/src
COPY config /app/config

EXPOSE 8000

CMD ["uvicorn", "draftordeal.web.app:app", "--host", "0.0.0.0", "--port", "8000"]
