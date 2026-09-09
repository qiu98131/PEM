"""add dingtalk_todo_id to mm_base_flow_task

Revision ID: 6a6b1b8e30c9
Revises: bdb5b2848f74
Create Date: 2026-09-09 19:43:00.742216

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6a6b1b8e30c9'
down_revision: Union[str, None] = 'bdb5b2848f74'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为流程任务明细表添加 dingtalk_todo_id 列与索引
    op.add_column(
        'mm_base_flow_task',
        sa.Column(
            'dingtalk_todo_id',
            sa.String(length=100),
            nullable=True,
            comment='绑定的钉钉待办任务ID (DingTalk Todo TaskID)'
        )
    )
    op.create_index(
        op.f('ix_mm_base_flow_task_dingtalk_todo_id'),
        'mm_base_flow_task',
        ['dingtalk_todo_id'],
        unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_base_flow_task_dingtalk_todo_id'), table_name='mm_base_flow_task')
    op.drop_column('mm_base_flow_task', 'dingtalk_todo_id')
