# Hugging Face Spaces variant: same engine, listening on port 7860 as Spaces require.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 REELFORGE_DATA_DIR=/tmp/reelforge REELFORGE_FFMPEG=/usr/bin/ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng libsndfile1 git \
    && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /app
ARG REPO=https://github.com/reelforge/reelforge.git
RUN git clone --depth 1 $REPO src && pip install --no-cache-dir "./src/engine[kokoro]"
USER user
RUN python -m engine models download
EXPOSE 7860
CMD ["python", "-m", "engine", "serve", "--host", "0.0.0.0", "--port", "7860"]
