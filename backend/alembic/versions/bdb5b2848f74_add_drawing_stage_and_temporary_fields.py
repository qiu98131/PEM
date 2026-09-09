"""add_drawing_stage_and_temporary_fields

Revision ID: bdb5b2848f74
Revises: 4d79a200f737
Create Date: 2026-09-09 16:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'bdb5b2848f74'
down_revision: Union[str, None] = '4d79a200f737'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 扩充 mm_plm_document 主档
    op.add_column(
        'mm_plm_document',
        sa.Column(
            'drawing_stage',
            sa.String(length=30),
            nullable=False,
            server_default='STANDARD',
            comment='图样分类阶段: STANDARD(定型), TEMPORARY(临时非标), PROTOTYPE(试制)',
        ),
    )
    op.add_column(
        'mm_plm_document',
        sa.Column(
            'temp_status',
            sa.String(length=30),
            nullable=True,
            server_default='ACTIVE',
            comment='临时图状态: ACTIVE(生效中), SHELVED(封存休眠)',
        ),
    )
    op.add_column(
        'mm_plm_document',
        sa.Column(
            'project_id',
            sa.BigInteger(),
            nullable=True,
            comment='关联销售项目/订单ID',
        ),
    )
    op.add_column(
        'mm_plm_document',
        sa.Column(
            'project_no',
            sa.String(length=50),
            nullable=True,
            comment='关联合同/项目编号快照',
        ),
    )
    op.add_column(
        'mm_plm_document',
        sa.Column(
            'customer_name',
            sa.String(length=100),
            nullable=True,
            comment='客户名称快照',
        ),
    )
    op.add_column(
        'mm_plm_document',
        sa.Column(
            'prototype_source_id',
            sa.BigInteger(),
            nullable=True,
            comment='转定型来源: 记录原试制图文档ID',
        ),
    )

    op.create_index(op.f('ix_mm_plm_document_drawing_stage'), 'mm_plm_document', ['drawing_stage'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_temp_status'), 'mm_plm_document', ['temp_status'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_project_id'), 'mm_plm_document', ['project_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_project_no'), 'mm_plm_document', ['project_no'], unique=False)
    op.create_foreign_key('fk_mm_plm_document_project_id', 'mm_plm_document', 'mm_erp_project', ['project_id'], ['id'], ondelete='SET NULL')

    # 2. 扩充 mm_plm_document_revision 版本明细
    op.add_column(
        'mm_plm_document_revision',
        sa.Column(
            'drawing_stage',
            sa.String(length=30),
            nullable=False,
            server_default='STANDARD',
            comment='本版本图样阶段',
        ),
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column(
            'temp_status',
            sa.String(length=30),
            nullable=True,
            server_default='ACTIVE',
            comment='本版本临时图状态',
        ),
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column(
            'project_no',
            sa.String(length=50),
            nullable=True,
            comment='关联合同/项目编号快照',
        ),
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column(
            'customer_name',
            sa.String(length=100),
            nullable=True,
            comment='客户名称快照',
        ),
    )


def downgrade() -> None:
    # 2. 回退 mm_plm_document_revision
    op.drop_column('mm_plm_document_revision', 'customer_name')
    op.drop_column('mm_plm_document_revision', 'project_no')
    op.drop_column('mm_plm_document_revision', 'temp_status')
    op.drop_column('mm_plm_document_revision', 'drawing_stage')

    # 1. 回退 mm_plm_document
    op.drop_constraint('fk_mm_plm_document_project_id', 'mm_plm_document', type_='foreignkey')
    op.drop_index(op.f('ix_mm_plm_document_project_no'), table_name='mm_plm_document')
    op.drop_index(op.f('ix_mm_plm_document_project_id'), table_name='mm_plm_document')
    op.drop_index(op.f('ix_mm_plm_document_temp_status'), table_name='mm_plm_document')
    op.drop_index(op.f('ix_mm_plm_document_drawing_stage'), table_name='mm_plm_document')

    op.drop_column('mm_plm_document', 'prototype_source_id')
    op.drop_column('mm_plm_document', 'customer_name')
    op.drop_column('mm_plm_document', 'project_no')
    op.drop_column('mm_plm_document', 'project_id')
    op.drop_column('mm_plm_document', 'temp_status')
    op.drop_column('mm_plm_document', 'drawing_stage')
