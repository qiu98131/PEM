"""add_ecn_tables

Revision ID: c3d4e5f6g7h8
Revises: b2c3d4e5f6g7
Create Date: 2026-09-01 09:40:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c3d4e5f6g7h8'
down_revision: Union[str, None] = 'b2c3d4e5f6g7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建工程变更主单表 mm_plm_ecn
    op.create_table(
        'mm_plm_ecn',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('ecn_no', sa.String(length=50), nullable=False, comment='工程变更单号'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='变更主题/标题'),
        sa.Column('change_type', sa.String(length=30), server_default='DESIGN', nullable=False, comment='变更类型: DESIGN, PROCESS, QUALITY, COST, SUBSTITUTE'),
        sa.Column('change_reason', sa.Text(), nullable=False, comment='变更原因及背景详细说明'),
        sa.Column('urgency_level', sa.String(length=20), server_default='NORMAL', nullable=False, comment='紧急程度: NORMAL, URGENT, CRITICAL'),
        sa.Column('status', sa.String(length=30), server_default='DRAFT', nullable=False, comment='状态: DRAFT, IN_REVIEW, EXECUTING, EFFECTIVE, REJECTED'),
        sa.Column('applicant_id', sa.BigInteger(), nullable=True, comment='申请人用户ID'),
        sa.Column('applicant_name', sa.String(length=50), nullable=True, comment='申请人姓名'),
        sa.Column('reviewer_id', sa.BigInteger(), nullable=True, comment='签审人用户ID'),
        sa.Column('reviewer_name', sa.String(length=50), nullable=True, comment='签审人姓名'),
        sa.Column('review_opinion', sa.Text(), nullable=True, comment='主管/总工审批意见'),
        sa.Column('apply_time', sa.DateTime(), nullable=True, comment='提交审批时间'),
        sa.Column('review_time', sa.DateTime(), nullable=True, comment='审批完成时间'),
        sa.Column('effective_time', sa.DateTime(), nullable=True, comment='最终生效发布时间'),
        sa.Column('notes', sa.Text(), nullable=True, comment='技术备注与实施说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ecn_no', name='uq_ecn_no')
    )
    op.create_index('ix_mm_plm_ecn_ecn_no', 'mm_plm_ecn', ['ecn_no'])
    op.create_index('ix_mm_plm_ecn_title', 'mm_plm_ecn', ['title'])
    op.create_index('ix_mm_plm_ecn_status', 'mm_plm_ecn', ['status'])

    # 2. 创建工程变更受影响对象明细表 mm_plm_ecn_affected_item
    op.create_table(
        'mm_plm_ecn_affected_item',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('ecn_id', sa.BigInteger(), nullable=False, comment='所属ECN主单ID'),
        sa.Column('object_type', sa.String(length=30), nullable=False, comment='对象类型: MATERIAL, BOM, DOCUMENT'),
        sa.Column('object_id', sa.BigInteger(), nullable=False, comment='关联源对象主档ID'),
        sa.Column('object_code', sa.String(length=50), nullable=False, comment='对象编码'),
        sa.Column('object_name', sa.String(length=100), nullable=False, comment='对象名称'),
        sa.Column('before_revision', sa.String(length=20), nullable=True, comment='变更前基准版本'),
        sa.Column('before_revision_id', sa.BigInteger(), nullable=True, comment='变更前基准版本行ID'),
        sa.Column('after_revision', sa.String(length=20), nullable=True, comment='拟升级目标版本'),
        sa.Column('after_revision_id', sa.BigInteger(), nullable=True, comment='改版执行生成的新版本行ID'),
        sa.Column('change_action', sa.String(length=30), server_default='REVISE_UPGRADE', nullable=False, comment='变更动作: REVISE_UPGRADE, REPLACE, OBSOLETE, ADD'),
        sa.Column('execution_status', sa.String(length=30), server_default='PENDING', nullable=False, comment='执行状态: PENDING, IN_PROGRESS, COMPLETED'),
        sa.Column('change_desc', sa.Text(), nullable=True, comment='具体改版要点说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['ecn_id'], ['mm_plm_ecn.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_mm_plm_ecn_affected_item_ecn_id', 'mm_plm_ecn_affected_item', ['ecn_id'])


def downgrade() -> None:
    op.drop_table('mm_plm_ecn_affected_item')
    op.drop_table('mm_plm_ecn')
