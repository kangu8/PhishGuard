"""Keep a local review separate from the engine's immutable evidence."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute(
        "CREATE TABLE reviews(job TEXT PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE, label TEXT NOT NULL CHECK(label IN ('legitimate','suspicious','fraud')))"
    )
    op.execute("CREATE INDEX jobs_owner_hash ON jobs(owner,sha256)")


def downgrade():
    op.execute("DROP INDEX jobs_owner_hash")
    op.execute("DROP TABLE reviews")
