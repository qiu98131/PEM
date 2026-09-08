"""create_capp_routing_and_labor_quota_tables

Revision ID: 012a887bc0b5
Revises: c3d4e5f6a7b8
Create Date: 2026-09-04 10:56:35.484340

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '012a887bc0b5'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建工艺路线主表 mm_plm_routing
    op.create_table(
        'mm_plm_routing',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='目标加工/装配母件物料ID'),
        sa.Column('bom_id', sa.BigInteger(), nullable=True, comment='绑定的制造BOM (MBOM) ID'),
        sa.Column('routing_code', sa.String(length=50), nullable=False, comment='工艺路线单据编码 (如 RT-CP-JT75-120-35-V1.0)'),
        sa.Column('routing_name', sa.String(length=100), nullable=False, comment='工艺路线名称 (如 JT75-120/35整机装配与试验工艺路线)'),
        sa.Column('version', sa.String(length=20), nullable=False, default='V1.0', comment='工艺版本号 (V1.0, V1.1)'),
        sa.Column('status', sa.String(length=30), nullable=False, default='DRAFT', comment='生命周期状态: DRAFT(草稿), IN_REVIEW(会签审批中), RELEASED(已发布生效), OBSOLETE(作废)'),
        sa.Column('is_current_effective', sa.Boolean(), nullable=False, default=False, comment='是否当前生产有效基准工艺路线'),
        sa.Column('total_setup_time', sa.Float(), nullable=False, default=0.0, comment='总准备工时合计 (小时)'),
        sa.Column('total_run_time', sa.Float(), nullable=False, default=0.0, comment='单件总加工/装配工时合计 (小时)'),
        sa.Column('notes', sa.Text(), nullable=True, comment='工艺编制总说明与指导要求'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['bom_id'], ['mm_plm_bom_header.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('material_id', 'version', 'is_deleted', name='uq_routing_mat_version')
    )
    op.create_index(op.f('ix_mm_plm_routing_id'), 'mm_plm_routing', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_material_id'), 'mm_plm_routing', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_bom_id'), 'mm_plm_routing', ['bom_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_routing_code'), 'mm_plm_routing', ['routing_code'], unique=True)
    op.create_index(op.f('ix_mm_plm_routing_routing_name'), 'mm_plm_routing', ['routing_name'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_is_current_effective'), 'mm_plm_routing', ['is_current_effective'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_is_deleted'), 'mm_plm_routing', ['is_deleted'], unique=False)

    # 2. 创建工艺工序明细表 mm_plm_routing_step
    op.create_table(
        'mm_plm_routing_step',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('routing_id', sa.BigInteger(), nullable=False, comment='所属工艺路线主表ID'),
        sa.Column('step_no', sa.Integer(), nullable=False, default=10, comment='工序步骤序号 (推荐 10, 20, 30... 递增)'),
        sa.Column('operation_id', sa.BigInteger(), nullable=True, comment='关联标准工序库ID'),
        sa.Column('op_code', sa.String(length=50), nullable=False, comment='工序编码快照 (如 OP-20-CNC)'),
        sa.Column('op_name', sa.String(length=100), nullable=False, comment='工序名称快照 (如 主阀体CNC精密机加)'),
        sa.Column('work_center', sa.String(length=50), nullable=True, comment='所属工段/工作中心/设备机台组'),
        sa.Column('setup_time', sa.Float(), nullable=False, default=0.0, comment='批次准备工时 (小时)'),
        sa.Column('run_time', sa.Float(), nullable=False, default=0.5, comment='单件定额工时 (小时/件)'),
        sa.Column('is_quality_gate', sa.Boolean(), nullable=False, default=False, comment='是否质量检验卡控门禁工序 (必须质检签字放行)'),
        sa.Column('sop_document_id', sa.BigInteger(), nullable=True, comment='关联SOP标准作业指导书/工艺图纸ID'),
        sa.Column('description', sa.Text(), nullable=True, comment='工艺操作指导、公差技术要求与刀具夹具说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['operation_id'], ['mm_mes_operation.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['routing_id'], ['mm_plm_routing.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['sop_document_id'], ['mm_plm_document.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_routing_step_id'), 'mm_plm_routing_step', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_step_routing_id'), 'mm_plm_routing_step', ['routing_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_step_operation_id'), 'mm_plm_routing_step', ['operation_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_step_is_deleted'), 'mm_plm_routing_step', ['is_deleted'], unique=False)

    # 3. 创建工位物料分配表 mm_plm_routing_step_material
    op.create_table(
        'mm_plm_routing_step_material',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('routing_step_id', sa.BigInteger(), nullable=False, comment='所属工序步骤ID'),
        sa.Column('bom_item_id', sa.BigInteger(), nullable=False, comment='关联MBOM装配子项行ID'),
        sa.Column('allocated_qty', sa.Float(), nullable=False, default=1.0, comment='该工步装配消耗定额数量'),
        sa.Column('notes', sa.String(length=255), nullable=True, comment='工位装配要点 (如 紧固预紧力矩、配合公差、涂胶要求)'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['bom_item_id'], ['mm_plm_bom_item.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['routing_step_id'], ['mm_plm_routing_step.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_routing_step_material_id'), 'mm_plm_routing_step_material', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_step_material_routing_step_id'), 'mm_plm_routing_step_material', ['routing_step_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_step_material_bom_item_id'), 'mm_plm_routing_step_material', ['bom_item_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_routing_step_material_is_deleted'), 'mm_plm_routing_step_material', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_plm_routing_step_material')
    op.drop_table('mm_plm_routing_step')
    op.drop_table('mm_plm_routing')
