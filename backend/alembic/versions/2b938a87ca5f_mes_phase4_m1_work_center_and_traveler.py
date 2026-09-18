"""mes_phase4_m1_work_center_and_traveler

Revision ID: 2b938a87ca5f
Revises: 82d829a28d55
Create Date: 2026-09-18 09:19:45.313700

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2b938a87ca5f'
down_revision: Union[str, None] = '82d829a28d55'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建工作中心表 mm_mes_work_center
    op.create_table(
        'mm_mes_work_center',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('center_code', sa.String(length=50), nullable=False, comment='工作中心/工位编码 (如 WC-MACH-01)'),
        sa.Column('center_name', sa.String(length=100), nullable=False, comment='工作中心名称 (如 数控卧加单元-01)'),
        sa.Column('workshop', sa.String(length=50), nullable=False, comment='所属车间 (机加一车间/总装车间/试验中心)'),
        sa.Column('work_center_type', sa.String(length=30), nullable=False, comment='工作中心类型'),
        sa.Column('capacity_hours_per_day', sa.Float(), nullable=False, comment='额定单日产能工时 (两班倒默认16h)'),
        sa.Column('default_operator_id', sa.BigInteger(), nullable=True, comment='默认工位长/班组长用户ID'),
        sa.Column('default_operator_name', sa.String(length=50), nullable=True, comment='默认工位长姓名'),
        sa.Column('bound_equipment_ids', sa.JSON(), nullable=True, comment='绑定机台设备ID列表 [1, 2]'),
        sa.Column('location_desc', sa.String(length=200), nullable=True, comment='车间物理位置标识 (如 1号厂房A区3号位)'),
        sa.Column('sort_code', sa.Integer(), nullable=False, comment='排序码'),
        sa.Column('status', sa.Integer(), nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('notes', sa.Text(), nullable=True, comment='工作中心说明与技能资质要求'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_work_center_center_code'), 'mm_mes_work_center', ['center_code'], unique=True)
    op.create_index(op.f('ix_mm_mes_work_center_id'), 'mm_mes_work_center', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_work_center_is_deleted'), 'mm_mes_work_center', ['is_deleted'], unique=False)

    # 2. 创建电子流转卡表 mm_mes_traveler
    op.create_table(
        'mm_mes_traveler',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('traveler_no', sa.String(length=50), nullable=False, comment='电子流转卡号 (如 TRV-20260918-0001)'),
        sa.Column('work_order_id', sa.BigInteger(), nullable=False, comment='关联生产工单ID'),
        sa.Column('job_no', sa.String(length=20), nullable=False, comment='非标作业号 (如 T26012)'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='加工物料主档ID'),
        sa.Column('serial_no', sa.String(length=50), nullable=True, comment='单件序列号 (对标SN，如 T26012-3DY400-60-01)'),
        sa.Column('planned_qty', sa.Float(), nullable=False, comment='计划生产数量'),
        sa.Column('completed_qty', sa.Float(), nullable=False, comment='合格完工入库数量'),
        sa.Column('scrap_qty', sa.Float(), nullable=False, comment='工序报废数量'),
        sa.Column('current_operation_seq', sa.Integer(), nullable=False, comment='当前正在执行工序序号'),
        sa.Column('current_work_center_id', sa.BigInteger(), nullable=True, comment='当前所在工作中心ID'),
        sa.Column('kitting_status', sa.String(length=20), nullable=False, comment='齐套状态: READY齐套, SHORTAGE缺料, NOT_CHECKED未校验'),
        sa.Column('kitting_details', sa.JSON(), nullable=True, comment='齐套性检查快照数据 (外购件/毛坯/图纸状态)'),
        sa.Column('frozen_routing_snapshot', sa.JSON(), nullable=True, comment='下发时冻结的工序清单与工艺参数快照'),
        sa.Column('status', sa.String(length=30), nullable=False, comment='流转卡生命周期状态'),
        sa.Column('notes', sa.Text(), nullable=True, comment='现场派工与流转说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['current_work_center_id'], ['mm_mes_work_center.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['work_order_id'], ['mm_mes_work_order.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_traveler_id'), 'mm_mes_traveler', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_traveler_is_deleted'), 'mm_mes_traveler', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_mes_traveler_job_no'), 'mm_mes_traveler', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_mes_traveler_material_id'), 'mm_mes_traveler', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_traveler_serial_no'), 'mm_mes_traveler', ['serial_no'], unique=False)
    op.create_index(op.f('ix_mm_mes_traveler_traveler_no'), 'mm_mes_traveler', ['traveler_no'], unique=True)
    op.create_index(op.f('ix_mm_mes_traveler_work_order_id'), 'mm_mes_traveler', ['work_order_id'], unique=False)

    # 3. 创建工序执行明细表 mm_mes_operation_execution
    op.create_table(
        'mm_mes_operation_execution',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('traveler_id', sa.BigInteger(), nullable=False, comment='所属流转卡ID'),
        sa.Column('sequence', sa.Integer(), nullable=False, comment='工序步序号 (10, 20, 30)'),
        sa.Column('operation_no', sa.String(length=50), nullable=False, comment='工序编号 (如 OP-10, OP-20)'),
        sa.Column('operation_name', sa.String(length=100), nullable=False, comment='工序名称 (如 卧加车铣复合, 柱塞阀块装配)'),
        sa.Column('work_center_id', sa.BigInteger(), nullable=True, comment='指派工作中心ID'),
        sa.Column('operator_id', sa.BigInteger(), nullable=True, comment='执行工人用户ID'),
        sa.Column('operator_name', sa.String(length=50), nullable=True, comment='执行工人姓名'),
        sa.Column('equipment_id', sa.BigInteger(), nullable=True, comment='加工机台设备ID'),
        sa.Column('equipment_name', sa.String(length=100), nullable=True, comment='加工机台名称'),
        sa.Column('clock_in_time', sa.DateTime(), nullable=True, comment='开工打卡时间'),
        sa.Column('clock_out_time', sa.DateTime(), nullable=True, comment='完工打卡时间'),
        sa.Column('setup_time_mins', sa.Float(), nullable=False, comment='准备工时 (分钟)'),
        sa.Column('runtime_mins', sa.Float(), nullable=False, comment='实际加工工时 (分钟)'),
        sa.Column('standard_labor_hours', sa.Float(), nullable=False, comment='工艺定额标准工时 (小时)'),
        sa.Column('planned_qty', sa.Float(), nullable=False, comment='本工序计划加工数'),
        sa.Column('good_qty', sa.Float(), nullable=False, comment='合格品数量'),
        sa.Column('defect_qty', sa.Float(), nullable=False, comment='次品不合格数量'),
        sa.Column('ewi_viewed', sa.Boolean(), nullable=False, comment='是否已查阅并确认该工序电子图纸与EWI指导书'),
        sa.Column('status', sa.String(length=20), nullable=False, comment='工序过站状态'),
        sa.Column('notes', sa.Text(), nullable=True, comment='工序报工说明与现场记录'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['traveler_id'], ['mm_mes_traveler.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['work_center_id'], ['mm_mes_work_center.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_operation_execution_id'), 'mm_mes_operation_execution', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_operation_execution_is_deleted'), 'mm_mes_operation_execution', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_mes_operation_execution_traveler_id'), 'mm_mes_operation_execution', ['traveler_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_operation_execution_work_center_id'), 'mm_mes_operation_execution', ['work_center_id'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_mes_operation_execution')
    op.drop_table('mm_mes_traveler')
    op.drop_table('mm_mes_work_center')
