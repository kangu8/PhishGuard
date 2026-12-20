FROM ghcr.io/astral-sh/uv:latest AS uv
FROM python:3.12-alpine AS base
RUN apk upgrade --no-cache && apk add --no-cache libstdc++
WORKDIR /app
FROM base AS packages
RUN apk add --no-cache build-base cmake samurai
COPY --from=uv /uv /bin/uv
COPY pyproject.toml uv.lock ./
ENV CMAKE_BUILD_PARALLEL_LEVEL=2
RUN uv sync --no-cache --frozen --no-dev
FROM base AS runtime
COPY --from=packages /app/.venv .venv
RUN mkdir /data /exchange && chown 10001:10001 /data /exchange
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 EXCHANGE=/exchange DATA=/data
USER 10001:10001
COPY scoring.py ./
FROM runtime AS worker
USER root
RUN apk add --no-cache tesseract-ocr tesseract-ocr-data-eng tesseract-ocr-data-spa
ENV OMP_THREAD_LIMIT=1
USER 10001:10001
COPY processor/ processor/
CMD ["python","-m","processor.worker"]
FROM runtime AS api
COPY pyproject.toml ./
COPY backend/ backend/
COPY tests/fixtures/synthetic/08-account.eml tests/fixtures/synthetic/
COPY tests/fixtures/synthetic/04-form.eml tests/fixtures/synthetic/05-filename.eml tests/fixtures/synthetic/06-calendar.eml tests/fixtures/synthetic/07-qr.eml tests/fixtures/synthetic/
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--no-access-log"]
FROM node:24-alpine AS build
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/index.html frontend/open-local.js frontend/tsconfig.json frontend/vite.config.mjs ./
COPY frontend/src/ ./src/
RUN npm run build
FROM nginxinc/nginx-unprivileged:alpine AS web
USER root
RUN apk upgrade --no-cache
USER 101
COPY infra/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html
