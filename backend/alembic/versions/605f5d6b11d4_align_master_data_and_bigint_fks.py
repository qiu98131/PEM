"""align_master_data_and_bigint_fks

Revision ID: 605f5d6b11d4
Revises: e7f8a9b0c1d2
Create Date: 2026-09-03 15:09:56.765186

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '605f5d6b11d4'
down_revision: Union[str, None] = 'e7f8a9b0c1d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为 ERP 主数据表添加 version 与 sort_code 字段
    op.add_column('mm_erp_customer', sa.Column('version', sa.String(length=20), server_default='V1.0', nullable=False, comment='主档版本'))
    op.add_column('mm_erp_customer', sa.Column('sort_code', sa.Integer(), server_default='10', nullable=False, comment='排序码'))

    op.add_column('mm_erp_supplier', sa.Column('version', sa.String(length=20), server_default='V1.0', nullable=False, comment='主档版本'))
    op.add_column('mm_erp_supplier', sa.Column('sort_code', sa.Integer(), server_default='10', nullable=False, comment='排序码'))

    op.add_column('mm_erp_warehouse', sa.Column('version', sa.String(length=20), server_default='V1.0', nullable=False, comment='主档版本'))
    op.add_column('mm_erp_warehouse', sa.Column('sort_code', sa.Integer(), server_default='10', nullable=False, comment='排序码'))

    op.add_column('mm_erp_storage_location', sa.Column('sort_code', sa.Integer(), server_default='10', nullable=False, comment='排序码'))

    # 2. 将全站外键列类型安全提升为 BIGINT
    fk_type_adjustments = [
        ('mm_plm_bom_header', 'material_id'),
        ('mm_plm_bom_header', 'item_revision_id'),
        ('mm_plm_bom_item', 'bom_id'),
        ('mm_plm_bom_item', 'child_material_id'),
        ('mm_plm_bom_item', 'child_revision_id'),
        ('mm_plm_document', 'current_revision_id'),
        ('mm_plm_document_revision', 'document_id'),
        ('mm_plm_item_document', 'item_id'),
        ('mm_plm_item_document', 'document_id'),
        ('mm_plm_item_document', 'doc_revision_id'),
        ('mm_plm_item', 'current_revision_id'),
        ('mm_plm_item_revision', 'item_id'),
        ('mm_plm_item_revision', 'document_id'),
        ('mm_plm_item_revision', 'doc_revision_id'),
        ('mm_base_organize', 'parent_id'),
        ('mm_base_organize', 'manager_id'),
        ('mm_base_position', 'organize_id'),
        ('mm_base_user_role', 'user_id'),
        ('mm_base_user_role', 'role_id'),
        ('mm_base_permission', 'parent_id'),
        ('mm_base_role_permission', 'role_id'),
        ('mm_base_role_permission', 'permission_id'),
        ('mm_base_role_dept', 'role_id'),
        ('mm_base_role_dept', 'dept_id'),
        ('mm_base_dataset', 'data_source_id'),
        ('mm_base_data_service', 'dataset_id'),
        ('mm_erp_project', 'target_material_id'),
        ('mm_erp_project', 'bom_id'),
        ('mm_mes_pressure_test', 'project_id'),
        ('mm_mes_pressure_test', 'work_order_id'),
    ]

    for table, col in fk_type_adjustments:
        op.alter_column(table, col, existing_type=sa.Integer(), type_=sa.BigInteger())


def downgrade() -> None:
    # 回退降级
    op.drop_column('mm_erp_storage_location', 'sort_code')
    op.drop_column('mm_erp_warehouse', 'sort_code')
    op.drop_column('mm_erp_warehouse', 'version')
    op.drop_column('mm_erp_supplier', 'sort_code')
    op.drop_column('mm_erp_supplier', 'version')
    op.drop_column('mm_erp_customer', 'sort_code')
    op.drop_column('mm_erp_customer', 'version')
