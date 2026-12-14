
"""add knowledge chunks vector store

Revision ID: d8944e3a0dae
Revises: 75ff92352adc
Create Date: 2026-12-11 19:53:31.721416
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


# revision identifiers, used by Alembic.
revision: str = "d8944e3a0dae"
down_revision: Union[str, Sequence[str], None] = "75ff92352adc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "knowledge_chunks",
        sa.Column("chunk_id", sa.String(length=255), nullable=False),
        sa.Column("source", sa.String(length=500), nullable=False),
        sa.Column("source_path", sa.Text(), nullable=True),
        sa.Column("document_type", sa.String(length=100), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section_title", sa.String(length=500), nullable=True),
        sa.Column("extraction_method", sa.String(length=100), nullable=True),
        sa.Column("chunk_index", sa.Integer(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("chunk_id")
    )

    op.create_index(
        "ix_knowledge_chunks_document_type",
        "knowledge_chunks",
        ["document_type"],
        unique=False
    )

    op.create_index(
        "ix_knowledge_chunks_source",
        "knowledge_chunks",
        ["source"],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(
        "ix_knowledge_chunks_source",
        table_name="knowledge_chunks"
    )

    op.drop_index(
        "ix_knowledge_chunks_document_type",
        table_name="knowledge_chunks"
    )

    op.drop_table("knowledge_chunks")
