"""
Reusable FastAPI dependencies: current-user extraction + role-based guarding.

WHY dependencies instead of decorators (some frameworks use @login_required):
FastAPI's Depends() system composes naturally with Swagger docs (spec section
34 requires Swagger to work) — protected routes automatically show the
"Authorize" lock icon and required scopes in the generated docs, which a
custom decorator wouldn't give us for free.
"""

import uuid
from typing import Iterable

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User

# WHY tokenUrl points at /api/auth/login: this is purely metadata for the
# Swagger UI's "Authorize" button so it knows which endpoint to POST
# credentials to when testing the API interactively.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    user = db.get(User, uuid.UUID(user_id))
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_roles(allowed_roles: Iterable[str]):
    """
    WHY a dependency FACTORY (a function returning a function) instead of one
    generic `get_current_user` used everywhere: different endpoints need
    different role sets (e.g. Menu editing = Owner/Manager only, Kitchen
    Display = Kitchen Staff/Owner/Manager). A factory lets each route declare
    exactly which roles it allows: `Depends(require_roles([OWNER, MANAGER]))`,
    keeping the permission list visible right in the route signature instead
    of buried inside a shared function.
    """
    allowed = set(allowed_roles)

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_user

    return dependency
