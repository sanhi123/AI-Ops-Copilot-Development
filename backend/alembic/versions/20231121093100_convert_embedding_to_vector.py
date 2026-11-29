from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = '20231121093100'
down_revision = '20231119090000'
branch_labels = None
depends_on = None

def upgrade():
    op.alter_column(
        'doc_chunks',
        'embedding',
        type_=Vector(384),
        postgresql_using='embedding::vector',
        existing_type=postgresql.ARRAY(sa.Float),
        nullable=False,
    )
    op.create_index(
        'idx_doc_chunks_embedding_hnsw',
        'doc_chunks',
        ['embedding'],
        postgresql_using='hnsw',
        postgresql_with={'m': 16, 'ef_construction': 200},
        postgresql_ops={'embedding': 'vector_cosine_ops'},
    )

def downgrade():
    op.drop_index('idx_doc_chunks_embedding_hnsw', table_name='doc_chunks')
    op.alter_column(
        'doc_chunks',
        'embedding',
        type_=postgresql.ARRAY(sa.Float),
        postgresql_using='embedding::float[]',
        existing_type=Vector(384),
        nullable=False,
    )
