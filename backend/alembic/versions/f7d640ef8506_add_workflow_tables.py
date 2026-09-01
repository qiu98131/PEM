"""add_workflow_tables

Revision ID: f7d640ef8506
Revises: e6c539df74f5
Create Date: 2026-08-28 15:45:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f7d640ef8506'
down_revision: Union[str, None] = 'e6c539df74f5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 流程模型表 mm_base_flow_process
    op.create_table(
        'mm_base_flow_process',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('process_code', sa.String(length=100), nullable=False, comment='流程唯一编码'),
        sa.Column('process_name', sa.String(length=200), nullable=False, comment='流程名称'),
        sa.Column('category', sa.String(length=50), nullable=False, server_default='PLM', comment='所属子系统: PLM, ERP, MES, BASE'),
        sa.Column('form_id', sa.String(length=50), nullable=True, comment='关联表单ID'),
        sa.Column('form_code', sa.String(length=100), nullable=True, comment='关联表单编码'),
        sa.Column('form_name', sa.String(length=200), nullable=True, comment='关联表单名称快照'),
        sa.Column('description', sa.Text(), nullable=True, comment='流程功能描述'),
        sa.Column('flow_schema', sa.JSON(), nullable=False, comment='流程节点树状拓扑配置'),
        sa.Column('version', sa.String(length=20), nullable=False, server_default='V1.0', comment='版本号'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='DRAFT', comment='状态: DRAFT, PUBLISHED, DISABLED'),
        sa.Column('icon', sa.String(length=50), nullable=True, server_default='Operation', comment='图标'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_flow_process_id'), 'mm_base_flow_process', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_process_process_code'), 'mm_base_flow_process', ['process_code'], unique=True)
    op.create_index(op.f('ix_mm_base_flow_process_is_deleted'), 'mm_base_flow_process', ['is_deleted'], unique=False)

    # 2. 流程流转实例表 mm_base_flow_instance
    op.create_table(
        'mm_base_flow_instance',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('instance_code', sa.String(length=100), nullable=False, comment='实例流水号'),
        sa.Column('process_id', sa.BigInteger(), nullable=False, comment='关联流程定义ID'),
        sa.Column('process_code', sa.String(length=100), nullable=False, comment='流程编码快照'),
        sa.Column('process_name', sa.String(length=200), nullable=False, comment='流程名称快照'),
        sa.Column('category', sa.String(length=50), nullable=False, server_default='PLM', comment='所属分类'),
        sa.Column('form_data_id', sa.BigInteger(), nullable=True, comment='关联表单数据ID'),
        sa.Column('form_data', sa.JSON(), nullable=False, comment='表单实体数据快照'),
        sa.Column('title', sa.String(length=250), nullable=False, comment='实例标题'),
        sa.Column('initiator_id', sa.BigInteger(), nullable=False, comment='发起人ID'),
        sa.Column('initiator_name', sa.String(length=100), nullable=False, comment='发起人姓名'),
        sa.Column('initiator_dept', sa.String(length=100), nullable=True, comment='发起人部门'),
        sa.Column('current_node_id', sa.String(length=100), nullable=True, comment='当前节点ID'),
        sa.Column('current_node_name', sa.String(length=100), nullable=True, comment='当前节点名称'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='RUNNING', comment='状态: RUNNING, PASSED, REJECTED, CANCELLED'),
        sa.Column('start_time', sa.DateTime(), nullable=False, server_default=sa.func.now(), comment='发起时间'),
        sa.Column('end_time', sa.DateTime(), nullable=True, comment='办结时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_flow_instance_id'), 'mm_base_flow_instance', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_instance_instance_code'), 'mm_base_flow_instance', ['instance_code'], unique=True)
    op.create_index(op.f('ix_mm_base_flow_instance_process_id'), 'mm_base_flow_instance', ['process_id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_instance_initiator_id'), 'mm_base_flow_instance', ['initiator_id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_instance_status'), 'mm_base_flow_instance', ['status'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_instance_is_deleted'), 'mm_base_flow_instance', ['is_deleted'], unique=False)

    # 3. 流程审批任务明细表 mm_base_flow_task
    op.create_table(
        'mm_base_flow_task',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('instance_id', sa.BigInteger(), nullable=False, comment='关联流程实例ID'),
        sa.Column('process_id', sa.BigInteger(), nullable=False, comment='流程定义ID'),
        sa.Column('node_id', sa.String(length=100), nullable=False, comment='节点ID'),
        sa.Column('node_name', sa.String(length=100), nullable=False, comment='节点名称'),
        sa.Column('node_type', sa.String(length=50), nullable=False, server_default='APPROVER', comment='节点类型'),
        sa.Column('assignee_id', sa.BigInteger(), nullable=False, comment='处理人ID'),
        sa.Column('assignee_name', sa.String(length=100), nullable=False, comment='处理人姓名'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='PENDING', comment='状态: PENDING, AGREED, REJECTED, TRANSFERRED, CC_READ'),
        sa.Column('action', sa.String(length=50), nullable=True, comment='动作'),
        sa.Column('comment', sa.Text(), nullable=True, comment='审批意见'),
        sa.Column('claim_time', sa.DateTime(), nullable=True, comment='签收时间'),
        sa.Column('finish_time', sa.DateTime(), nullable=True, comment='完成时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_base_flow_task_id'), 'mm_base_flow_task', ['id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_task_instance_id'), 'mm_base_flow_task', ['instance_id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_task_assignee_id'), 'mm_base_flow_task', ['assignee_id'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_task_status'), 'mm_base_flow_task', ['status'], unique=False)
    op.create_index(op.f('ix_mm_base_flow_task_is_deleted'), 'mm_base_flow_task', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_base_flow_task')
    op.drop_table('mm_base_flow_instance')
    op.drop_table('mm_base_flow_process')
