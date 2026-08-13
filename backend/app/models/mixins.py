"""
Shared model mixins.

WHY UUID primary keys instead of auto-increment integers (spec section 19):
- Multi-tenant SaaS readiness (section 33): UUIDs can be generated client-side
  or by any service without coordinating with the database, which matters once
  multiple restaurants/services insert rows concurrently.
- They don't leak business info (an incrementing order ID reveals order volume
  to competitors if ever exposed in a URL).
- Trade-off: slightly larger index size than int; acceptable for this scale.

WHY created_at/updated_at on every table:
Required for audit trails, analytics ("orders today"), and debugging
integration sync issues — you need to know exactly when a row was touched.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPKMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
