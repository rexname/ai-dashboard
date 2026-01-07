"""Initial database migration.

Creates the initial database schema with users and trades tables.

Revision ID: 20240101_000000
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "20240101_000000"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database tables."""
    # Create users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_login", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    # Create enum types using raw SQL with duplicate_object exception handling
    op.execute("""
    DO $$
    BEGIN
        CREATE TYPE trade_status AS ENUM ('OPEN', 'CLOSED');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END$$;
    """)
    op.execute("""
    DO $$
    BEGIN
        CREATE TYPE market_type AS ENUM ('CRYPTO', 'FOREX', 'STOCK', 'COMMODITY');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END$$;
    """)
    op.execute("""
    DO $$
    BEGIN
        CREATE TYPE trade_direction AS ENUM ('LONG', 'SHORT');
    EXCEPTION
        WHEN duplicate_object THEN null;
    END$$;
    """)

    # Create trades table
    op.create_table(
        "trades",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "date_open",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("date_close", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM("OPEN", "CLOSED", name="trade_status", create_type=False),
            nullable=False,
            server_default="OPEN",
        ),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column(
            "market",
            postgresql.ENUM(
                "CRYPTO", "FOREX", "STOCK", "COMMODITY", name="market_type", create_type=False
            ),
            nullable=False,
        ),
        sa.Column(
            "direction",
            postgresql.ENUM("LONG", "SHORT", name="trade_direction", create_type=False),
            nullable=False,
        ),
        sa.Column("entry_price", sa.Numeric(precision=20, scale=8), nullable=False),
        sa.Column("exit_price", sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column("size", sa.Numeric(precision=20, scale=8), nullable=False),
        sa.Column(
            "leverage",
            sa.Numeric(precision=10, scale=2),
            nullable=True,
            server_default="1.0",
        ),
        sa.Column("pnl", sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column("pnl_percent", sa.Numeric(precision=10, scale=4), nullable=True),
        sa.Column(
            "fees",
            sa.Numeric(precision=20, scale=8),
            nullable=False,
            server_default="0.0",
        ),
        sa.Column("strategy_tag", sa.String(length=50), nullable=True),
        sa.Column("setup_type", sa.String(length=50), nullable=True),
        sa.Column("timeframe", sa.String(length=20), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("screenshot_url", sa.String(length=500), nullable=True),
        sa.Column("ai_insight", sa.Text(), nullable=True),
        sa.Column("emotion_tag", sa.String(length=50), nullable=True),
        sa.Column("risk_reward_ratio", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("stop_loss", sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column("take_profit", sa.Numeric(precision=20, scale=8), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_trades_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create indexes for trades table
    op.create_index(op.f("ix_trades_user_id"), "trades", ["user_id"])
    op.create_index(op.f("ix_trades_symbol"), "trades", ["symbol"])
    op.create_index(op.f("ix_trades_strategy_tag"), "trades", ["strategy_tag"])
    op.create_index("ix_trades_user_date", "trades", ["user_id", "date_open"])
    op.create_index("ix_trades_user_status", "trades", ["user_id", "status"])
    op.create_index("ix_trades_user_symbol_date", "trades", ["user_id", "symbol", "date_open"])


def downgrade() -> None:
    """Drop all tables and enum types."""
    # Drop trades table and indexes
    op.drop_index("ix_trades_user_symbol_date", table_name="trades")
    op.drop_index("ix_trades_user_status", table_name="trades")
    op.drop_index("ix_trades_user_date", table_name="trades")
    op.drop_index(op.f("ix_trades_strategy_tag"), table_name="trades")
    op.drop_index(op.f("ix_trades_symbol"), table_name="trades")
    op.drop_index(op.f("ix_trades_user_id"), table_name="trades")
    op.drop_table("trades")

    # Drop users table and indexes
    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    # Drop enum types
    op.execute("DROP TYPE IF EXISTS trade_direction")
    op.execute("DROP TYPE IF EXISTS market_type")
    op.execute("DROP TYPE IF EXISTS trade_status")
