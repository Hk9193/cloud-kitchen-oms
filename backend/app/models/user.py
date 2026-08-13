"""
Role + User models — implements spec section 13 (RBAC) and section 14 (auth).

WHY a separate `roles` table instead of a plain string/enum column on `users`:
- An enum column is faster to write but harder to extend later (adding a new
  role like "Accountant" means a migration + code changes everywhere the enum
  is referenced). A lookup table lets an Owner add custom roles from the admin
  UI in a future phase without a schema change.
- We DO still constrain the four spec-required roles at the application layer
  (see app/core/permissions.py, added when the auth API is wired up) so
  behavior stays predictable for Phase 1.
"""

import uuid

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin

# WHY plain string constants (not a Python Enum) for the seeded role names:
# Postgres enums require a migration to add a new value later; a string column
# with values seeded via a data migration is far easier to extend, matching
# the same reasoning as the roles table itself.
OWNER = "OWNER"
MANAGER = "MANAGER"
KITCHEN_STAFF = "KITCHEN_STAFF"
CASHIER = "CASHIER"
DEFAULT_ROLES = [OWNER, MANAGER, KITCHEN_STAFF, CASHIER]


class Role(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    users: Mapped[list["User"]] = relationship(back_populates="role")


class User(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "users"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    role_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False)

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    # WHY hashed_password (never `password`): naming it explicitly as "hashed"
    # is a small but real safeguard — it makes it obvious at every call site
    # that this column is never the plaintext value, reducing the chance a
    # future contributor accidentally logs or returns it raw.
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    role: Mapped["Role"] = relationship(back_populates="users")
