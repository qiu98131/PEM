"""add_commissioning_and_shipping

Revision ID: 0e570d9a8e2b
Revises: 070440b2c0df
Create Date: 2026-09-15 14:12:44.902808

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0e570d9a8e2b'
down_revision: Union[str, None] = '070440b2c0df'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建 ERP 包装发货与出库交付单主表 (mm_erp_shipping_order)
    op.create_table(
        'mm_erp_shipping_order',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('shipping_no', sa.String(length=50), nullable=False, comment='发货单编号 (如 SHIP-T26012-01)'),
        sa.Column('job_no', sa.String(length=20), nullable=False, comment='所属非标作业号 (如 T26012)'),
        sa.Column('order_id', sa.BigInteger(), nullable=True, comment='关联销售订单ID'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联项目台账ID'),
        sa.Column('customer_name', sa.String(length=100), nullable=False, comment='客户名称快照'),
        sa.Column('contact_person', sa.String(length=50), nullable=True, comment='收货联系人'),
        sa.Column('contact_phone', sa.String(length=30), nullable=True, comment='收货联系电话'),
        sa.Column('shipping_address', sa.String(length=255), nullable=True, comment='目的发运地址'),
        sa.Column('packing_items', sa.JSON(), nullable=False, comment='装箱清单明细 [{item_name, item_code, unit, qty, box_no, package_size, gross_weight}]'),
        sa.Column('carrier_name', sa.String(length=100), nullable=True, comment='承运物流公司/专车车牌'),
        sa.Column('tracking_no', sa.String(length=100), nullable=True, comment='货运单号/运单号'),
        sa.Column('driver_phone', sa.String(length=30), nullable=True, comment='随车司机联系方式'),
        sa.Column('ship_date', sa.Date(), nullable=True, comment='实际装车发运日期'),
        sa.Column('estimated_arrival_date', sa.Date(), nullable=True, comment='预计到达签收日期'),
        sa.Column('packager_id', sa.BigInteger(), nullable=True, comment='包装经办人ID'),
        sa.Column('packager_name', sa.String(length=50), nullable=True, comment='包装经办人姓名'),
        sa.Column('inspector_id', sa.BigInteger(), nullable=True, comment='质检出厂放行确认人ID'),
        sa.Column('inspector_name', sa.String(length=50), nullable=True, comment='质检放行确认人姓名'),
        sa.Column('status', sa.String(length=30), nullable=False, comment='状态: DRAFT(草稿), PACKED(已打包备妥), SHIPPED(已出库装运), ARRIVED(已到货签收)'),
        sa.Column('dingtalk_notice_sent', sa.Boolean(), nullable=False, default=False, comment='是否已推送钉钉发货动态'),
        sa.Column('notes', sa.Text(), nullable=True, comment='发货出库装箱备注与运输注意事项'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['inspector_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['order_id'], ['mm_erp_sales_order.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['packager_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_shipping_order_id'), 'mm_erp_shipping_order', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_shipping_order_is_deleted'), 'mm_erp_shipping_order', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_shipping_order_job_no'), 'mm_erp_shipping_order', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_shipping_order_order_id'), 'mm_erp_shipping_order', ['order_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_shipping_order_project_id'), 'mm_erp_shipping_order', ['project_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_shipping_order_shipping_no'), 'mm_erp_shipping_order', ['shipping_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_shipping_order_tracking_no'), 'mm_erp_shipping_order', ['tracking_no'], unique=False)

    # 2. 创建 MES 机械与自动化协同联机调试单主表 (mm_mes_commissioning)
    op.create_table(
        'mm_mes_commissioning',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('comm_no', sa.String(length=50), nullable=False, comment='调试单编号 (如 COMM-T26012-01)'),
        sa.Column('job_no', sa.String(length=20), nullable=False, comment='所属非标作业号 (如 T26012)'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联项目台账ID'),
        sa.Column('work_order_id', sa.BigInteger(), nullable=True, comment='关联装配工单ID'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='联机调试主题'),
        sa.Column('test_items', sa.JSON(), nullable=False, comment='调试测试项清单 [{item_name, category, standard, actual, result}]'),
        sa.Column('mech_engineer_id', sa.BigInteger(), nullable=True, comment='机械工程师用户ID'),
        sa.Column('mech_engineer_name', sa.String(length=50), nullable=True, comment='机械工程师姓名'),
        sa.Column('mech_status', sa.String(length=20), nullable=False, default='PENDING', comment='机械调试结论: PENDING, PASS, FAIL'),
        sa.Column('mech_notes', sa.Text(), nullable=True, comment='机械调试实测记录与说明'),
        sa.Column('mech_sign_time', sa.DateTime(), nullable=True, comment='机械工程师签名时间'),
        sa.Column('elec_engineer_id', sa.BigInteger(), nullable=True, comment='自动化工程师用户ID'),
        sa.Column('elec_engineer_name', sa.String(length=50), nullable=True, comment='自动化工程师姓名'),
        sa.Column('elec_status', sa.String(length=20), nullable=False, default='PENDING', comment='电气调试结论: PENDING, PASS, FAIL'),
        sa.Column('elec_notes', sa.Text(), nullable=True, comment='电气自动化调试记录与说明'),
        sa.Column('elec_sign_time', sa.DateTime(), nullable=True, comment='自动化工程师签名时间'),
        sa.Column('overall_result', sa.String(length=20), nullable=False, default='IN_DEBUGGING', comment='综合调试判定: IN_DEBUGGING, PASS, RETEST'),
        sa.Column('status', sa.String(length=30), nullable=False, default='DRAFT', comment='状态: DRAFT, IN_PROGRESS, PASSED, REJECTED'),
        sa.Column('notes', sa.Text(), nullable=True, comment='调试环境与综合注意事项'),
        sa.Column('attachments', sa.JSON(), nullable=True, comment='现场调试照片与运行曲线附件'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['elec_engineer_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['mech_engineer_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['work_order_id'], ['mm_mes_work_order.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_commissioning_comm_no'), 'mm_mes_commissioning', ['comm_no'], unique=True)
    op.create_index(op.f('ix_mm_mes_commissioning_id'), 'mm_mes_commissioning', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_commissioning_is_deleted'), 'mm_mes_commissioning', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_mes_commissioning_job_no'), 'mm_mes_commissioning', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_mes_commissioning_project_id'), 'mm_mes_commissioning', ['project_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_commissioning_work_order_id'), 'mm_mes_commissioning', ['work_order_id'], unique=False)

    # 3. 增强 MES 压力检测与保压测试主记录表 (mm_mes_pressure_test)
    op.add_column('mm_mes_pressure_test', sa.Column('job_no', sa.String(length=20), nullable=True, comment='所属非标作业号 (如 T26012)'))
    op.add_column('mm_mes_pressure_test', sa.Column('stage', sa.String(length=30), nullable=False, server_default='FINAL_ACCEPTANCE', comment='检验阶段: IN_PROCESS(过程首检/件试), FINAL_ACCEPTANCE(出厂验收终检)'))
    op.create_index(op.f('ix_mm_mes_pressure_test_job_no'), 'mm_mes_pressure_test', ['job_no'], unique=False)


def downgrade() -> None:
    # 回滚 pressure_test 列
    op.drop_index(op.f('ix_mm_mes_pressure_test_job_no'), table_name='mm_mes_pressure_test')
    op.drop_column('mm_mes_pressure_test', 'stage')
    op.drop_column('mm_mes_pressure_test', 'job_no')

    # 回滚 commissioning
    op.drop_index(op.f('ix_mm_mes_commissioning_work_order_id'), table_name='mm_mes_commissioning')
    op.drop_index(op.f('ix_mm_mes_commissioning_project_id'), table_name='mm_mes_commissioning')
    op.drop_index(op.f('ix_mm_mes_commissioning_job_no'), table_name='mm_mes_commissioning')
    op.drop_index(op.f('ix_mm_mes_commissioning_is_deleted'), table_name='mm_mes_commissioning')
    op.drop_index(op.f('ix_mm_mes_commissioning_id'), table_name='mm_mes_commissioning')
    op.drop_index(op.f('ix_mm_mes_commissioning_comm_no'), table_name='mm_mes_commissioning')
    op.drop_table('mm_mes_commissioning')

    # 回滚 shipping_order
    op.drop_index(op.f('ix_mm_erp_shipping_order_tracking_no'), table_name='mm_erp_shipping_order')
    op.drop_index(op.f('ix_mm_erp_shipping_order_shipping_no'), table_name='mm_erp_shipping_order')
    op.drop_index(op.f('ix_mm_erp_shipping_order_project_id'), table_name='mm_erp_shipping_order')
    op.drop_index(op.f('ix_mm_erp_shipping_order_order_id'), table_name='mm_erp_shipping_order')
    op.drop_index(op.f('ix_mm_erp_shipping_order_job_no'), table_name='mm_erp_shipping_order')
    op.drop_index(op.f('ix_mm_erp_shipping_order_is_deleted'), table_name='mm_erp_shipping_order')
    op.drop_index(op.f('ix_mm_erp_shipping_order_id'), table_name='mm_erp_shipping_order')
    op.drop_table('mm_erp_shipping_order')
