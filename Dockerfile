# AI Prompt Studio - production container image
FROM python:3.13-slim

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies required by reportlab / sqlite
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create the SQLite data directory
RUN mkdir -p /app/data

# Render/Railway provide $PORT at runtime; default to 3005 for local `docker run`
ENV PORT=3005
EXPOSE 3005

CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT}"]
