"""
Pydantic schemas (spec section 18 requires request validation on every API).

WHY separate Pydantic schemas from SQLAlchemy models instead of returning ORM
objects directly:
- Security: the ORM `User` model has `hashed_password`. If we ever returned it
  directly via FastAPI's response_model, a bug could leak the hash. A schema
  whitelist makes leaking impossible by construction.
- Decoupling: the API's public shape (what platforms integrating with us see)
  shouldn't break every time we add an internal-only DB column.
"""

import uuid

from pydantic import BaseModel, EmailStr, Field


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserOut(BaseModel):
    id: uuid.UUID
    restaurant_id: uuid.UUID
    full_name: str
    email: EmailStr
    role: str
    is_active: bool

    # WHY model_config from_attributes=True: lets Pydantic build this schema
    # directly from a SQLAlchemy ORM instance (`UserOut.model_validate(user)`)
    # instead of manually unpacking every field.
    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
