"""Create publications table and seed demo publications.

Revision ID: 0002_publications
Revises: 0001_baseline
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_publications"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEED_PUBLICATIONS = [
    {
        "image_url": "/images/publications/cover-01.svg",
        "accent_color": "var(--ftui-yellow)",
        "preheader_color": "var(--ftui-yellow)",
        "preheader_text": "telegram.org",
        "type": "Пост",
        "platform": "Telegram",
        "title": "А точно ли нужны дейлики в командах?",
        "link_text": "Читать пост",
        "url": "https://example.exe",
    },
    {
        "image_url": "/images/publications/cover-02.svg",
        "accent_color": "var(--ftui-blue)",
        "preheader_color": "var(--ftui-blue)",
        "preheader_text": "github.com",
        "type": "Разработка",
        "platform": "Git",
        "title": "Markletto - не просто markdown редактор",
        "link_text": "Перейти к проекту",
        "url": "https://example.exe",
    },
    {
        "image_url": "/images/publications/cover-03.svg",
        "accent_color": "var(--ftui-pink)",
        "preheader_color": "var(--ftui-pink)",
        "preheader_text": "habr.ru",
        "type": "Статья",
        "platform": "Habr",
        "title": "Ретроспектива: микротимбилдинг",
        "link_text": "Читать статью",
        "url": "https://example.exe",
    },
    {
        "image_url": "/images/publications/cover-04.svg",
        "accent_color": "var(--ftui-pink)",
        "preheader_color": "var(--ftui-pink)",
        "preheader_text": "habr.ru",
        "type": "Статья",
        "platform": "Habr",
        "title": "Ретроспектива: работа над процессами",
        "link_text": "Читать статью",
        "url": "https://example.exe",
    },
    {
        "image_url": "/images/publications/cover-05.svg",
        "accent_color": "var(--ftui-yellow)",
        "preheader_color": "var(--ftui-yellow)",
        "preheader_text": "telegram.org",
        "type": "Пост",
        "platform": "Telegram",
        "title": "AI-агенты в процессе разработки",
        "link_text": "Читать пост",
        "url": "https://example.exe",
    },
]


def upgrade() -> None:
    op.create_table(
        "publications",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("image_url", sa.String(length=2048), nullable=False),
        sa.Column("accent_color", sa.String(length=64), nullable=False),
        sa.Column("preheader_color", sa.String(length=64), nullable=False),
        sa.Column("preheader_text", sa.String(length=255), nullable=True),
        sa.Column("type", sa.String(length=100), nullable=False),
        sa.Column("platform", sa.String(length=100), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("link_text", sa.String(length=255), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_publications")),
    )

    publications = sa.table(
        "publications",
        sa.column("image_url", sa.String),
        sa.column("accent_color", sa.String),
        sa.column("preheader_color", sa.String),
        sa.column("preheader_text", sa.String),
        sa.column("type", sa.String),
        sa.column("platform", sa.String),
        sa.column("title", sa.Text),
        sa.column("link_text", sa.String),
        sa.column("url", sa.String),
    )
    op.bulk_insert(publications, SEED_PUBLICATIONS)


def downgrade() -> None:
    op.drop_table("publications")
