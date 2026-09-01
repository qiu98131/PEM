"""add_form_design_tables

Revision ID: e6c539df74f5
Revises: d5b428cf63e4
Create Date: 2026-08-28 09:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e6c539df74f5'
down_revision: Union[str, None] = 'd5b428cf63e4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 表单设计表 mm_base_form_design
    op.create_table(
        'mm_base_form_design',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('form_code', sa.String(length=100), nullable=False, comment='表单唯一编码'),
        sa.Column('form_name', sa.String(length=200), nullable=False, comment='表单名称'),
        sa.Column('category', sa.String(length=50), nullable=False, server_default='PLM', comment='所属子系统/分类'),
        sa.Column('description', sa.Text(), nullable=True, comment='表单描述'),
        sa.Column('form_schema', sa.JSON(), nullable=False, comment='表单 JSON Schema 配置'),
        sa.Column('form_type', sa.String(length=50), nullable=False, server_default='DYNAMIC', comment='表单类型'),
        sa.Column('version', sa.String(length=20), nullable=False, server_default='V1.0', comment='版本号'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='DRAFT', comment='状态'),
        sa.Column('icon', sa.String(length=50), nullable=True, server_default='Document', comment='图标'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_form_design_id'), 'mm_base_form_design', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_form_design_form_code'), 'mm_base_form_design', ['form_code'], unique=True)
    op.create_index(op.f('ix_mm_base_form_design_is_deleted'), 'mm_base_form_design', ['is_deleted'], unique=False)

    # 2. 表单填报数据收集实例表 mm_base_form_data
    op.create_table(
        'mm_base_form_data',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('form_id', sa.String(length=50), nullable=False, comment='关联表单ID'),
        sa.Column('form_code', sa.String(length=100), nullable=False, comment='表单编码快照'),
        sa.Column('form_name', sa.String(length=200), nullable=True, comment='表单名称快照'),
        sa.Column('form_data', sa.JSON(), nullable=False, comment='填报的实体数据'),
        sa.Column('submitter_name', sa.String(length=100), nullable=True, comment='填报人姓名'),
        sa.Column('submitter_dept', sa.String(length=100), nullable=True, comment='填报人部门'),
        sa.Column('version', sa.String(length=20), nullable=False, server_default='V1.0', comment='版本'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='SUBMITTED', comment='状态'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_form_data_id'), 'mm_base_form_data', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_form_data_form_id'), 'mm_base_form_data', ['form_id'], unique=False)
    op.create_index(op.f('ix_mm_base_form_data_form_code'), 'mm_base_form_data', ['form_code'], unique=False)
    op.create_index(op.f('ix_mm_base_form_data_is_deleted'), 'mm_base_form_data', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_base_form_data')
    op.drop_table('mm_base_form_design')
