"""add_message_tables

Revision ID: d5b428cf63e4
Revises: c4a319be52d3
Create Date: 2026-08-27 17:17:45.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'd5b428cf63e4'
down_revision: Union[str, None] = 'c4a319be52d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 消息主体表 mm_base_message
    op.create_table(
        'mm_base_message',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False, comment='消息标题'),
        sa.Column('content', sa.Text(), nullable=False, comment='消息正文内容'),
        sa.Column('type', sa.String(length=50), nullable=False, server_default='SYSTEM', comment='消息分类'),
        sa.Column('priority', sa.String(length=20), nullable=False, server_default='NORMAL', comment='优先级'),
        sa.Column('sender_id', sa.BigInteger(), nullable=False, server_default='0', comment='发送人ID'),
        sa.Column('sender_name', sa.String(length=100), nullable=False, server_default='系统通知', comment='发送人姓名'),
        sa.Column('send_type', sa.String(length=50), nullable=False, server_default='ALL', comment='发送范围: ALL, USER, DEPT'),
        sa.Column('target_ids', sa.JSON(), nullable=True, comment='接收目标ID列表'),
        sa.Column('is_dingtalk_push', sa.Boolean(), nullable=False, server_default='false', comment='是否同步推送钉钉工作通知'),
        sa.Column('dingtalk_task_id', sa.BigInteger(), nullable=True, comment='钉钉工作通知任务ID'),
        sa.Column('link_url', sa.String(length=500), nullable=True, comment='深层业务跳转链接'),
        sa.Column('send_time', sa.DateTime(), nullable=False, server_default=sa.func.now(), comment='发送时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_message_id'), 'mm_base_message', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_message_type'), 'mm_base_message', ['type'], unique=False)
    op.create_index(op.f('ix_mm_base_message_priority'), 'mm_base_message', ['priority'], unique=False)
    op.create_index(op.f('ix_mm_base_message_send_time'), 'mm_base_message', ['send_time'], unique=False)
    op.create_index(op.f('ix_mm_base_message_is_deleted'), 'mm_base_message', ['is_deleted'], unique=False)

    # 2. 用户接收与阅读状态表 mm_base_message_user
    op.create_table(
        'mm_base_message_user',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('message_id', sa.BigInteger(), nullable=False, comment='关联消息ID'),
        sa.Column('user_id', sa.BigInteger(), nullable=False, comment='接收员工用户ID'),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false', comment='是否已读'),
        sa.Column('read_time', sa.DateTime(), nullable=True, comment='阅读时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['message_id'], ['mm_base_message.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_message_user_id'), 'mm_base_message_user', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_message_user_message_id'), 'mm_base_message_user', ['message_id'], unique=False)
    op.create_index(op.f('ix_mm_base_message_user_user_id'), 'mm_base_message_user', ['user_id'], unique=False)
    op.create_index(op.f('ix_mm_base_message_user_is_read'), 'mm_base_message_user', ['is_read'], unique=False)
    op.create_index(op.f('ix_mm_base_message_user_is_deleted'), 'mm_base_message_user', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_base_message_user')
    op.drop_table('mm_base_message')
