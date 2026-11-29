FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg chromium fonts-noto-core fonts-noto-color-emoji fonts-dejavu-core fonts-liberation ca-certificates \
 && rm -rf /var/lib/apt/lists/*
ENV PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium CHROME_PATH=/usr/bin/chromium PLAYWRIGHT_CHROME=/usr/bin/chromium DATA_DIR=/data HOST=0.0.0.0
WORKDIR /srv
COPY motion/package.json ./motion/package.json
RUN cd motion && npm install --omit=dev
COPY motion ./motion
COPY extracted/lemo-core ./extracted/lemo-core
COPY extracted/herk-edit-kit ./extracted/herk-edit-kit
WORKDIR /srv/motion
CMD ["node", "server.js"]
