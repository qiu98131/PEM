"""add_mes_operation_and_user_fks

Revision ID: f6g7h8i9j0k1
Revises: e5f6g7h8i9j0
Create Date: 2026-09-01 10:15:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f6g7h8i9j0k1'
down_revision: Union[str, None] = 'e5f6g7h8i9j0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建标准工序主数据表 mm_mes_operation
    op.create_table(
        'mm_mes_operation',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('op_code', sa.String(length=50), nullable=False, comment='工序编码'),
        sa.Column('op_name', sa.String(length=100), nullable=False, comment='工序名称'),
        sa.Column('work_center', sa.String(length=50), nullable=True, comment='所属工段/工作中心'),
        sa.Column('standard_hours', sa.Float(), server_default='1.0', nullable=False, comment='标准参考工时(小时)'),
        sa.Column('is_quality_check_point', sa.Boolean(), server_default='false', nullable=False, comment='是否质量关键卡控点'),
        sa.Column('sort_order', sa.Integer(), server_default='1', nullable=False, comment='工艺顺序序号'),
        sa.Column('status', sa.Integer(), server_default='1', nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='工艺要求与技术指导备注'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('op_code', name='uq_mes_operation_code')
    )
    op.create_index('ix_mm_mes_operation_op_code', 'mm_mes_operation', ['op_code'])
    op.create_index('ix_mm_mes_operation_op_name', 'mm_mes_operation', ['op_name'])

    # 2. mm_mes_work_order 增加 operation_id, manager_id, manager_name, dingtalk_manager_id
    op.add_column('mm_mes_work_order', sa.Column('operation_id', sa.BigInteger(), nullable=True, comment='当前标准工序ID'))
    op.add_column('mm_mes_work_order', sa.Column('manager_id', sa.BigInteger(), nullable=True, comment='车间负责人用户ID'))
    op.add_column('mm_mes_work_order', sa.Column('manager_name', sa.String(length=50), nullable=True, comment='车间负责人姓名'))
    op.add_column('mm_mes_work_order', sa.Column('dingtalk_manager_id', sa.String(length=50), nullable=True, comment='负责人钉钉UserID'))
    op.create_foreign_key('fk_work_order_operation_id', 'mm_mes_work_order', 'mm_mes_operation', ['operation_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_work_order_manager_id', 'mm_mes_work_order', 'mm_base_user', ['manager_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_mes_work_order_operation_id', 'mm_mes_work_order', ['operation_id'])
    op.create_index('ix_mm_mes_work_order_manager_id', 'mm_mes_work_order', ['manager_id'])

    # 3. mm_mes_work_report 增加 operation_id, user_id, dingtalk_userid
    op.add_column('mm_mes_work_report', sa.Column('operation_id', sa.BigInteger(), nullable=True, comment='报工标准工序ID'))
    op.add_column('mm_mes_work_report', sa.Column('user_id', sa.BigInteger(), nullable=True, comment='系统用户ID(审计外键)'))
    op.add_column('mm_mes_work_report', sa.Column('dingtalk_userid', sa.String(length=50), nullable=True, comment='钉钉UserID(免登匹配)'))
    op.create_foreign_key('fk_work_report_operation_id', 'mm_mes_work_report', 'mm_mes_operation', ['operation_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_work_report_user_id', 'mm_mes_work_report', 'mm_base_user', ['user_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_mes_work_report_operation_id', 'mm_mes_work_report', ['operation_id'])
    op.create_index('ix_mm_mes_work_report_user_id', 'mm_mes_work_report', ['user_id'])

    # 4. mm_mes_pressure_test 增加 operator_id, inspector_id, dingtalk_userid
    op.add_column('mm_mes_pressure_test', sa.Column('operator_id', sa.BigInteger(), nullable=True, comment='试验操作员用户ID'))
    op.add_column('mm_mes_pressure_test', sa.Column('inspector_id', sa.BigInteger(), nullable=True, comment='终检验收员用户ID'))
    op.add_column('mm_mes_pressure_test', sa.Column('dingtalk_userid', sa.String(length=50), nullable=True, comment='操作员钉钉UserID'))
    op.create_foreign_key('fk_pressure_test_operator_id', 'mm_mes_pressure_test', 'mm_base_user', ['operator_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_pressure_test_inspector_id', 'mm_mes_pressure_test', 'mm_base_user', ['inspector_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_mes_pressure_test_operator_id', 'mm_mes_pressure_test', ['operator_id'])
    op.create_index('ix_mm_mes_pressure_test_inspector_id', 'mm_mes_pressure_test', ['inspector_id'])

    # 5. mm_erp_project 增加 manager_id
    op.add_column('mm_erp_project', sa.Column('manager_id', sa.BigInteger(), nullable=True, comment='项目负责人用户ID'))
    op.create_foreign_key('fk_project_manager_id', 'mm_erp_project', 'mm_base_user', ['manager_id'], ['id'], ondelete='SET NULL')
    op.create_index('ix_mm_erp_project_manager_id', 'mm_erp_project', ['manager_id'])


def downgrade() -> None:
    op.drop_constraint('fk_project_manager_id', 'mm_erp_project', type_='foreignkey')
    op.drop_column('mm_erp_project', 'manager_id')

    op.drop_constraint('fk_pressure_test_inspector_id', 'mm_mes_pressure_test', type_='foreignkey')
    op.drop_constraint('fk_pressure_test_operator_id', 'mm_mes_pressure_test', type_='foreignkey')
    op.drop_column('mm_mes_pressure_test', 'dingtalk_userid')
    op.drop_column('mm_mes_pressure_test', 'inspector_id')
    op.drop_column('mm_mes_pressure_test', 'operator_id')

    op.drop_constraint('fk_work_report_user_id', 'mm_mes_work_report', type_='foreignkey')
    op.drop_constraint('fk_work_report_operation_id', 'mm_mes_work_report', type_='foreignkey')
    op.drop_column('mm_mes_work_report', 'dingtalk_userid')
    op.drop_column('mm_mes_work_report', 'user_id')
    op.drop_column('mm_mes_work_report', 'operation_id')

    op.drop_constraint('fk_work_order_manager_id', 'mm_mes_work_order', type_='foreignkey')
    op.drop_constraint('fk_work_order_operation_id', 'mm_mes_work_order', type_='foreignkey')
    op.drop_column('mm_mes_work_order', 'dingtalk_manager_id')
    op.drop_column('mm_mes_work_order', 'manager_name')
    op.drop_column('mm_mes_work_order', 'manager_id')
    op.drop_column('mm_mes_work_order', 'operation_id')

    op.drop_table('mm_mes_operation')
