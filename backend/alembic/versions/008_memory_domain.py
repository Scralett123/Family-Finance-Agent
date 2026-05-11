# alembic/versions/008_memory_domain.py
"""memory domain: memory_events, user_profiles, perceptual_traces (V1.5 placeholders)"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "008"
down_revision = "007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- memory_events ---
    op.create_table(
        "memory_events",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        # vector(1024) added via ALTER TABLE after table creation
        sa.Column("embedding", sa.Text, nullable=True),
        sa.Column(
            "importance", sa.Float, nullable=False, server_default="1.0"
        ),
        sa.Column("related_resource_type", sa.String(40), nullable=True),
        sa.Column("related_resource_id", UUID(as_uuid=True), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "event_type IN ('milestone', 'anomaly', 'decision', 'preference_change')",
            name="ck_memory_event_type",
        ),
        sa.CheckConstraint(
            "importance >= 0 AND importance <= 1",
            name="ck_memory_importance_range",
        ),
    )
    op.execute("ALTER TABLE memory_events DROP COLUMN embedding")
    op.execute(
        "ALTER TABLE memory_events ADD COLUMN embedding vector(1024)"
    )
    op.create_index(
        "ix_memory_events_family_id", "memory_events", ["family_id"]
    )
    op.create_index("ix_memory_events_user_id", "memory_events", ["user_id"])
    op.create_index(
        "ix_memory_event_family_time",
        "memory_events",
        ["family_id", "occurred_at"],
    )
    op.execute(
        "CREATE INDEX ix_memory_event_embedding ON memory_events "
        "USING hnsw (embedding vector_cosine_ops) "
        "WITH (m = 16, ef_construction = 64)"
        " WHERE embedding IS NOT NULL"
    )

    # --- user_profiles ---
    op.create_table(
        "user_profiles",
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("consumption_habits", JSONB, nullable=True),
        sa.Column("saving_pattern", JSONB, nullable=True),
        sa.Column("risk_preference", sa.String(30), nullable=True),
        sa.Column("preferred_communication", JSONB, nullable=True),
        sa.Column("last_updated_by_agent", sa.String(50), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # --- perceptual_traces ---
    op.create_table(
        "perceptual_traces",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("media_type", sa.String(20), nullable=False),
        sa.Column("file_path", sa.String(512), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=True),
        sa.Column("file_size_bytes", sa.Integer, nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
        sa.Column("description", sa.Text, nullable=False),
        # vector(1024) added via ALTER TABLE after table creation
        sa.Column("embedding", sa.Text, nullable=True),
        sa.Column("related_resource_type", sa.String(40), nullable=True),
        sa.Column("related_resource_id", UUID(as_uuid=True), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "media_type IN ('image', 'voice', 'document')",
            name="ck_perceptual_media_type",
        ),
    )
    op.execute("ALTER TABLE perceptual_traces DROP COLUMN embedding")
    op.execute(
        "ALTER TABLE perceptual_traces ADD COLUMN embedding vector(1024)"
    )
    op.create_index(
        "ix_perceptual_traces_family_id", "perceptual_traces", ["family_id"]
    )
    op.create_index(
        "ix_perceptual_traces_user_id", "perceptual_traces", ["user_id"]
    )
    op.create_index(
        "ix_perceptual_traces_deleted_at", "perceptual_traces", ["deleted_at"]
    )
    op.create_index(
        "ix_perceptual_hash",
        "perceptual_traces",
        ["family_id", "file_hash"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.execute(
        "CREATE INDEX ix_perceptual_embedding ON perceptual_traces "
        "USING hnsw (embedding vector_cosine_ops) "
        "WITH (m = 16, ef_construction = 64)"
        " WHERE embedding IS NOT NULL"
    )


def downgrade() -> None:
    op.drop_table("perceptual_traces")
    op.drop_table("user_profiles")
    op.drop_table("memory_events")
