# ReelForge engine (cloud server for the mobile app). Works on x86 and ARM (Oracle Always Free).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    REELFORGE_DATA_DIR=/data REELFORGE_FFMPEG=/usr/bin/ffmpeg

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY engine/pyproject.toml engine/README.md* ./
COPY engine/engine ./engine
RUN pip install --no-cache-dir ".[kokoro]"

# Download the free local models at build time (depth model + offline voice)
RUN REELFORGE_DATA_DIR=/opt/models-seed python -m engine models download \
    && mkdir -p /data

VOLUME /data
EXPOSE 8756
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8756/api/health')"
# Seed models into the volume on first start, then serve
CMD ["sh", "-c", "mkdir -p /data/models && cp -rn /opt/models-seed/models/* /data/models/ 2>/dev/null; exec python -m engine serve --host 0.0.0.0 --port ${PORT:-8756}"]
