"""
Password hashing + JWT token helpers.

WHY passlib[bcrypt] for hashing instead of storing raw sha256:
bcrypt is deliberately slow (adaptive cost factor) which makes brute-forcing
leaked password hashes computationally expensive — that's the entire point of
a password hashing algorithm vs. a fast general-purpose hash like SHA-256,
which is TOO fast and makes GPU-based cracking trivial. Never store plaintext
or fast-hashed passwords (spec section 14 explicitly requires this).

WHY python-jose for JWT instead of PyJWT:
Either works; python-jose is used here because it also supports JWE
(encryption) if we ever need encrypted tokens, giving headroom without a
library swap. Functionally interchangeable with PyJWT for our HS256 use case.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, extra_claims: Optional[dict[str, Any]] = None) -> str:
    """
    WHY short-lived access tokens (default 30 min, see config.ACCESS_TOKEN_EXPIRE_MINUTES):
    JWTs can't be revoked server-side without extra infrastructure (a denylist).
    Keeping the lifetime short limits the damage window if a token is stolen.
    Long-lived sessions are instead handled by the refresh token below.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode: dict[str, Any] = {"sub": subject, "exp": expire, "type": "access"}
    if extra_claims:
        to_encode.update(extra_claims)
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(subject: str) -> str:
    """
    WHY a separate refresh token: it lets the frontend silently get a new access
    token without forcing the user to log in again every 30 minutes, while still
    keeping the blast radius of a stolen access token small. The refresh token
    itself is longer-lived (days) but is only ever sent to the /auth/refresh
    endpoint, never attached to normal API calls.
    """
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode: dict[str, Any] = {"sub": subject, "exp": expire, "type": "refresh"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> Optional[dict[str, Any]]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        return None
