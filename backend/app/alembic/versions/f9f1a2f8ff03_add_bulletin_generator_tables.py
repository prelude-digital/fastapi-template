"""Add bulletin generator tables

Revision ID: f9f1a2f8ff03
Revises: d98dd8ec85a3
Create Date: 2025-01-26 05:36:59.000000

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'f9f1a2f8ff03'
down_revision = 'd98dd8ec85a3'
branch_labels = None
depends_on = None


def upgrade():
    # Create feedcollection table
    op.create_table(
        'feedcollection',
        sa.Column('name', sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column('description', sqlmodel.sql.sqltypes.AutoString(length=1000), nullable=True),
        sa.Column('feeds_config', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create bulletin table
    op.create_table(
        'bulletin',
        sa.Column('title', sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column('feeds_config_hash', sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.Column('pdf_url', sqlmodel.sql.sqltypes.AutoString(length=500), nullable=True),
        sa.Column('status', sqlmodel.sql.sqltypes.AutoString(length=50), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('feed_collection_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(['feed_collection_id'], ['feedcollection.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['owner_id'], ['user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create bulletinarticle table
    op.create_table(
        'bulletinarticle',
        sa.Column('article_url', sqlmodel.sql.sqltypes.AutoString(length=1000), nullable=False),
        sa.Column('article_title', sqlmodel.sql.sqltypes.AutoString(length=500), nullable=False),
        sa.Column('published_date', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=True),
        sa.Column('content_hash', sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.Column('section_name', sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('bulletin_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(['bulletin_id'], ['bulletin.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    # Drop tables in reverse order due to foreign key constraints
    op.drop_table('bulletinarticle')
    op.drop_table('bulletin')
    op.drop_table('feedcollection')