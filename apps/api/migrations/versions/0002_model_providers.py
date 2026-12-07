"""Add organization-scoped model provider credentials."""
from alembic import op
from app.models import ModelProvider

revision = "0002_model_providers"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ModelProvider.__table__.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    ModelProvider.__table__.drop(bind=op.get_bind(), checkfirst=True)
