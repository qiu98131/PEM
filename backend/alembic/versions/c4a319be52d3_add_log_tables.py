"""add_log_tables

Revision ID: c4a319be52d3
Revises: b3f208ad41c2
Create Date: 2026-08-27 17:11:30.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c4a319be52d3'
down_revision: Union[str, None] = 'b3f208ad41c2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 业务操作日志表 mm_base_operation_log
    op.create_table(
        'mm_base_operation_log',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('module', sa.String(length=50), nullable=False, comment='业务模块名称'),
        sa.Column('business_type', sa.String(length=50), nullable=False, server_default='OTHER', comment='操作类型'),
        sa.Column('title', sa.String(length=200), nullable=False, comment='操作描述/动作标题'),
        sa.Column('method', sa.String(length=20), nullable=False, comment='请求方式'),
        sa.Column('request_url', sa.String(length=500), nullable=False, comment='请求路径'),
        sa.Column('operator_id', sa.BigInteger(), nullable=True, comment='操作人ID'),
        sa.Column('operator_name', sa.String(length=100), nullable=True, comment='操作人真实姓名'),
        sa.Column('operator_dept', sa.String(length=100), nullable=True, comment='操作人所属部门'),
        sa.Column('oper_ip', sa.String(length=100), nullable=True, comment='操作IP地址'),
        sa.Column('oper_location', sa.String(length=100), nullable=True, comment='操作地点'),
        sa.Column('oper_param', sa.Text(), nullable=True, comment='请求参数(脱敏后的JSON文本)'),
        sa.Column('json_result', sa.Text(), nullable=True, comment='响应结果摘要'),
        sa.Column('status', sa.Integer(), nullable=False, server_default='1', comment='操作状态: 1成功 0失败'),
        sa.Column('error_msg', sa.Text(), nullable=True, comment='异常详细信息'),
        sa.Column('cost_time', sa.BigInteger(), nullable=False, server_default='0', comment='执行耗时(毫秒)'),
        sa.Column('oper_time', sa.DateTime(), nullable=False, server_default=sa.func.now(), comment='操作时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_operation_log_id'), 'mm_base_operation_log', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_module'), 'mm_base_operation_log', ['module'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_business_type'), 'mm_base_operation_log', ['business_type'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_operator_id'), 'mm_base_operation_log', ['operator_id'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_operator_name'), 'mm_base_operation_log', ['operator_name'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_status'), 'mm_base_operation_log', ['status'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_oper_time'), 'mm_base_operation_log', ['oper_time'], unique=False)
    op.create_index(op.f('ix_mm_base_operation_log_is_deleted'), 'mm_base_operation_log', ['is_deleted'], unique=False)

    # 2. 登录与安全日志表 mm_base_login_log
    op.create_table(
        'mm_base_login_log',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('username', sa.String(length=100), nullable=False, comment='登录账号/工号'),
        sa.Column('user_name', sa.String(length=100), nullable=True, comment='用户姓名'),
        sa.Column('login_type', sa.String(length=50), nullable=False, server_default='PASSWORD', comment='登录方式'),
        sa.Column('ip_address', sa.String(length=100), nullable=True, comment='登录IP地址'),
        sa.Column('login_location', sa.String(length=100), nullable=True, comment='登录地点'),
        sa.Column('browser', sa.String(length=100), nullable=True, comment='浏览器标识'),
        sa.Column('os', sa.String(length=100), nullable=True, comment='操作系统'),
        sa.Column('status', sa.Integer(), nullable=False, server_default='1', comment='登录状态: 1成功 0失败'),
        sa.Column('msg', sa.String(length=255), nullable=True, comment='提示信息'),
        sa.Column('login_time', sa.DateTime(), nullable=False, server_default=sa.func.now(), comment='登录时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_login_log_id'), 'mm_base_login_log', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_login_log_username'), 'mm_base_login_log', ['username'], unique=False)
    op.create_index(op.f('ix_mm_base_login_log_user_name'), 'mm_base_login_log', ['user_name'], unique=False)
    op.create_index(op.f('ix_mm_base_login_log_status'), 'mm_base_login_log', ['status'], unique=False)
    op.create_index(op.f('ix_mm_base_login_log_login_time'), 'mm_base_login_log', ['login_time'], unique=False)
    op.create_index(op.f('ix_mm_base_login_log_is_deleted'), 'mm_base_login_log', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_base_login_log')
    op.drop_table('mm_base_operation_log')
