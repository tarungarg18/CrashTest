FROM node:22-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000 \
    DEPLOYMENT_MODE=public AI_PROVIDER=openrouter DATABASE=/var/data/crashtest.sqlite
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gosu && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 jury && useradd --uid 10001 --gid jury --no-create-home jury \
    && mkdir /var/data && chown jury:jury /var/data
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY workflows/ ./workflows/
COPY public_examples/ ./public_examples/
# Aggregate reports only: never bake raw conversation history into the image.
COPY evidence/code-review-v1/development-pending.json ./evidence/code-review-v1/development-pending.json
COPY evidence/useful-delivery-v1/development-pending.json ./evidence/useful-delivery-v1/development-pending.json
COPY evidence/scientific-readiness/held-scores.json ./evidence/scientific-readiness/held-scores.json
COPY evaluation/v1/original-dev/pending.json ./evaluation/v1/original-dev/pending.json
COPY evaluation/v1/access-dev/pending.json ./evaluation/v1/access-dev/pending.json
COPY docker/start.sh /usr/local/bin/crashtest-start
COPY --from=frontend /build/frontend/dist ./frontend/dist/
RUN chmod 755 /usr/local/bin/crashtest-start && chmod -R a+rX /app
EXPOSE 10000
CMD ["/usr/local/bin/crashtest-start"]
