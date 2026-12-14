
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    DateTime,
    Integer,
    Text,
    JSON
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    technician_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    equipment_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=""
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    stored_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # IMAGE AI ANALYSIS

    ai_analysis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    ai_provider: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    ai_model: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    review_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="not_analyzed",
        server_default="not_analyzed"
    )

    # REQUIREMENT VERIFICATION

    verification_report: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    verification_provider: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    verification_model: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    verification_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="not_verified",
        server_default="not_verified"
    )
