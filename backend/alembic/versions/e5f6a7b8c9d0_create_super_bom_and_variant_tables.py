"""create_super_bom_and_variant_tables

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-09-04 14:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e5f6a7b8c9d0'
down_revision: Union[str, None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建选配特征表 mm_plm_variant_feature
    op.create_table(
        'mm_plm_variant_feature',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('feature_code', sa.String(length=50), nullable=False, comment='特征编码'),
        sa.Column('feature_name', sa.String(length=100), nullable=False, comment='特征名称'),
        sa.Column('data_type', sa.String(length=20), nullable=False, server_default='STRING', comment='数据类型'),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default='true', comment='是否必选'),
        sa.Column('sort_order', sa.Float(), nullable=False, server_default='0.0', comment='界面排序'),
        sa.Column('description', sa.String(length=255), nullable=True, comment='特征说明'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_variant_feature_feature_code'), 'mm_plm_variant_feature', ['feature_code'], unique=True)

    # 2. 创建选配选项表 mm_plm_variant_option
    op.create_table(
        'mm_plm_variant_option',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('feature_id', sa.BigInteger(), nullable=False, comment='所属特征ID'),
        sa.Column('option_code', sa.String(length=50), nullable=False, comment='选项代码'),
        sa.Column('option_name', sa.String(length=100), nullable=False, comment='选项名称'),
        sa.Column('spec_value', sa.String(length=100), nullable=True, comment='参数物理值'),
        sa.Column('cost_factor', sa.Float(), nullable=False, server_default='1.0', comment='成本加价系数'),
        sa.Column('sort_order', sa.Float(), nullable=False, server_default='0.0', comment='选项排序'),
        sa.Column('description', sa.String(length=255), nullable=True, comment='选项说明'),
        sa.ForeignKeyConstraint(['feature_id'], ['mm_plm_variant_feature.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('feature_id', 'option_code', 'is_deleted', name='uq_variant_feature_option')
    )
    op.create_index(op.f('ix_mm_plm_variant_option_feature_id'), 'mm_plm_variant_option', ['feature_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_variant_option_option_code'), 'mm_plm_variant_option', ['option_code'], unique=False)

    # 3. 创建超级 BOM 子项规则表 mm_plm_super_bom_rule
    op.create_table(
        'mm_plm_super_bom_rule',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.Column('bom_item_id', sa.BigInteger(), nullable=False, comment='所属BOM子项行ID'),
        sa.Column('rule_type', sa.String(length=20), nullable=False, server_default='INCLUDE', comment='规则类型'),
        sa.Column('rule_expression', sa.String(length=500), nullable=False, comment='布尔规则表达式'),
        sa.Column('mutex_group', sa.String(length=50), nullable=True, comment='互斥组标识'),
        sa.Column('description', sa.String(length=255), nullable=True, comment='规则业务说明'),
        sa.ForeignKeyConstraint(['bom_item_id'], ['mm_plm_bom_item.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_super_bom_rule_bom_item_id'), 'mm_plm_super_bom_rule', ['bom_item_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_super_bom_rule_mutex_group'), 'mm_plm_super_bom_rule', ['mutex_group'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_plm_super_bom_rule')
    op.drop_table('mm_plm_variant_option')
    op.drop_table('mm_plm_variant_feature')
