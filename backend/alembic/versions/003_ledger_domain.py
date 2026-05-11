# alembic/versions/003_ledger_domain.py
"""ledger domain: categories, accounts, transactions, transaction_tags,
   category_corrections, dedup_decisions"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- categories ---
    op.create_table(
        "categories",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("color", sa.String(20), nullable=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column(
            "parent_id",
            UUID(as_uuid=True),
            sa.ForeignKey("categories.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("is_system", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("name_embedding", sa.Text, nullable=True),  # vector stored as text placeholder; actual Vector type set in ORM
        sa.Column("display_order", sa.Integer, nullable=False, server_default="0"),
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
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('expense', 'income', 'transfer')", name="ck_category_kind"
        ),
    )
    # Replace text placeholder with actual vector column
    op.execute("ALTER TABLE categories DROP COLUMN name_embedding")
    op.execute(
        "ALTER TABLE categories ADD COLUMN name_embedding vector(1024)"
    )
    op.create_index("ix_categories_family_id", "categories", ["family_id"])
    op.create_index("ix_categories_parent_id", "categories", ["parent_id"])
    op.create_index("ix_categories_deleted_at", "categories", ["deleted_at"])
    op.create_index(
        "ix_category_unique_name_per_family",
        "categories",
        ["family_id", "name", "kind"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    # HNSW vector index for semantic deduplication
    op.execute(
        "CREATE INDEX ix_category_name_embedding ON categories "
        "USING hnsw (name_embedding vector_cosine_ops) "
        "WITH (m = 16, ef_construction = 64)"
        " WHERE name_embedding IS NOT NULL"
    )

    # --- accounts ---
    op.create_table(
        "accounts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column(
            "owner_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("account_type", sa.String(30), nullable=False),
        sa.Column(
            "currency", sa.String(10), nullable=False, server_default="CNY"
        ),
        sa.Column("account_identifier", sa.String(255), nullable=True),
        sa.Column(
            "cached_balance",
            sa.Numeric(15, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column(
            "cached_balance_updated_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("color", sa.String(20), nullable=True),
        sa.Column("display_order", sa.Integer, nullable=False, server_default="0"),
        sa.Column(
            "is_archived", sa.Boolean, nullable=False, server_default="false"
        ),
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
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "scope IN ('personal', 'family')", name="ck_account_scope"
        ),
        sa.CheckConstraint(
            "account_type IN ('cash', 'bank', 'credit_card', "
            "'alipay', 'wechat', 'other')",
            name="ck_account_type",
        ),
        sa.CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_account_personal_must_have_owner",
        ),
    )
    op.create_index("ix_accounts_family_id", "accounts", ["family_id"])
    op.create_index("ix_accounts_owner_user_id", "accounts", ["owner_user_id"])
    op.create_index("ix_accounts_deleted_at", "accounts", ["deleted_at"])
    op.create_index(
        "ix_account_family_scope",
        "accounts",
        ["family_id", "scope"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- transactions ---
    op.create_table(
        "transactions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column(
            "owner_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "account_id",
            UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("amount", sa.Numeric(15, 2), nullable=False),
        sa.Column(
            "currency", sa.String(10), nullable=False, server_default="CNY"
        ),
        sa.Column(
            "category_id",
            UUID(as_uuid=True),
            sa.ForeignKey("categories.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("transaction_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("merchant", sa.String(200), nullable=True),
        sa.Column(
            "is_internal_transfer",
            sa.Boolean,
            nullable=False,
            server_default="false",
        ),
        sa.Column(
            "transfer_to_account_id",
            UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("extraction_confidence", sa.Float, nullable=True),
        sa.Column(
            "user_confirmed", sa.Boolean, nullable=False, server_default="true"
        ),
        sa.Column("source_image_path", sa.String(512), nullable=True),
        sa.Column("metadata_json", JSONB, nullable=False, server_default="{}"),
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
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "scope IN ('personal', 'family')", name="ck_transaction_scope"
        ),
        sa.CheckConstraint(
            "source IN ('text', 'voice', 'image', 'csv_import', 'manual')",
            name="ck_transaction_source",
        ),
        sa.CheckConstraint(
            "(transfer_to_account_id IS NULL) OR "
            "(transfer_to_account_id != account_id)",
            name="ck_transaction_transfer_different_account",
        ),
        sa.CheckConstraint(
            "extraction_confidence IS NULL OR "
            "(extraction_confidence >= 0 AND extraction_confidence <= 1)",
            name="ck_transaction_confidence_range",
        ),
    )
    op.create_index(
        "ix_transactions_family_id", "transactions", ["family_id"]
    )
    op.create_index(
        "ix_transactions_owner_user_id", "transactions", ["owner_user_id"]
    )
    op.create_index(
        "ix_transactions_account_id", "transactions", ["account_id"]
    )
    op.create_index(
        "ix_transactions_category_id", "transactions", ["category_id"]
    )
    op.create_index(
        "ix_transactions_transaction_time",
        "transactions",
        ["transaction_time"],
    )
    op.create_index(
        "ix_transactions_merchant", "transactions", ["merchant"]
    )
    op.create_index(
        "ix_transactions_created_at", "transactions", ["created_at"]
    )
    op.create_index(
        "ix_transactions_deleted_at", "transactions", ["deleted_at"]
    )
    op.create_index(
        "ix_transaction_family_time",
        "transactions",
        ["family_id", "transaction_time"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_transaction_owner_time",
        "transactions",
        ["owner_user_id", "transaction_time"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_transaction_family_aggregable",
        "transactions",
        ["family_id", "transaction_time", "category_id"],
        postgresql_where=sa.text(
            "deleted_at IS NULL AND is_internal_transfer = false"
        ),
    )
    op.create_index(
        "ix_transaction_dedup_lookup",
        "transactions",
        ["family_id", "amount", "transaction_time"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_transaction_merchant",
        "transactions",
        ["family_id", "merchant", "transaction_time"],
        postgresql_where=sa.text(
            "deleted_at IS NULL AND merchant IS NOT NULL"
        ),
    )

    # --- transaction_tags ---
    op.create_table(
        "transaction_tags",
        sa.Column(
            "transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("tag", sa.String(50), primary_key=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_transaction_tag_lookup", "transaction_tags", ["tag"])

    # --- category_corrections ---
    op.create_table(
        "category_corrections",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "corrected_by_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "original_category_id",
            UUID(as_uuid=True),
            sa.ForeignKey("categories.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "corrected_category_id",
            UUID(as_uuid=True),
            sa.ForeignKey("categories.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("original_input", sa.String(500), nullable=False),
        sa.Column("original_confidence", sa.Float, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(
        "ix_corrections_transaction_id",
        "category_corrections",
        ["transaction_id"],
    )
    op.create_index(
        "ix_corrections_family_id", "category_corrections", ["family_id"]
    )

    # --- dedup_decisions ---
    op.create_table(
        "dedup_decisions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "triggered_by_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("candidate_amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("candidate_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("candidate_merchant", sa.String(200), nullable=True),
        sa.Column(
            "matched_transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("user_decision", sa.String(30), nullable=False),
        sa.Column(
            "resulting_transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "user_decision IN ('skip', 'add_anyway', 'mark_internal_transfer')",
            name="ck_dedup_decision",
        ),
    )
    op.create_index(
        "ix_dedup_decisions_family_id", "dedup_decisions", ["family_id"]
    )


def downgrade() -> None:
    op.drop_table("dedup_decisions")
    op.drop_table("category_corrections")
    op.drop_table("transaction_tags")
    op.drop_table("transactions")
    op.drop_table("accounts")
    op.drop_table("categories")
