"""add_doc_distribution_and_work_order_link

Revision ID: 070440b2c0df
Revises: 7d79bb54a00f
Create Date: 2026-09-15 13:43:51.520998

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '070440b2c0df'
down_revision: Union[str, None] = '7d79bb54a00f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建成套技术资料受控发放单主表 mm_plm_doc_distribution
    op.create_table(
        'mm_plm_doc_distribution',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('dist_no', sa.String(length=50), nullable=False, comment='受控发放单编号 (如 DIST-T26012-01)'),
        sa.Column('job_no', sa.String(length=20), nullable=False, comment='非标作业号 (T26012/P26012)'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联项目台账ID'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='发放单主题'),
        sa.Column('distribute_type', sa.String(length=30), server_default='COMPLETE', nullable=False, comment='发放类别: COMPLETE, BATCH, REVISED'),
        sa.Column('target_depts', sa.JSON(), server_default='[]', nullable=False, comment='受控发放目标部门列表'),
        sa.Column('target_user_ids', sa.JSON(), server_default='[]', nullable=True, comment='精准接收用户ID列表'),
        sa.Column('doc_revisions', sa.JSON(), server_default='[]', nullable=False, comment='包含的受控图文档版本快照清单'),
        sa.Column('doc_count', sa.Integer(), server_default='0', nullable=False, comment='所含图纸份数'),
        sa.Column('distributor_id', sa.BigInteger(), nullable=True, comment='发放人用户ID'),
        sa.Column('distributor_name', sa.String(length=50), nullable=True, comment='发放人姓名'),
        sa.Column('distribute_time', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='发放时间'),
        sa.Column('notes', sa.Text(), nullable=True, comment='工艺交底与车间加工装配注意事项'),
        sa.Column('status', sa.String(length=30), server_default='DISTRIBUTED', nullable=False, comment='状态: DISTRIBUTED, ACKNOWLEDGED'),
        sa.Column('work_orders_generated', sa.Boolean(), server_default=sa.text('false'), nullable=False, comment='是否已触发生成车间工单'),
        sa.Column('dingtalk_notice_sent', sa.Boolean(), server_default=sa.text('false'), nullable=False, comment='是否已推送钉钉工作通知'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.ForeignKeyConstraint(['distributor_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_mm_plm_doc_distribution_dist_no', 'mm_plm_doc_distribution', ['dist_no'], unique=True)
    op.create_index('ix_mm_plm_doc_distribution_job_no', 'mm_plm_doc_distribution', ['job_no'], unique=False)
    op.create_index('ix_mm_plm_doc_distribution_project_id', 'mm_plm_doc_distribution', ['project_id'], unique=False)

    # 2. 为生产工单表 mm_mes_work_order 增加作业号与图纸关联字段
    op.add_column('mm_mes_work_order', sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号 (T26012/P26012)'))
    op.add_column('mm_mes_work_order', sa.Column('doc_code', sa.String(length=50), nullable=True, comment='关联工程图纸代号'))
    op.add_column('mm_mes_work_order', sa.Column('doc_revision', sa.String(length=20), nullable=True, comment='关联工程图纸版本'))
    op.add_column('mm_mes_work_order', sa.Column('drawing_url', sa.String(length=255), nullable=True, comment='伴生轻量化预览链接 (PDF/GLB)'))
    op.add_column('mm_mes_work_order', sa.Column('dist_id', sa.BigInteger(), nullable=True, comment='关联技术资料受控发放单ID'))

    op.create_index('ix_mm_mes_work_order_job_no', 'mm_mes_work_order', ['job_no'], unique=False)
    op.create_index('ix_mm_mes_work_order_dist_id', 'mm_mes_work_order', ['dist_id'], unique=False)
    op.create_foreign_key('fk_mm_mes_work_order_dist_id', 'mm_mes_work_order', 'mm_plm_doc_distribution', ['dist_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_mm_mes_work_order_dist_id', 'mm_mes_work_order', type_='foreignkey')
    op.drop_index('ix_mm_mes_work_order_dist_id', table_name='mm_mes_work_order')
    op.drop_index('ix_mm_mes_work_order_job_no', table_name='mm_mes_work_order')
    op.drop_column('mm_mes_work_order', 'dist_id')
    op.drop_column('mm_mes_work_order', 'drawing_url')
    op.drop_column('mm_mes_work_order', 'doc_revision')
    op.drop_column('mm_mes_work_order', 'doc_code')
    op.drop_column('mm_mes_work_order', 'job_no')

    op.drop_index('ix_mm_plm_doc_distribution_project_id', table_name='mm_plm_doc_distribution')
    op.drop_index('ix_mm_plm_doc_distribution_job_no', table_name='mm_plm_doc_distribution')
    op.drop_index('ix_mm_plm_doc_distribution_dist_no', table_name='mm_plm_doc_distribution')
    op.drop_table('mm_plm_doc_distribution')

