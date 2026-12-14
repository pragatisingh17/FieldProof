
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    chunk_id: Mapped[str] = mapped_column(
        String(255),
        primary_key=True
    )

    source: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        index=True
    )

    source_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    document_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    section_title: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    extraction_method: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    chunk_index: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    embedding: Mapped[list[float]] = mapped_column(
        Vector(768),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
