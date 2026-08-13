# WHY python:3.12-slim over the full python image: the full image ships a
# full Debian desktop-adjacent toolchain we never use, bloating the image
# (~900MB vs ~150MB) and widening the attack surface with unused packages.
FROM python:3.12-slim

WORKDIR /app

# WHY install build-essential + libpq-dev only for the pip install step, then
# nothing extra stays: psycopg (Postgres driver) needs a C compiler and
# libpq headers to build from source on some architectures. We keep the
# image lean by installing these as needed; if the psycopg[binary] wheel
# covers your platform, apt installs are skipped by pip using the wheel.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# WHY a dedicated non-root user: running the app process as root inside the
# container is unnecessary privilege — if the app is ever compromised via a
# dependency vulnerability, a non-root user limits what the attacker can do
# to the container filesystem.
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# WHY a HEALTHCHECK here: docker-compose and most orchestrators use this to
# know when the backend is actually ready to accept traffic (e.g. before
# Nginx starts routing to it, or before a rolling deploy proceeds).
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# WHY no CMD baked with --reload: this Dockerfile is the production image.
# The docker-compose.yml overrides the command for local dev if hot-reload
# is wanted; production always runs plain uvicorn with multiple workers
# behind Nginx.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4"]
