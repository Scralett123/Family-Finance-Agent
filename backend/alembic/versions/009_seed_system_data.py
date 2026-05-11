# alembic/versions/009_seed_system_data.py
"""seed system categories (family_id=NULL, is_system=true)"""

from alembic import op

revision = "009"
down_revision = "008"
branch_labels = None
depends_on = None

# Deterministic UUIDs for system categories (reproducible across environments)
_EXPENSE_FOOD = "01900001-0000-7000-8000-000000000001"
_EXPENSE_TRANSPORT = "01900001-0000-7000-8000-000000000002"
_EXPENSE_SHOPPING = "01900001-0000-7000-8000-000000000003"
_EXPENSE_ENTERTAINMENT = "01900001-0000-7000-8000-000000000004"
_EXPENSE_HOUSING = "01900001-0000-7000-8000-000000000005"
_EXPENSE_HEALTHCARE = "01900001-0000-7000-8000-000000000006"
_EXPENSE_EDUCATION = "01900001-0000-7000-8000-000000000007"
_EXPENSE_TRAVEL = "01900001-0000-7000-8000-000000000008"
_EXPENSE_OTHER = "01900001-0000-7000-8000-000000000009"
_INCOME_SALARY = "01900001-0000-7000-8000-00000000000a"
_INCOME_BONUS = "01900001-0000-7000-8000-00000000000b"
_INCOME_INVESTMENT = "01900001-0000-7000-8000-00000000000c"
_INCOME_OTHER = "01900001-0000-7000-8000-00000000000d"
_TRANSFER_INTERNAL = "01900001-0000-7000-8000-00000000000e"


def upgrade() -> None:
    op.execute(
        f"""
        INSERT INTO categories (id, family_id, name, kind, is_system, display_order)
        VALUES
          ('{_EXPENSE_FOOD}',          NULL, 'Food & Dining',       'expense',  true, 10),
          ('{_EXPENSE_TRANSPORT}',     NULL, 'Transportation',       'expense',  true, 20),
          ('{_EXPENSE_SHOPPING}',      NULL, 'Shopping',             'expense',  true, 30),
          ('{_EXPENSE_ENTERTAINMENT}', NULL, 'Entertainment',        'expense',  true, 40),
          ('{_EXPENSE_HOUSING}',       NULL, 'Housing & Utilities',  'expense',  true, 50),
          ('{_EXPENSE_HEALTHCARE}',    NULL, 'Healthcare',           'expense',  true, 60),
          ('{_EXPENSE_EDUCATION}',     NULL, 'Education',            'expense',  true, 70),
          ('{_EXPENSE_TRAVEL}',        NULL, 'Travel',               'expense',  true, 80),
          ('{_EXPENSE_OTHER}',         NULL, 'Other Expense',        'expense',  true, 90),
          ('{_INCOME_SALARY}',         NULL, 'Salary',               'income',   true, 10),
          ('{_INCOME_BONUS}',          NULL, 'Bonus',                'income',   true, 20),
          ('{_INCOME_INVESTMENT}',     NULL, 'Investment Returns',   'income',   true, 30),
          ('{_INCOME_OTHER}',          NULL, 'Other Income',         'income',   true, 40),
          ('{_TRANSFER_INTERNAL}',     NULL, 'Internal Transfer',    'transfer', true, 10)
        ON CONFLICT DO NOTHING
        """
    )


def downgrade() -> None:
    ids = ", ".join(
        f"'{uid}'"
        for uid in [
            _EXPENSE_FOOD,
            _EXPENSE_TRANSPORT,
            _EXPENSE_SHOPPING,
            _EXPENSE_ENTERTAINMENT,
            _EXPENSE_HOUSING,
            _EXPENSE_HEALTHCARE,
            _EXPENSE_EDUCATION,
            _EXPENSE_TRAVEL,
            _EXPENSE_OTHER,
            _INCOME_SALARY,
            _INCOME_BONUS,
            _INCOME_INVESTMENT,
            _INCOME_OTHER,
            _TRANSFER_INTERNAL,
        ]
    )
    op.execute(f"DELETE FROM categories WHERE id IN ({ids})")
