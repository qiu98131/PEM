"""mes_phase4_m2_andon_event

Revision ID: c55011d9dcb7
Revises: 2b938a87ca5f
Create Date: 2026-09-18 09:35:04.537039

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c55011d9dcb7'
down_revision: Union[str, None] = '2b938a87ca5f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mm_mes_andon_event',
        sa.Column('event_no', sa.String(length=50), nullable=False, comment='安灯呼叫单号 (如 AND-20260918-0001)'),
        sa.Column('work_center_id', sa.BigInteger(), nullable=False, comment='发生工位/工作中心ID'),
        sa.Column('traveler_id', sa.BigInteger(), nullable=True, comment='当前加工流转卡ID (可空)'),
        sa.Column('operation_execution_id', sa.BigInteger(), nullable=True, comment='当前执行工序行ID (可空)'),
        sa.Column('event_type', sa.String(length=30), nullable=False, comment='异常类别: MATERIAL, EQUIPMENT, QUALITY, TECHNICAL, SAFETY'),
        sa.Column('severity', sa.String(length=20), nullable=False, comment='紧急程度: NORMAL, URGENT, CRITICAL'),
        sa.Column('title', sa.String(length=100), nullable=False, comment='异常简述标题 (如 CNC-01 主轴油压低报警停机)'),
        sa.Column('description', sa.Text(), nullable=True, comment='异常详细描述与工单工艺上下文'),
        sa.Column('status', sa.String(length=20), nullable=False, comment='状态: TRIGGERED, RESPONDED, RESOLVED, CLOSED'),
        sa.Column('reporter_id', sa.BigInteger(), nullable=True, comment='呼叫发起人用户ID'),
        sa.Column('reporter_name', sa.String(length=50), nullable=False, comment='呼叫发起人姓名/工号'),
        sa.Column('responder_id', sa.BigInteger(), nullable=True, comment='响应处理责任人ID'),
        sa.Column('responder_name', sa.String(length=50), nullable=True, comment='响应责任人姓名'),
        sa.Column('response_time', sa.DateTime(), nullable=True, comment='接单响应时间戳'),
        sa.Column('resolved_by_id', sa.BigInteger(), nullable=True, comment='排除解决人ID'),
        sa.Column('resolved_by_name', sa.String(length=50), nullable=True, comment='排除解决人姓名'),
        sa.Column('resolve_time', sa.DateTime(), nullable=True, comment='故障排除消警时间戳'),
        sa.Column('solution', sa.Text(), nullable=True, comment='根因分析与纠正预防处理措施'),
        sa.Column('downtime_minutes', sa.Float(), nullable=False, comment='累计停机影响时长 (分钟)'),
        sa.Column('escalation_level', sa.Integer(), nullable=False, comment='当前升级梯级: 1(15分班组长), 2(30分主任), 3(60分副总)'),
        sa.Column('last_escalated_at', sa.DateTime(), nullable=False, comment='最近一次升级或呼叫时间戳'),
        sa.Column('dingtalk_task_id', sa.String(length=100), nullable=True, comment='绑定的钉钉官方待办任务ID'),
        sa.Column('dingtalk_record_id', sa.String(length=100), nullable=True, comment='钉钉工作通知推送消息ID'),
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['operation_execution_id'], ['mm_mes_operation_execution.id'], ),
        sa.ForeignKeyConstraint(['reporter_id'], ['mm_base_user.id'], ),
        sa.ForeignKeyConstraint(['resolved_by_id'], ['mm_base_user.id'], ),
        sa.ForeignKeyConstraint(['responder_id'], ['mm_base_user.id'], ),
        sa.ForeignKeyConstraint(['traveler_id'], ['mm_mes_traveler.id'], ),
        sa.ForeignKeyConstraint(['work_center_id'], ['mm_mes_work_center.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_andon_event_dingtalk_task_id'), 'mm_mes_andon_event', ['dingtalk_task_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_event_no'), 'mm_mes_andon_event', ['event_no'], unique=True)
    op.create_index(op.f('ix_mm_mes_andon_event_event_type'), 'mm_mes_andon_event', ['event_type'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_id'), 'mm_mes_andon_event', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_is_deleted'), 'mm_mes_andon_event', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_operation_execution_id'), 'mm_mes_andon_event', ['operation_execution_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_status'), 'mm_mes_andon_event', ['status'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_traveler_id'), 'mm_mes_andon_event', ['traveler_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_andon_event_work_center_id'), 'mm_mes_andon_event', ['work_center_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_mes_andon_event_work_center_id'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_traveler_id'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_status'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_operation_execution_id'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_is_deleted'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_id'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_event_type'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_event_no'), table_name='mm_mes_andon_event')
    op.drop_index(op.f('ix_mm_mes_andon_event_dingtalk_task_id'), table_name='mm_mes_andon_event')
    op.drop_table('mm_mes_andon_event')
