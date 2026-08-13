"""
/api/auth routes.

WHY OAuth2PasswordRequestForm for /login instead of a plain JSON body:
FastAPI's Swagger "Authorize" button (spec section 34 - docs must work) only
knows how to POST `username`/`password` as form data per the OAuth2 password
flow spec. Accepting that shape here means the interactive docs work
out-of-the-box for testing, without needing a separate curl command. Note our
"username" field is actually the user's email.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import AccessTokenResponse, RefreshRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()

    # WHY check user existence AND password together with one generic error:
    # returning "user not found" vs "wrong password" as different messages
    # lets an attacker enumerate valid email addresses. A single generic
    # message closes that information leak.
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

    access_token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.name})
    refresh_token = create_refresh_token(subject=str(user.id))

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserOut(
            id=user.id,
            restaurant_id=user.restaurant_id,
            full_name=user.full_name,
            email=user.email,
            role=user.role.name,
            is_active=user.is_active,
        ),
    )


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh_access_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    """
    WHY a dedicated refresh endpoint (spec section 14): lets the frontend
    silently obtain a new short-lived access token using the long-lived
    refresh token, without forcing the user to re-enter credentials every time
    the 30-minute access token expires.
    """
    data = decode_token(payload.refresh_token)
    if data is None or data.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    import uuid as _uuid

    user = db.get(User, _uuid.UUID(data["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer valid")

    new_access_token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.name})
    return AccessTokenResponse(access_token=new_access_token)


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)):
    return UserOut(
        id=current_user.id,
        restaurant_id=current_user.restaurant_id,
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role.name,
        is_active=current_user.is_active,
    )


@router.post("/logout")
def logout():
    """
    WHY this endpoint does almost nothing server-side: JWTs are stateless (see
    core/security.py), so there's no server-side session to destroy. The
    actual "logout" work — deleting the tokens — happens on the frontend. This
    endpoint exists mainly so the frontend has a consistent API contract and a
    hook point if we later add a token denylist (e.g. backed by Redis) for
    immediate revocation.
    """
    return {"detail": "Logged out. Discard tokens client-side."}
