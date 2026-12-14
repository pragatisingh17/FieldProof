"""add manager review decisions

Revision ID: add_manager_review_decisions
Revises: d8944e3a0dae
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "add_manager_review_decisions"
down_revision: Union[str, Sequence[str], None] = "d8944e3a0dae"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "review_decisions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("evidence_id", sa.String(length=36), nullable=False),
        sa.Column("reviewer_name", sa.String(length=255), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["evidence.id"],
            ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "evidence_id",
            name="uq_review_decisions_evidence_id"
        )
    )

    op.create_index(
        "ix_review_decisions_evidence_id",
        "review_decisions",
        ["evidence_id"],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(
        "ix_review_decisions_evidence_id",
        table_name="review_decisions"
    )

    op.drop_table("review_decisions")
