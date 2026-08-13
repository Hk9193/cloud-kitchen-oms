"""
Central application configuration.

WHY this file exists:
FastAPI apps need one single source of truth for settings so that the same
codebase can run on any VPS / cloud provider (Hostinger, Hetzner, AWS, Oracle,
Render, Railway, etc.) without code changes. We achieve "provider independence"
by reading EVERYTHING from environment variables (12-factor app style) instead
of hardcoding hosts, ports, or credentials.

We use Pydantic's BaseSettings (via pydantic-settings) because:
- it validates types automatically (e.g. ACCESS_TOKEN_EXPIRE_MINUTES must be an int)
- it auto-reads a `.env` file in local dev, but env vars set by Docker/host
  override it in production (env vars > .env file, which is the correct precedence)
- alternative: manually calling os.getenv() everywhere -> error prone, no validation,
  no single source of truth. Pydantic Settings is the standard for FastAPI apps.
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Core app identity ---
    PROJECT_NAME: str = "Cloud Kitchen OMS"
    API_V1_PREFIX: str = "/api"
    ENVIRONMENT: str = "development"  # development | staging | production

    # --- Database ---
    # WHY a full DATABASE_URL string instead of separate HOST/PORT/USER/PASS vars:
    # SQLAlchemy's create_engine() natively accepts a single connection URL, and
    # nearly every VPS/PaaS (Render, Railway, Heroku-style) injects DATABASE_URL
    # directly. One var is also easier to rotate/secure than five.
    DATABASE_URL: str = "postgresql+psycopg://oms_user:oms_password@localhost:5432/cloud_kitchen_oms"

    # --- Redis (optional; used for websocket pub/sub scaling & caching later) ---
    REDIS_URL: Optional[str] = None

    # --- Security / JWT ---
    # WHY JWT over server-side sessions: JWTs are stateless, so any number of
    # backend replicas (horizontal scaling behind Nginx/load balancer) can verify
    # a token without a shared session store. Trade-off: revocation is harder,
    # which is why we pair short-lived access tokens with a refresh token.
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_openssl_rand_hex_32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- CORS ---
    # WHY: the frontend (React/Vite) and backend (FastAPI) are separate origins
    # in dev (localhost:5173 vs localhost:8000) and often separate subdomains in
    # prod (app.example.com vs api.example.com). Browsers block cross-origin
    # requests unless the server explicitly allows them via CORS headers.
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    # --- Frontend URL (used for links in notifications/emails, PWA config, etc.) ---
    FRONTEND_URL: str = "http://localhost:5173"

    # --- Platform integration credentials (all OPTIONAL) ---
    # WHY optional: section 32 of the spec requires the OMS to remain fully
    # functional even when a given platform's API credentials are not
    # configured. If a key is missing, the corresponding adapter falls back to
    # its mock/sandbox mode instead of the app crashing on startup.
    ZOMATO_API_KEY: Optional[str] = None
    ZOMATO_API_BASE_URL: Optional[str] = None
    SWIGGY_API_KEY: Optional[str] = None
    SWIGGY_API_BASE_URL: Optional[str] = None
    MAGICPIN_API_KEY: Optional[str] = None
    MAGICPIN_API_BASE_URL: Optional[str] = None
    TWING_API_KEY: Optional[str] = None
    TWING_API_BASE_URL: Optional[str] = None
    ONDC_API_KEY: Optional[str] = None
    ONDC_API_BASE_URL: Optional[str] = None

    # --- Notifications (kept provider-agnostic; see spec section 17) ---
    NOTIFICATIONS_ENABLED: bool = True

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """
    WHY lru_cache: Settings() re-reads and re-validates the .env file every time
    it's instantiated. Since env vars don't change during the process lifetime,
    we cache a single instance so every module that calls get_settings() shares
    one object instead of re-parsing on every request (cheap but unnecessary work).
    """
    return Settings()


settings = get_settings()
