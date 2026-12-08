"""Initial schema: users, items, chunks, blind index, transactions, reminders.

Revision ID: 0001
Revises:
Create Date: 2026-12-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("platform", sa.String(16), nullable=False),
        sa.Column("platform_user_id", sa.BigInteger, nullable=False),
        sa.Column("chat_id", sa.BigInteger, nullable=False),
        sa.Column("wrapped_key", sa.LargeBinary),
        sa.Column("created_at", _TS, server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("platform", "platform_user_id"),
    )
    op.create_table(
        "items",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("created_at", _TS, server_default=sa.func.now(), nullable=False),
        sa.Column("title_ct", sa.LargeBinary),
        sa.Column("body_ct", sa.LargeBinary),
        sa.Column("summary_ct", sa.LargeBinary),
        sa.Column("url_ct", sa.LargeBinary),
        sa.Column("file_ref_ct", sa.LargeBinary),
        sa.Column("tags_ct", sa.LargeBinary),
        sa.Column("error", sa.String(64)),
    )
    op.create_index("ix_items_user_created", "items", ["user_id", "created_at"])
    op.create_table(
        "chunks",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "item_id", sa.BigInteger, sa.ForeignKey("items.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("ord", sa.SmallInteger, nullable=False),
        sa.Column("length", sa.Integer, nullable=False),
        sa.Column("text_ct", sa.LargeBinary, nullable=False),
        sa.Column("embedding", Vector()),
    )
    op.create_index("ix_chunks_item_id", "chunks", ["item_id"])
    op.create_index("ix_chunks_user", "chunks", ["user_id"])
    op.create_table(
        "chunk_terms",
        sa.Column(
            "chunk_id",
            sa.BigInteger,
            sa.ForeignKey("chunks.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("term", sa.BigInteger, primary_key=True),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("tf", sa.SmallInteger, nullable=False),
    )
    op.create_index("ix_chunk_terms_user_term", "chunk_terms", ["user_id", "term"])
    op.create_table(
        "item_tags",
        sa.Column(
            "item_id",
            sa.BigInteger,
            sa.ForeignKey("items.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("tag", sa.BigInteger, primary_key=True),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
    )
    op.create_index("ix_item_tags_user_tag", "item_tags", ["user_id", "tag"])
    op.create_table(
        "transactions",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "item_id", sa.BigInteger, sa.ForeignKey("items.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("occurred_at", _TS, nullable=False),
        sa.Column("data_ct", sa.LargeBinary, nullable=False),
    )
    op.create_index("ix_transactions_user_time", "transactions", ["user_id", "occurred_at"])
    op.create_table(
        "reminders",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("due_at", _TS, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("text_ct", sa.LargeBinary, nullable=False),
        sa.Column("created_at", _TS, server_default=sa.func.now(), nullable=False),
        sa.Column("sent_at", _TS),
    )
    op.create_index("ix_reminders_due", "reminders", ["status", "due_at"])


def downgrade() -> None:
    for table in (
        "reminders",
        "transactions",
        "item_tags",
        "chunk_terms",
        "chunks",
        "items",
        "users",
    ):
        op.drop_table(table)
