"""Initial organization and workspace schema."""
from alembic import op
from app.database import Base
from app import models  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

_INITIAL_TABLES = [
    Base.metadata.tables[name]
    for name in ("organizations", "users", "projects", "conversations", "messages", "audit_events")
]


def upgrade() -> None:
    # Keep this migration immutable as later models are added to metadata.
    Base.metadata.create_all(bind=op.get_bind(), tables=_INITIAL_TABLES)


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), tables=list(reversed(_INITIAL_TABLES)))
