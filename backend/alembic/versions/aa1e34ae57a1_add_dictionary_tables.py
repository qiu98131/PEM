"""add_dictionary_tables

Revision ID: aa1e34ae57a1
Revises: 11eb2cae03d8
Create Date: 2026-08-27 15:31:33.295865

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'aa1e34ae57a1'
down_revision: Union[str, None] = '11eb2cae03d8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建字典类型与分类表 mm_base_dictionary_type
    op.create_table(
        'mm_base_dictionary_type',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('parent_id', sa.BigInteger(), nullable=True, comment='父级分类ID'),
        sa.Column('name', sa.String(length=100), nullable=False, comment='字典类型/分类名称'),
        sa.Column('code', sa.String(length=100), nullable=False, comment='字典类型唯一编码'),
        sa.Column('is_tree', sa.Boolean(), nullable=False, server_default='false', comment='是否树形层级字典'),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0', comment='排序号'),
        sa.Column('status', sa.Integer(), nullable=False, server_default='1', comment='状态: 1启用 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='备注说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['parent_id'], ['mm_base_dictionary_type.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_dictionary_type_id'), 'mm_base_dictionary_type', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_dictionary_type_code'), 'mm_base_dictionary_type', ['code'], unique=True)
    op.create_index(op.f('ix_mm_base_dictionary_type_parent_id'), 'mm_base_dictionary_type', ['parent_id'], unique=False)
    op.create_index(op.f('ix_mm_base_dictionary_type_is_deleted'), 'mm_base_dictionary_type', ['is_deleted'], unique=False)

    # 2. 创建字典数据项表 mm_base_dictionary_data
    op.create_table(
        'mm_base_dictionary_data',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('type_id', sa.BigInteger(), nullable=False, comment='所属字典类型ID'),
        sa.Column('type_code', sa.String(length=100), nullable=False, comment='字典类型编码'),
        sa.Column('parent_id', sa.BigInteger(), nullable=True, comment='父级字典项ID'),
        sa.Column('label', sa.String(length=100), nullable=False, comment='字典项显示文本'),
        sa.Column('value', sa.String(length=100), nullable=False, comment='字典项存储键值'),
        sa.Column('css_tag', sa.String(length=50), nullable=True, server_default='default', comment='Tag标签样式'),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0', comment='排序号'),
        sa.Column('status', sa.Integer(), nullable=False, server_default='1', comment='状态: 1启用 0停用'),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default='false', comment='是否默认值'),
        sa.Column('notes', sa.Text(), nullable=True, comment='备注说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['parent_id'], ['mm_base_dictionary_data.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['type_id'], ['mm_base_dictionary_type.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_dictionary_data_id'), 'mm_base_dictionary_data', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_dictionary_data_type_id'), 'mm_base_dictionary_data', ['type_id'], unique=False)
    op.create_index(op.f('ix_mm_base_dictionary_data_type_code'), 'mm_base_dictionary_data', ['type_code'], unique=False)
    op.create_index(op.f('ix_mm_base_dictionary_data_parent_id'), 'mm_base_dictionary_data', ['parent_id'], unique=False)
    op.create_index(op.f('ix_mm_base_dictionary_data_is_deleted'), 'mm_base_dictionary_data', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_base_dictionary_data')
    op.drop_table('mm_base_dictionary_type')
