"""Move existing privileges to role assignments without changing account IDs."""

import sqlalchemy as sa
from alembic import op

revision = "7bb1e3ca8025"
down_revision = "fe56fa70289e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    roles = op.create_table(
        "role",
        sa.Column("code", sa.String(64), primary_key=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
    )
    op.bulk_insert(
        roles,
        [
            {"code": "user", "is_active": True},
            {"code": "superuser", "is_active": True},
        ],
    )
    op.create_table(
        "userrole",
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("user.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "role_code",
            sa.String(64),
            sa.ForeignKey("role.code", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.execute("""
        INSERT INTO userrole (user_id, role_code)
        SELECT id, CASE WHEN is_superuser THEN 'superuser' ELSE 'user' END
        FROM "user"
    """)
    op.drop_column("user", "is_superuser")


def downgrade() -> None:
    op.add_column("user", sa.Column("is_superuser", sa.Boolean()))
    op.execute("""
        UPDATE "user" SET is_superuser = EXISTS (
            SELECT 1 FROM userrole JOIN role ON role.code = userrole.role_code
            WHERE userrole.user_id = "user".id AND role.code = 'superuser' AND role.is_active
        )
    """)
    op.alter_column("user", "is_superuser", nullable=False)
    op.drop_table("userrole")
    op.drop_table("role")
