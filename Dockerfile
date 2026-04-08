FROM python:3.12-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-downloaded + preprocessed data (add via docker-compose volume or COPY)
# COPY data/ /app/data/

# Application code
COPY helix/ /app/helix/

# React build output (built separately and placed in helix/static/)
# COPY helix/static/ /app/helix/static/

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "helix.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
