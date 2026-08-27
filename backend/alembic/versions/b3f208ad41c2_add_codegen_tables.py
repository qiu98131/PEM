"""add_codegen_tables

Revision ID: b3f208ad41c2
Revises: aa1e34ae57a1
Create Date: 2026-08-27 16:01:45.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b3f208ad41c2'
down_revision: Union[str, None] = 'aa1e34ae57a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mm_base_codegen_config',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('table_name', sa.String(length=100), nullable=False, comment='物理数据表名'),
        sa.Column('table_comment', sa.String(length=200), nullable=True, comment='表描述/业务名称'),
        sa.Column('subsystem', sa.String(length=50), nullable=False, server_default='plm', comment='所属子系统'),
        sa.Column('module_name', sa.String(length=50), nullable=False, comment='模块名称'),
        sa.Column('business_name', sa.String(length=100), nullable=False, comment='业务名称中文'),
        sa.Column('class_name', sa.String(length=100), nullable=False, comment='Python/TS 类名'),
        sa.Column('author', sa.String(length=50), nullable=False, server_default='Antigravity', comment='开发者签名'),
        sa.Column('route_path', sa.String(length=100), nullable=False, comment='前端路由/后端API路径'),
        sa.Column('permission_prefix', sa.String(length=100), nullable=False, comment='权限前缀'),
        sa.Column('field_configs', sa.JSON(), nullable=False, comment='字段元数据与控件映射配置列表'),
        sa.Column('notes', sa.Text(), nullable=True, comment='备注说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_codegen_config_id'), 'mm_base_codegen_config', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_codegen_config_table_name'), 'mm_base_codegen_config', ['table_name'], unique=True)
    op.create_index(op.f('ix_mm_base_codegen_config_is_deleted'), 'mm_base_codegen_config', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_base_codegen_config')
