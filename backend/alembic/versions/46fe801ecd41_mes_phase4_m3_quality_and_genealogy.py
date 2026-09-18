"""mes_phase4_m3_quality_and_genealogy

Revision ID: 46fe801ecd41
Revises: c55011d9dcb7
Create Date: 2026-09-18 09:48:43.542364

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '46fe801ecd41'
down_revision: Union[str, None] = 'c55011d9dcb7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建整机装配谱系与关键件追溯表
    op.create_table(
        'mm_mes_asbuilt_genealogy',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('traveler_id', sa.BigInteger(), nullable=False, comment='所属装配流转卡ID'),
        sa.Column('operation_execution_id', sa.BigInteger(), nullable=True, comment='装配工步执行ID'),
        sa.Column('parent_serial_no', sa.String(length=50), nullable=False, comment='成台整机序列号/台号 (如 T26012-3DY400-60-01)'),
        sa.Column('component_material_id', sa.BigInteger(), nullable=False, comment='关键零部件物料ID'),
        sa.Column('component_code', sa.String(length=50), nullable=False, comment='零部件物料编码 (如 T26012-JT75.1-1)'),
        sa.Column('component_name', sa.String(length=100), nullable=False, comment='零部件名称'),
        sa.Column('component_spec', sa.String(length=100), nullable=True, comment='规格型号'),
        sa.Column('lot_no', sa.String(length=50), nullable=True, comment='投入零部件原材料/外购批次号'),
        sa.Column('component_serial_no', sa.String(length=50), nullable=True, comment='关键件唯一序列号SN (如高压电机号/柱塞阀体号)'),
        sa.Column('assembled_qty', sa.Float(), nullable=False, default=1.0, comment='实际装配扣减数量'),
        sa.Column('operator_id', sa.BigInteger(), nullable=True, comment='装配工人用户ID'),
        sa.Column('operator_name', sa.String(length=50), nullable=False, comment='装配工人姓名'),
        sa.Column('assembly_time', sa.DateTime(), nullable=True, comment='装配上件时间戳'),
        sa.Column('notes', sa.Text(), nullable=True, comment='装配特征记录 (如预紧力矩/密封衬垫批号)'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['component_material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['operation_execution_id'], ['mm_mes_operation_execution.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['operator_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['traveler_id'], ['mm_mes_traveler.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_id'), 'mm_mes_asbuilt_genealogy', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_traveler_id'), 'mm_mes_asbuilt_genealogy', ['traveler_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_parent_serial_no'), 'mm_mes_asbuilt_genealogy', ['parent_serial_no'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_component_material_id'), 'mm_mes_asbuilt_genealogy', ['component_material_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_component_code'), 'mm_mes_asbuilt_genealogy', ['component_code'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_lot_no'), 'mm_mes_asbuilt_genealogy', ['lot_no'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_component_serial_no'), 'mm_mes_asbuilt_genealogy', ['component_serial_no'], unique=False)
    op.create_index(op.f('ix_mm_mes_asbuilt_genealogy_is_deleted'), 'mm_mes_asbuilt_genealogy', ['is_deleted'], unique=False)

    # 2. 创建工序质量门禁与检验记录表
    op.create_table(
        'mm_mes_quality_inspection',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('inspection_no', sa.String(length=50), nullable=False, comment='质检单号 (如 QC20260918-0001)'),
        sa.Column('traveler_id', sa.BigInteger(), nullable=False, comment='关联流转卡ID'),
        sa.Column('operation_execution_id', sa.BigInteger(), nullable=False, comment='关联工步执行ID'),
        sa.Column('work_center_id', sa.BigInteger(), nullable=True, comment='受检工位ID'),
        sa.Column('inspection_type', sa.String(length=30), nullable=False, default='FINAL', comment='检验类型: FIRST_PIECE, IN_PROCESS, FINAL'),
        sa.Column('check_result', sa.String(length=20), nullable=False, default='PASS', comment='检验结论: PASS, FAIL, CONCESSION'),
        sa.Column('measured_data', sa.JSON(), nullable=True, comment='关键受压尺寸实测公差键值对JSONB'),
        sa.Column('sample_qty', sa.Float(), nullable=False, default=1.0, comment='抽样数量'),
        sa.Column('good_qty', sa.Float(), nullable=False, default=1.0, comment='合格数量'),
        sa.Column('defect_qty', sa.Float(), nullable=False, default=0.0, comment='次品不合格数量'),
        sa.Column('defect_reason', sa.Text(), nullable=True, comment='不良根因说明'),
        sa.Column('disposition', sa.Text(), nullable=True, comment='处置结论 (返工返修/报废/让步放行)'),
        sa.Column('inspector_id', sa.BigInteger(), nullable=True, comment='质检工程师用户ID'),
        sa.Column('inspector_name', sa.String(length=50), nullable=False, comment='质检工程师姓名'),
        sa.Column('inspection_time', sa.DateTime(), nullable=True, comment='检验放行时间戳'),
        sa.Column('dingtalk_task_id', sa.String(length=100), nullable=True, comment='关联钉钉审批/待办ID'),
        sa.Column('notes', sa.Text(), nullable=True, comment='质检备忘与特别说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['inspector_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['operation_execution_id'], ['mm_mes_operation_execution.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['traveler_id'], ['mm_mes_traveler.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['work_center_id'], ['mm_mes_work_center.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_mes_quality_inspection_id'), 'mm_mes_quality_inspection', ['id'], unique=False)
    op.create_index(op.f('ix_mm_mes_quality_inspection_inspection_no'), 'mm_mes_quality_inspection', ['inspection_no'], unique=True)
    op.create_index(op.f('ix_mm_mes_quality_inspection_traveler_id'), 'mm_mes_quality_inspection', ['traveler_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_quality_inspection_operation_execution_id'), 'mm_mes_quality_inspection', ['operation_execution_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_quality_inspection_inspector_id'), 'mm_mes_quality_inspection', ['inspector_id'], unique=False)
    op.create_index(op.f('ix_mm_mes_quality_inspection_is_deleted'), 'mm_mes_quality_inspection', ['is_deleted'], unique=False)

    # 3. 增强工序执行表：增加质量门禁标记与放行状态字段
    op.add_column(
        'mm_mes_operation_execution',
        sa.Column('is_quality_gate', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='是否质量检验卡控门禁工序 (必须质检签字放行)')
    )
    op.add_column(
        'mm_mes_operation_execution',
        sa.Column('quality_inspected', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='质量门禁是否已完成检验放行')
    )


def downgrade() -> None:
    op.drop_column('mm_mes_operation_execution', 'quality_inspected')
    op.drop_column('mm_mes_operation_execution', 'is_quality_gate')
    op.drop_table('mm_mes_quality_inspection')
    op.drop_table('mm_mes_asbuilt_genealogy')
