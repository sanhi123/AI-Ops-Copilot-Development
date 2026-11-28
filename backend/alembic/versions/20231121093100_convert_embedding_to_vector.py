from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20231121093100'
down_revision = '20231119090000'
branch_labels = None
depends_on = None

def upgrade():
    op.alter_column(
        'doc_chunks',
        'embedding',
        type_=postgresql.VECTOR(dim=384),
        postgresql_using='embedding::vector',
        existing_type=postgresql.ARRAY(sa.Float),
        nullable=False,
    )
    op.create_index('idx_doc_chunks_embedding_hnsw', 'doc_chunks', ['embedding'], postgresql_using='hnsw')

def downgrade():
    op.drop_index('idx_doc_chunks_embedding_hnsw', table_name='doc_chunks')
    op.alter_column(
        'doc_chunks',
        'embedding',
        type_=postgresql.ARRAY(sa.Float),
        postgresql_using='embedding::float[]',
        existing_type=postgresql.VECTOR(dim=384),
        nullable=False,
    )
