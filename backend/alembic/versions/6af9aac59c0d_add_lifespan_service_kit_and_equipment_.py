"""add_lifespan_service_kit_and_equipment_asset

Revision ID: 6af9aac59c0d
Revises: e5f6a7b8c9d0
Create Date: 2026-09-04 16:33:13.371559

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '6af9aac59c0d'
down_revision: Union[str, None] = 'e5f6a7b8c9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 给 mm_plm_item_revision 扩充寿命与失效模式字段
    op.add_column(
        'mm_plm_item_revision',
        sa.Column('rated_lifespan_hours', sa.Float(), nullable=True, server_default='0.0', comment='额定寿命小时数 (MTBF/工作小时数，如密封圈300h、填料800h)')
    )
    op.add_column(
        'mm_plm_item_revision',
        sa.Column('failure_mode', sa.String(length=100), nullable=True, comment='典型失效模式 (如 摩擦磨损、高压冲刷气蚀、老化变形、交变疲劳)')
    )
    op.add_column(
        'mm_plm_item_revision',
        sa.Column('maintenance_guide', sa.Text(), nullable=True, comment='拆装与维保更换工艺操作指引')
    )

    # 2. 创建标准化维保服务配件包主表 mm_plm_service_kit
    op.create_table(
        'mm_plm_service_kit',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('kit_code', sa.String(length=50), nullable=False, comment='维保包编码'),
        sa.Column('kit_name', sa.String(length=100), nullable=False, comment='维保包名称'),
        sa.Column('target_material_id', sa.BigInteger(), nullable=True, comment='适用整机或部件主档ID'),
        sa.Column('maintenance_level', sa.String(length=20), nullable=False, server_default='MINOR', comment='维保级别: MINOR(一级小修), MEDIUM(二级中修), MAJOR(三级大修), SPECIAL(专项包)'),
        sa.Column('interval_hours', sa.Float(), nullable=False, server_default='300.0', comment='建议保养工时周期(小时)'),
        sa.Column('suggested_price', sa.Float(), nullable=True, server_default='0.0', comment='官方建议售价(元)'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='RELEASED', comment='状态: DRAFT, RELEASED, OBSOLETE'),
        sa.Column('description', sa.Text(), nullable=True, comment='维保包配置说明与工况适用建议'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['target_material_id'], ['mm_plm_item.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_service_kit_id'), 'mm_plm_service_kit', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_service_kit_is_deleted'), 'mm_plm_service_kit', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_service_kit_kit_code'), 'mm_plm_service_kit', ['kit_code'], unique=True)
    op.create_index(op.f('ix_mm_plm_service_kit_kit_name'), 'mm_plm_service_kit', ['kit_name'], unique=False)
    op.create_index(op.f('ix_mm_plm_service_kit_target_material_id'), 'mm_plm_service_kit', ['target_material_id'], unique=False)

    # 3. 创建维保服务配件包明细表 mm_plm_service_kit_item
    op.create_table(
        'mm_plm_service_kit_item',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('kit_id', sa.BigInteger(), nullable=False, comment='所属维保包ID'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='包含零部件物料ID'),
        sa.Column('quantity', sa.Float(), nullable=False, server_default='1.0', comment='配套数量'),
        sa.Column('unit', sa.String(length=20), nullable=True, server_default='件', comment='计量单位'),
        sa.Column('is_critical', sa.Boolean(), nullable=True, server_default=sa.text('true'), comment='是否关键必换件'),
        sa.Column('notes', sa.String(length=255), nullable=True, comment='更换装配指引或说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['kit_id'], ['mm_plm_service_kit.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_service_kit_item_id'), 'mm_plm_service_kit_item', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_service_kit_item_is_deleted'), 'mm_plm_service_kit_item', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_service_kit_item_kit_id'), 'mm_plm_service_kit_item', ['kit_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_service_kit_item_material_id'), 'mm_plm_service_kit_item', ['material_id'], unique=False)

    # 4. 创建出厂实物机台与一机一档数字孪生表 mm_plm_equipment_asset
    op.create_table(
        'mm_plm_equipment_asset',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('serial_no', sa.String(length=64), nullable=False, comment='专机唯一出厂编号/铭牌序列号 (如 SN-202609-JT75-001)'),
        sa.Column('asset_name', sa.String(length=120), nullable=False, comment='设备资产名称'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='所属产品整机物料ID'),
        sa.Column('bom_id', sa.BigInteger(), nullable=False, comment='绑定的出厂实物生产MBOM ID'),
        sa.Column('customer_name', sa.String(length=120), nullable=True, comment='交付客户单位名称'),
        sa.Column('manufacture_date', sa.Date(), nullable=True, comment='出厂制造日期'),
        sa.Column('commissioning_date', sa.Date(), nullable=True, comment='现场投运启动日期'),
        sa.Column('running_hours', sa.Float(), nullable=False, server_default='0.0', comment='当前累计运行工时 (小时)'),
        sa.Column('qr_token', sa.String(length=64), nullable=False, comment='防伪查询专属Token/二维码凭据'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='RUNNING', comment='设备状态: RUNNING(运行中), MAINTENANCE(维保中), RETIRED(已退役)'),
        sa.Column('contact_person', sa.String(length=60), nullable=True, comment='现场联系人/设备主管'),
        sa.Column('contact_phone', sa.String(length=30), nullable=True, comment='联系电话'),
        sa.Column('notes', sa.Text(), nullable=True, comment='特型工况说明与备注'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['bom_id'], ['mm_plm_bom_header.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('serial_no', 'is_deleted', name='uq_equipment_serial_no')
    )
    op.create_index(op.f('ix_mm_plm_equipment_asset_bom_id'), 'mm_plm_equipment_asset', ['bom_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_equipment_asset_customer_name'), 'mm_plm_equipment_asset', ['customer_name'], unique=False)
    op.create_index(op.f('ix_mm_plm_equipment_asset_id'), 'mm_plm_equipment_asset', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_equipment_asset_is_deleted'), 'mm_plm_equipment_asset', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_equipment_asset_material_id'), 'mm_plm_equipment_asset', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_equipment_asset_qr_token'), 'mm_plm_equipment_asset', ['qr_token'], unique=True)
    op.create_index(op.f('ix_mm_plm_equipment_asset_serial_no'), 'mm_plm_equipment_asset', ['serial_no'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_plm_equipment_asset')
    op.drop_table('mm_plm_service_kit_item')
    op.drop_table('mm_plm_service_kit')
    op.drop_column('mm_plm_item_revision', 'maintenance_guide')
    op.drop_column('mm_plm_item_revision', 'failure_mode')
    op.drop_column('mm_plm_item_revision', 'rated_lifespan_hours')
