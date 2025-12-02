FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install system dependencies required by yt-dlp:
# - ffmpeg/ffprobe for audio extraction
# - nodejs provides a JS runtime some YouTube formats require
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg nodejs && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy the rest of the repository
COPY . .

# Switch into backend folder before starting the server
WORKDIR /app/backend

CMD ["sh", "-c", "hypercorn main:app --bind 0.0.0.0:${PORT:-8080}"]

