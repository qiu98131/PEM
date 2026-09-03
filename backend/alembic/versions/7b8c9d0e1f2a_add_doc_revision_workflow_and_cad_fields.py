"""add_doc_revision_workflow_and_cad_fields

Revision ID: 7b8c9d0e1f2a
Revises: 9aa496113afe
Create Date: 2026-09-03 09:15:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '7b8c9d0e1f2a'
down_revision: Union[str, None] = '9aa496113afe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为 mm_plm_document_revision 增加 CAD与工作流字段
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('file_hash', sa.String(length=64), nullable=True, comment='源文件 SHA256 哈希校验码')
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('cad_software', sa.String(length=50), server_default='CAXA', nullable=True, comment='CAD设计软件: CAXA, SOLIDWORKS, AUTOCAD, OTHER')
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('cad_drawing_type', sa.String(length=50), server_default='PART_DRAWING', nullable=True, comment='图纸分类: PART_DRAWING, ASSEMBLY_DRAWING, SCHEMATIC')
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('flow_instance_id', sa.BigInteger(), nullable=True, comment='关联工作流审批实例ID')
    )
    op.create_index('ix_mm_plm_doc_rev_flow_instance_id', 'mm_plm_document_revision', ['flow_instance_id'])


def downgrade() -> None:
    op.drop_index('ix_mm_plm_doc_rev_flow_instance_id', table_name='mm_plm_document_revision')
    op.drop_column('mm_plm_document_revision', 'flow_instance_id')
    op.drop_column('mm_plm_document_revision', 'cad_drawing_type')
    op.drop_column('mm_plm_document_revision', 'cad_software')
    op.drop_column('mm_plm_document_revision', 'file_hash')
