FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core fonts-noto-core libgl1 libglib2.0-0 curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY --from=denoland/deno:bin /deno /usr/local/bin/deno
WORKDIR /srv
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app ./backend/app
COPY assets ./assets
COPY model_rate_limits.json ./model_rate_limits.json
COPY extracted/catalogs ./extracted/catalogs
COPY extracted/herk-edit-kit ./extracted/herk-edit-kit
COPY extracted/lemo-core/audio ./extracted/lemo-core/audio
COPY .agents/skills ./.agents/skills
ENV DATA_DIR=/data PYTHONPATH=/srv/backend
WORKDIR /srv/backend
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
