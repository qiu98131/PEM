"""add_erp_partner_and_warehouse_tables

Revision ID: e5f6g7h8i9j0
Revises: d4e5f6g7h8i9
Create Date: 2026-09-01 10:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e5f6g7h8i9j0'
down_revision: Union[str, None] = 'd4e5f6g7h8i9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建客户主数据表 mm_erp_customer
    op.create_table(
        'mm_erp_customer',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('customer_code', sa.String(length=50), nullable=False, comment='客户编码'),
        sa.Column('customer_name', sa.String(length=100), nullable=False, comment='客户全称'),
        sa.Column('short_name', sa.String(length=50), nullable=True, comment='客户简称'),
        sa.Column('industry', sa.String(length=50), nullable=True, comment='行业领域'),
        sa.Column('contact_person', sa.String(length=50), nullable=True, comment='主要联系人'),
        sa.Column('contact_phone', sa.String(length=50), nullable=True, comment='联系电话'),
        sa.Column('email', sa.String(length=50), nullable=True, comment='联系邮箱'),
        sa.Column('address', sa.String(length=200), nullable=True, comment='客户企业地址'),
        sa.Column('status', sa.Integer(), server_default='1', nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='技术要求与商务备注'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('customer_code', name='uq_erp_customer_code')
    )
    op.create_index('ix_mm_erp_customer_customer_code', 'mm_erp_customer', ['customer_code'])
    op.create_index('ix_mm_erp_customer_customer_name', 'mm_erp_customer', ['customer_name'])

    # 2. 创建供应商主数据表 mm_erp_supplier
    op.create_table(
        'mm_erp_supplier',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('supplier_code', sa.String(length=50), nullable=False, comment='供应商编码'),
        sa.Column('supplier_name', sa.String(length=100), nullable=False, comment='供应商全称'),
        sa.Column('short_name', sa.String(length=50), nullable=True, comment='供应商简称'),
        sa.Column('supplier_type', sa.String(length=30), server_default='STANDARD_PARTS', nullable=False, comment='类别: RAW_MATERIAL, STANDARD_PARTS, OUTSOURCE_MACHINING, EQUIPMENT'),
        sa.Column('contact_person', sa.String(length=50), nullable=True, comment='对接联系人'),
        sa.Column('contact_phone', sa.String(length=50), nullable=True, comment='联系电话'),
        sa.Column('email', sa.String(length=50), nullable=True, comment='联系邮箱'),
        sa.Column('address', sa.String(length=200), nullable=True, comment='供应商经营地址'),
        sa.Column('status', sa.Integer(), server_default='1', nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='供货资质与质量评价备注'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('supplier_code', name='uq_erp_supplier_code')
    )
    op.create_index('ix_mm_erp_supplier_supplier_code', 'mm_erp_supplier', ['supplier_code'])
    op.create_index('ix_mm_erp_supplier_supplier_name', 'mm_erp_supplier', ['supplier_name'])

    # 3. 创建仓库主数据表 mm_erp_warehouse
    op.create_table(
        'mm_erp_warehouse',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('warehouse_code', sa.String(length=50), nullable=False, comment='仓库编码'),
        sa.Column('warehouse_name', sa.String(length=100), nullable=False, comment='仓库名称'),
        sa.Column('warehouse_type', sa.String(length=30), server_default='RAW_AND_FINISHED', nullable=False, comment='仓库类型'),
        sa.Column('is_default', sa.Boolean(), server_default='true', nullable=False, comment='是否默认主库'),
        sa.Column('manager_name', sa.String(length=50), nullable=True, comment='库管负责人'),
        sa.Column('location_desc', sa.String(length=200), nullable=True, comment='厂区地理位置'),
        sa.Column('status', sa.Integer(), server_default='1', nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='仓储管理要求'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('warehouse_code', name='uq_erp_warehouse_code')
    )
    op.create_index('ix_mm_erp_warehouse_warehouse_code', 'mm_erp_warehouse', ['warehouse_code'])

    # 4. 创建库位储位表 mm_erp_storage_location
    op.create_table(
        'mm_erp_storage_location',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('warehouse_id', sa.BigInteger(), nullable=False, comment='所属仓库ID'),
        sa.Column('location_code', sa.String(length=50), nullable=False, comment='库位编码'),
        sa.Column('location_name', sa.String(length=100), nullable=False, comment='库位名称'),
        sa.Column('is_default', sa.Boolean(), server_default='false', nullable=False, comment='是否默认储位'),
        sa.Column('status', sa.Integer(), server_default='1', nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='储位说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['warehouse_id'], ['mm_erp_warehouse.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_mm_erp_storage_location_warehouse_id', 'mm_erp_storage_location', ['warehouse_id'])
    op.create_index('ix_mm_erp_storage_location_location_code', 'mm_erp_storage_location', ['location_code'])

    # 5. Project 表增加 customer_id 外键
    op.add_column('mm_erp_project', sa.Column('customer_id', sa.BigInteger(), nullable=True, comment='关联客户主档ID'))
    op.create_foreign_key('fk_project_customer_id', 'mm_erp_project', 'mm_erp_customer', ['customer_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_erp_project_customer_id', 'mm_erp_project', ['customer_id'])

    # 6. ItemRevision 增加 supplier_id 外键
    op.add_column('mm_plm_item_revision', sa.Column('supplier_id', sa.BigInteger(), nullable=True, comment='默认优选供应商ID'))
    op.create_foreign_key('fk_item_revision_supplier_id', 'mm_plm_item_revision', 'mm_erp_supplier', ['supplier_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_plm_item_revision_supplier_id', 'mm_plm_item_revision', ['supplier_id'])

    # 7. StockMovement 增加 warehouse_id, storage_location_id 外键
    op.add_column('mm_erp_stock_movement', sa.Column('warehouse_id', sa.BigInteger(), nullable=True, comment='关联仓库ID'))
    op.add_column('mm_erp_stock_movement', sa.Column('storage_location_id', sa.BigInteger(), nullable=True, comment='关联库位ID'))
    op.create_foreign_key('fk_stock_movement_warehouse_id', 'mm_erp_stock_movement', 'mm_erp_warehouse', ['warehouse_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_stock_movement_storage_location_id', 'mm_erp_stock_movement', 'mm_erp_storage_location', ['storage_location_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_erp_stock_movement_warehouse_id', 'mm_erp_stock_movement', ['warehouse_id'])
    op.create_index('ix_mm_erp_stock_movement_storage_location_id', 'mm_erp_stock_movement', ['storage_location_id'])


def downgrade() -> None:
    op.drop_constraint('fk_stock_movement_storage_location_id', 'mm_erp_stock_movement', type_='foreignkey')
    op.drop_constraint('fk_stock_movement_warehouse_id', 'mm_erp_stock_movement', type_='foreignkey')
    op.drop_column('mm_erp_stock_movement', 'storage_location_id')
    op.drop_column('mm_erp_stock_movement', 'warehouse_id')

    op.drop_constraint('fk_item_revision_supplier_id', 'mm_plm_item_revision', type_='foreignkey')
    op.drop_column('mm_plm_item_revision', 'supplier_id')

    op.drop_constraint('fk_project_customer_id', 'mm_erp_project', type_='foreignkey')
    op.drop_column('mm_erp_project', 'customer_id')

    op.drop_table('mm_erp_storage_location')
    op.drop_table('mm_erp_warehouse')
    op.drop_table('mm_erp_supplier')
    op.drop_table('mm_erp_customer')
