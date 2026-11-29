# syntax=docker/dockerfile:1
# Klyro API image. Contains no secrets: all configuration comes from the
# environment at runtime (see .env.example and docs/DEPLOYMENT.md).

# ---------------------------------------------------------------- build deps
FROM python:3.13-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install -r requirements.txt

# ---------------------------------------------------------------- runtime
FROM python:3.13-slim AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    WEB_CONCURRENCY=2 \
    # Fail fast on unsafe settings unless explicitly run as development.
    APP_ENV=production \
    # Only trust X-Forwarded-For from these proxies (set per platform).
    FORWARDED_ALLOW_IPS=127.0.0.1

RUN groupadd --system app && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app app ./app
COPY --chown=app:app scripts ./scripts
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT','8000'), timeout=4).status == 200 else 1)"

# Several workers are safe: background report jobs are claimed atomically.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers ${WEB_CONCURRENCY} --proxy-headers --forwarded-allow-ips=${FORWARDED_ALLOW_IPS}"]

# ---------------------------------------------------------------- tests
# Runs the full suite inside the same image (docker compose --profile test).
FROM runtime AS test
USER root
COPY requirements.txt requirements-dev.txt pytest.ini ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY --chown=app:app tests ./tests
USER app
ENV APP_ENV=development
CMD ["python", "-m", "pytest", "-p", "no:warnings"]
