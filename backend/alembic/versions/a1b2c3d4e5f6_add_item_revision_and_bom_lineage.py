"""add_item_revision_and_bom_lineage

Revision ID: a1b2c3d4e5f6
Revises: f7d640ef8506
Create Date: 2026-09-01 09:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'f7d640ef8506'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建物料工程版本表 mm_plm_item_revision
    op.create_table(
        'mm_plm_item_revision',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('item_id', sa.BigInteger(), nullable=False, comment='所属物料ID'),
        sa.Column('revision', sa.String(length=20), server_default='A', nullable=False, comment='版本标识 (A, B, C, V1.0)'),
        sa.Column('lifecycle_state', sa.String(length=30), server_default='DRAFT', nullable=False, comment='生命周期: DRAFT, IN_REVIEW, RELEASED, OBSOLETE'),
        sa.Column('spec', sa.String(length=100), nullable=True, comment='规格型号'),
        sa.Column('material_type', sa.String(length=50), nullable=True, comment='材质'),
        sa.Column('pressure_rating', sa.String(length=50), nullable=True, comment='耐压等级'),
        sa.Column('drawing_no', sa.String(length=50), nullable=True, comment='图纸编号'),
        sa.Column('drawing_url', sa.String(length=255), nullable=True, comment='图纸路径/预览URL'),
        sa.Column('cost_price', sa.Float(), server_default='0.0', nullable=True, comment='标准成本单价'),
        sa.Column('safety_stock', sa.Float(), server_default='0.0', nullable=True, comment='安全库存'),
        sa.Column('stock_qty', sa.Float(), server_default='0.0', nullable=True, comment='当前库存'),
        sa.Column('weight', sa.Float(), nullable=True, comment='单重 (kg)'),
        sa.Column('change_order_no', sa.String(length=50), nullable=True, comment='关联变更单号 (ECO/ECN)'),
        sa.Column('effective_date', sa.DateTime(), nullable=True, comment='发布生效时间'),
        sa.Column('notes', sa.Text(), nullable=True, comment='本版本改版履历说明'),
        sa.Column('is_current', sa.Boolean(), server_default='true', nullable=False, comment='是否当前生效版本'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['item_id'], ['mm_plm_item.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('item_id', 'revision', 'is_deleted', name='uq_item_revision')
    )
    op.create_index('ix_mm_plm_item_revision_item_id', 'mm_plm_item_revision', ['item_id'])

    # 2. 为 mm_plm_item 表补充 current_revision_id 字段
    op.add_column('mm_plm_item', sa.Column('current_revision_id', sa.BigInteger(), nullable=True, comment='当前生效Revision ID'))

    # 3. 升级 mm_plm_bom_header
    op.add_column('mm_plm_bom_header', sa.Column('bom_family_id', sa.String(length=64), nullable=True, comment='BOM家族谱系标识'))
    op.add_column('mm_plm_bom_header', sa.Column('item_revision_id', sa.BigInteger(), nullable=True, comment='母件版本ID'))
    op.add_column('mm_plm_bom_header', sa.Column('bom_type', sa.String(length=20), server_default='MBOM', nullable=False, comment='BOM类型: EBOM, MBOM, PBOM'))
    op.add_column('mm_plm_bom_header', sa.Column('is_current_effective', sa.Boolean(), server_default='true', nullable=False, comment='是否当前生效发布版'))
    op.add_column('mm_plm_bom_header', sa.Column('effective_from', sa.DateTime(), nullable=True, comment='生效起始时间'))
    op.add_column('mm_plm_bom_header', sa.Column('effective_to', sa.DateTime(), nullable=True, comment='生效截止时间'))
    op.add_column('mm_plm_bom_header', sa.Column('change_order_no', sa.String(length=50), nullable=True, comment='关联ECO/ECN单号'))
    op.create_index('ix_mm_plm_bom_header_bom_family_id', 'mm_plm_bom_header', ['bom_family_id'])
    op.create_unique_constraint('uq_material_bom_version', 'mm_plm_bom_header', ['material_id', 'version', 'is_deleted'])

    # 4. 升级 mm_plm_bom_item
    op.add_column('mm_plm_bom_item', sa.Column('child_revision_id', sa.BigInteger(), nullable=True, comment='子项版本ID'))
    op.add_column('mm_plm_bom_item', sa.Column('unit', sa.String(length=20), server_default='件', nullable=False, comment='用量单位'))
    op.add_column('mm_plm_bom_item', sa.Column('is_substitute', sa.Boolean(), server_default='false', nullable=False, comment='是否替代件'))
    op.add_column('mm_plm_bom_item', sa.Column('substitute_group', sa.String(length=50), nullable=True, comment='替代料组'))


def downgrade() -> None:
    op.drop_column('mm_plm_bom_item', 'substitute_group')
    op.drop_column('mm_plm_bom_item', 'is_substitute')
    op.drop_column('mm_plm_bom_item', 'unit')
    op.drop_column('mm_plm_bom_item', 'child_revision_id')

    op.drop_constraint('uq_material_bom_version', 'mm_plm_bom_header', type_='unique')
    op.drop_index('ix_mm_plm_bom_header_bom_family_id', table_name='mm_plm_bom_header')
    op.drop_column('mm_plm_bom_header', 'change_order_no')
    op.drop_column('mm_plm_bom_header', 'effective_to')
    op.drop_column('mm_plm_bom_header', 'effective_from')
    op.drop_column('mm_plm_bom_header', 'is_current_effective')
    op.drop_column('mm_plm_bom_header', 'bom_type')
    op.drop_column('mm_plm_bom_header', 'item_revision_id')
    op.drop_column('mm_plm_bom_header', 'bom_family_id')

    op.drop_column('mm_plm_item', 'current_revision_id')
    op.drop_table('mm_plm_item_revision')
