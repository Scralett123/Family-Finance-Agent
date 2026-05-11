# alembic/versions/001_init_extensions.py
"""init postgres extensions: uuid-ossp, pgvector, uuid_generate_v7"""

from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # UUID v7 generator function (time-ordered UUID)
    op.execute(
        """
        CREATE OR REPLACE FUNCTION uuid_generate_v7()
        RETURNS uuid AS $$
        DECLARE
            unix_ts_ms bigint;
            uuid_bytes bytea;
        BEGIN
            unix_ts_ms := EXTRACT(EPOCH FROM clock_timestamp()) * 1000;
            uuid_bytes := gen_random_bytes(16);
            uuid_bytes := SET_BYTE(uuid_bytes, 0, (unix_ts_ms >> 40)::bit(8)::int);
            uuid_bytes := SET_BYTE(uuid_bytes, 1, (unix_ts_ms >> 32)::bit(8)::int);
            uuid_bytes := SET_BYTE(uuid_bytes, 2, (unix_ts_ms >> 24)::bit(8)::int);
            uuid_bytes := SET_BYTE(uuid_bytes, 3, (unix_ts_ms >> 16)::bit(8)::int);
            uuid_bytes := SET_BYTE(uuid_bytes, 4, (unix_ts_ms >> 8)::bit(8)::int);
            uuid_bytes := SET_BYTE(uuid_bytes, 5, unix_ts_ms::bit(8)::int);
            -- Set version bits (0111 = 7)
            uuid_bytes := SET_BYTE(uuid_bytes, 6,
                (B'0111' || (GET_BYTE(uuid_bytes, 6) & 15)::bit(4))::bit(8)::int);
            -- Set variant bits (10xx)
            uuid_bytes := SET_BYTE(uuid_bytes, 8,
                (B'10' || (GET_BYTE(uuid_bytes, 8) & 63)::bit(6))::bit(8)::int);
            RETURN encode(uuid_bytes, 'hex')::uuid;
        END;
        $$ LANGUAGE plpgsql;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS uuid_generate_v7()")
    op.execute("DROP EXTENSION IF EXISTS vector")
    op.execute('DROP EXTENSION IF EXISTS "uuid-ossp"')
