"""add_erp_vehicle_management_tables

Revision ID: 241b97866265
Revises: 4ad5636ea15b
Create Date: 2026-11-17 19:25:59.815643

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '241b97866265'
down_revision: Union[str, None] = '4ad5636ea15b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mm_erp_vehicle',
        sa.Column('vehicle_code', sa.String(length=50), nullable=False, comment='车辆唯一编码 (如 VEH-TRUCK-01)'),
        sa.Column('vehicle_name', sa.String(length=100), nullable=False, comment='车辆名称 (如 货车(5吨)、比亚迪-秦)'),
        sa.Column('plate_no', sa.String(length=30), nullable=True, comment='车牌号码 (预留可随时补充维护)'),
        sa.Column('vehicle_category', sa.String(length=20), nullable=False, comment='车辆大类: TRUCK(货车), CAR(小车)'),
        sa.Column('vehicle_type_label', sa.String(length=50), nullable=False, comment='拟申请车型分类: 小车, 微货, 货车(5吨), 货车(10吨)'),
        sa.Column('capacity_spec', sa.String(length=100), nullable=True, comment='核定载重/座位数 (如 5吨, 5座)'),
        sa.Column('default_driver_id', sa.BigInteger(), nullable=True, comment='默认责任驾驶员ID'),
        sa.Column('default_driver_name', sa.String(length=50), nullable=True, comment='默认责任驾驶员姓名'),
        sa.Column('current_status', sa.String(length=30), nullable=False, comment='实时状态: AVAILABLE(在库空闲), RESERVED(已派车待发), OUT(外出执行中), MAINTENANCE(维修保养中)'),
        sa.Column('current_apply_no', sa.String(length=50), nullable=True, comment='当前占用的用车申请单号'),
        sa.Column('exempt_guard_explain', sa.Boolean(), nullable=False, comment='是否免填未按时归队特殊说明 (如 理想-ONE 为 True)'),
        sa.Column('insurance_expire_date', sa.Date(), nullable=True, comment='保险到期日'),
        sa.Column('inspection_expire_date', sa.Date(), nullable=True, comment='年检到期日'),
        sa.Column('version', sa.String(length=20), nullable=False, comment='主数据版本号'),
        sa.Column('status', sa.String(length=20), nullable=False, comment='启用状态: ACTIVE, INACTIVE'),
        sa.Column('notes', sa.Text(), nullable=True, comment='车辆备注说明'),
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['default_driver_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_mm_erp_vehicle_current_status'), 'mm_erp_vehicle', ['current_status'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_id'), 'mm_erp_vehicle', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_is_deleted'), 'mm_erp_vehicle', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_plate_no'), 'mm_erp_vehicle', ['plate_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_vehicle_code'), 'mm_erp_vehicle', ['vehicle_code'], unique=True)
    op.create_index(op.f('ix_mm_erp_vehicle_vehicle_name'), 'mm_erp_vehicle', ['vehicle_name'], unique=True)

    op.create_table(
        'mm_erp_vehicle_apply',
        sa.Column('apply_no', sa.String(length=50), nullable=False, comment='申请单号 (CG + YYYYMM + 流水号，自 CG202611845 起步)'),
        sa.Column('data_title', sa.String(length=255), nullable=False, comment='数据标题 ({计划用车时间} · {用车人} · {车辆})'),
        sa.Column('applicant_id', sa.BigInteger(), nullable=True, comment='用车人ID'),
        sa.Column('applicant_name', sa.String(length=50), nullable=False, comment='用车人姓名'),
        sa.Column('department_id', sa.BigInteger(), nullable=True, comment='用车部门ID'),
        sa.Column('department_name', sa.String(length=100), nullable=True, comment='用车部门名称'),
        sa.Column('passenger_count', sa.String(length=30), nullable=False, comment='用车人数: 1人..5人以上, 仅驾驶员'),
        sa.Column('companions', sa.JSON(), nullable=False, comment='随车人员列表'),
        sa.Column('apply_reason', sa.String(length=50), nullable=False, comment='用车事由: 行政公差/采购外协/会议学习/人员接送/维修调试/产品配送/其它'),
        sa.Column('other_reason', sa.Text(), nullable=True, comment='其它事由说明'),
        sa.Column('trip_type', sa.String(length=20), nullable=False, comment='行程类型: 单程, 往返'),
        sa.Column('requested_car_type', sa.String(length=30), nullable=False, comment='拟申请车型: 小车, 微货, 货车(5吨), 货车(10吨)'),
        sa.Column('planned_start_time', sa.DateTime(), nullable=False, comment='计划用车时间'),
        sa.Column('planned_return_time', sa.DateTime(), nullable=True, comment='计划返回时间'),
        sa.Column('destination_region', sa.String(length=150), nullable=True, comment='目的地 (省-市-县/区)'),
        sa.Column('detailed_address', sa.Text(), nullable=True, comment='详细地址'),
        sa.Column('job_no', sa.String(length=30), nullable=True, comment='关联非标作业号 (如 T26012)'),
        sa.Column('related_doc_no', sa.String(length=80), nullable=True, comment='关联ERP发货单或外协单号'),
        sa.Column('dept_opinion', sa.Text(), nullable=True, comment='用车部门意见'),
        sa.Column('urgency_level', sa.String(length=60), nullable=True, comment='用车等级: 常规用车/紧急用车/弹性用车'),
        sa.Column('dept_approver_name', sa.String(length=50), nullable=True, comment='申请部门主管签批人'),
        sa.Column('dept_approve_time', sa.DateTime(), nullable=True, comment='申请部门主管签批时间'),
        sa.Column('party_office_opinion', sa.Text(), nullable=True, comment='党政办意见 (小车专属节点)'),
        sa.Column('party_approver_name', sa.String(length=50), nullable=True, comment='党政办审批人 (如 汪胜)'),
        sa.Column('party_approve_time', sa.DateTime(), nullable=True, comment='党政办审批时间'),
        sa.Column('logistics_opinion', sa.Text(), nullable=True, comment='物保部意见'),
        sa.Column('logistics_approver_name', sa.String(length=50), nullable=True, comment='物保部派车审批人 (如 唐波)'),
        sa.Column('logistics_approve_time', sa.DateTime(), nullable=True, comment='物保部派车时间'),
        sa.Column('driver_id', sa.BigInteger(), nullable=True, comment='指派驾驶员ID'),
        sa.Column('driver_name', sa.String(length=50), nullable=True, comment='指派驾驶员姓名 (如 张书涛/黄勇/陈斌)'),
        sa.Column('vehicle_id', sa.BigInteger(), nullable=True, comment='指派车辆ID'),
        sa.Column('vehicle_name', sa.String(length=100), nullable=True, comment='指派车辆名称 (6选1)'),
        sa.Column('dispatch_mode', sa.String(length=30), nullable=True, comment='车辆调配方式: 单独用车, 合并用车'),
        sa.Column('cc_records', sa.JSON(), nullable=False, comment='抄送明细 [{name, role, read, read_time}]'),
        sa.Column('actual_out_time', sa.DateTime(), nullable=True, comment='车辆外出时间'),
        sa.Column('no_out_record', sa.String(length=50), nullable=True, comment='无外出记录 (如 当日未从公司出发)'),
        sa.Column('actual_return_time', sa.DateTime(), nullable=True, comment='车辆返回时间'),
        sa.Column('no_return_record', sa.String(length=50), nullable=True, comment='无返回记录 (如 当日未返回公司)'),
        sa.Column('temp_situation', sa.String(length=50), nullable=True, comment='临时情况 (如 当日未按计划出行)'),
        sa.Column('guard_signer_name', sa.String(length=50), nullable=True, comment='门卫核签人员'),
        sa.Column('guard_sign_time', sa.DateTime(), nullable=True, comment='门卫核签时间'),
        sa.Column('special_explanation', sa.Text(), nullable=True, comment='特殊情况说明（理想-ONE除外）'),
        sa.Column('special_explainer_name', sa.String(length=50), nullable=True, comment='特殊情况说明填写人'),
        sa.Column('special_explain_time', sa.DateTime(), nullable=True, comment='特殊情况说明提交时间'),
        sa.Column('current_node', sa.String(length=40), nullable=False, comment='当前节点: DRAFT, DEPT_APPROVAL, PARTY_OFFICE, LOGISTICS_DISPATCH, GUARD_CHECK, SPECIAL_EXPLAIN, COMPLETED, CANCELLED, REJECTED'),
        sa.Column('status', sa.String(length=30), nullable=False, comment='单据状态: DRAFT(草稿), IN_PROGRESS(进行中), EFFECTIVE(已生效), CANCELLED(已取消), REJECTED(已驳回)'),
        sa.Column('active_dingtalk_todo_id', sa.String(length=120), nullable=True, comment='当前激活的钉钉待办任务ID'),
        sa.Column('active_todo_unionid', sa.String(length=120), nullable=True, comment='当前激活待办所属操作人的UnionID'),
        sa.Column('audit_trail', sa.JSON(), nullable=False, comment='流程审批与核签全轨迹日志'),
        sa.Column('is_imported', sa.Boolean(), nullable=False, comment='是否从钉钉氚云历史台账导入'),
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['applicant_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['department_id'], ['mm_base_organize.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['driver_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['mm_erp_vehicle.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_mm_erp_vehicle_apply_applicant_id'), 'mm_erp_vehicle_apply', ['applicant_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_apply_no'), 'mm_erp_vehicle_apply', ['apply_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_current_node'), 'mm_erp_vehicle_apply', ['current_node'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_id'), 'mm_erp_vehicle_apply', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_is_deleted'), 'mm_erp_vehicle_apply', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_job_no'), 'mm_erp_vehicle_apply', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_planned_start_time'), 'mm_erp_vehicle_apply', ['planned_start_time'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_status'), 'mm_erp_vehicle_apply', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_vehicle_apply_vehicle_id'), 'mm_erp_vehicle_apply', ['vehicle_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_vehicle_id'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_status'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_planned_start_time'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_job_no'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_is_deleted'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_id'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_current_node'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_apply_no'), table_name='mm_erp_vehicle_apply')
    op.drop_index(op.f('ix_mm_erp_vehicle_apply_applicant_id'), table_name='mm_erp_vehicle_apply')
    op.drop_table('mm_erp_vehicle_apply')

    op.drop_index(op.f('ix_mm_erp_vehicle_vehicle_name'), table_name='mm_erp_vehicle')
    op.drop_index(op.f('ix_mm_erp_vehicle_vehicle_code'), table_name='mm_erp_vehicle')
    op.drop_index(op.f('ix_mm_erp_vehicle_plate_no'), table_name='mm_erp_vehicle')
    op.drop_index(op.f('ix_mm_erp_vehicle_is_deleted'), table_name='mm_erp_vehicle')
    op.drop_index(op.f('ix_mm_erp_vehicle_id'), table_name='mm_erp_vehicle')
    op.drop_index(op.f('ix_mm_erp_vehicle_current_status'), table_name='mm_erp_vehicle')
    op.drop_table('mm_erp_vehicle')
