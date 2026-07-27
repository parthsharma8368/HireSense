"""add_timestamps_to_candidates_and_jobs

Revision ID: 6c4e21d767aa
Revises: e4c0b1c05d73
Create Date: 2026-07-20 22:54:45.100595

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6c4e21d767aa'
down_revision: Union[str, Sequence[str], None] = 'e4c0b1c05d73'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    
    # Check jobs columns
    jobs_cols = [c['name'] for c in inspector.get_columns('jobs')]
    # Check candidates columns
    candidates_cols = [c['name'] for c in inspector.get_columns('candidates')]
    
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        if 'created_at' not in jobs_cols:
            batch_op.add_column(sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')))
        if 'updated_at' not in jobs_cols:
            batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')))

    with op.batch_alter_table('candidates', schema=None) as batch_op:
        if 'created_at' not in candidates_cols:
            batch_op.add_column(sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')))
        if 'updated_at' not in candidates_cols:
            batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('candidates', schema=None) as batch_op:
        batch_op.drop_column('updated_at')
        batch_op.drop_column('created_at')

    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.drop_column('updated_at')
        batch_op.drop_column('created_at')

