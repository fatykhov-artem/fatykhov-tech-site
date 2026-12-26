"""Add publication types and link publications to them.

Revision ID: 0003_publication_types
Revises: 0002_publications
Create Date: 2026-12-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_publication_types"
down_revision: str | None = "0002_publications"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "publication_types",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("color", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_publication_types")),
        sa.UniqueConstraint("name", name=op.f("uq_publication_types_name")),
    )

    connection = op.get_bind()
    existing_types = connection.execute(
        sa.text(
            "SELECT DISTINCT ON (type) type, accent_color "
            "FROM publications ORDER BY type, id"
        )
    ).mappings().all()

    publication_types = sa.table(
        "publication_types",
        sa.column("name", sa.String),
        sa.column("color", sa.String),
    )
    for row in existing_types:
        connection.execute(
            publication_types.insert().values(
                name=row["type"],
                color=row["accent_color"],
            )
        )

    op.add_column("publications", sa.Column("type_id", sa.Integer(), nullable=True))
    type_map = {
        row.name: row.id
        for row in connection.execute(
            sa.text("SELECT id, name FROM publication_types")
        ).all()
    }
    publication_rows = connection.execute(
        sa.text("SELECT id, type FROM publications")
    ).all()
    for publication_id, type_name in publication_rows:
        connection.execute(
            sa.text("UPDATE publications SET type_id = :type_id WHERE id = :id"),
            {"type_id": type_map[type_name], "id": publication_id},
        )

    op.alter_column("publications", "type_id", nullable=False)
    op.create_foreign_key(
        op.f("fk_publications_type_id_publication_types"),
        "publications",
        "publication_types",
        ["type_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_publications_type_id"),
        "publications",
        ["type_id"],
        unique=False,
    )
    op.drop_column("publications", "preheader_color")
    op.drop_column("publications", "accent_color")
    op.drop_column("publications", "type")


def downgrade() -> None:
    op.add_column("publications", sa.Column("type", sa.String(length=100), nullable=True))
    op.add_column("publications", sa.Column("accent_color", sa.String(length=64), nullable=True))
    op.add_column("publications", sa.Column("preheader_color", sa.String(length=64), nullable=True))

    connection = op.get_bind()
    connection.execute(
        sa.text(
            "UPDATE publications AS p "
            "SET type = t.name, accent_color = t.color, preheader_color = t.color "
            "FROM publication_types AS t "
            "WHERE t.id = p.type_id"
        )
    )

    op.alter_column("publications", "type", existing_type=sa.String(length=100), nullable=False)
    op.alter_column("publications", "accent_color", existing_type=sa.String(length=64), nullable=False)
    op.alter_column("publications", "preheader_color", existing_type=sa.String(length=64), nullable=False)

    op.drop_index(op.f("ix_publications_type_id"), table_name="publications")
    op.drop_constraint(
        op.f("fk_publications_type_id_publication_types"),
        "publications",
        type_="foreignkey",
    )
    op.drop_column("publications", "type_id")
    op.drop_table("publication_types")
