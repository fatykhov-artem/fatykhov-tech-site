"""Initial migration baseline.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-25
"""

from collections.abc import Sequence

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Establish the migration history without creating domain tables yet."""


def downgrade() -> None:
    """Remove the baseline marker without changing domain tables."""
