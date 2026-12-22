# Multi-stage, hardened, non-root container image for platform-api
FROM python:3.15-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip "setuptools>=78.1.1" \
    && /opt/venv/bin/pip install -r requirements.txt

FROM python:3.15-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

# Create dedicated unprivileged user/group (UID/GID 10001) and strip pip from runtime
RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 --gid appgroup --shell /usr/sbin/nologin --create-home appuser \
    && rm -rf /usr/local/lib/python3.12/site-packages/pip* /usr/local/bin/pip* /usr/local/lib/python3.12/ensurepip

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
RUN rm -rf /opt/venv/lib/python3.12/site-packages/pip* /opt/venv/bin/pip* \
           /opt/venv/lib/python3.12/site-packages/setuptools* /opt/venv/lib/python3.12/site-packages/_distutils_hack
COPY app/ ./app/

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--no-server-header"]
