"""add pgvector extension and knowledge_chunks table

Revision ID: 20261202_02
Revises: 20261202_01
Create Date: 2026-12-02 18:35:00
"""

from alembic import op

revision = "20261202_02"
down_revision = "20261202_01"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS knowledge_chunks (
            id TEXT PRIMARY KEY,
            doc_code VARCHAR(80) NOT NULL,
            title VARCHAR(255) NOT NULL,
            article_ref VARCHAR(120) NOT NULL,
            content TEXT NOT NULL,
            embedding vector(384) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_embedding_hnsw
        ON knowledge_chunks USING hnsw (embedding vector_cosine_ops)
        """
    )


def downgrade():
    op.execute("DROP INDEX IF EXISTS ix_knowledge_chunks_embedding_hnsw")
    op.execute("DROP TABLE IF EXISTS knowledge_chunks")
