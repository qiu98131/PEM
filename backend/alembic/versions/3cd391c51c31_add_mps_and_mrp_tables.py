from alembic import op
import sqlalchemy as sa
from typing import Sequence, Union

revision: str = '3cd391c51c31'
down_revision: Union[str, None] = '0e570d9a8e2b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # 1. 创建主生产计划版本表 (mm_erp_mps_version)
    op.create_table(
        'mm_erp_mps_version',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('version_no', sa.String(length=50), nullable=False, comment='MPS版本号'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='计划主题'),
        sa.Column('plan_weeks', sa.Integer(), nullable=False, default=8, comment='计划周期窗口周数'),
        sa.Column('start_date', sa.Date(), nullable=False, comment='计划窗口起始周一'),
        sa.Column('end_date', sa.Date(), nullable=False, comment='计划窗口截止周日'),
        sa.Column('status', sa.String(length=30), nullable=False, default='DRAFT', comment='状态: DRAFT, SIMULATED, PENDING_APPROVAL, RELEASED, FROZEN'),
        sa.Column('approve_flow_id', sa.BigInteger(), nullable=True, comment='关联审批流实例ID'),
        sa.Column('published_at', sa.DateTime(), nullable=True, comment='发布时间'),
        sa.Column('published_by_user_id', sa.BigInteger(), nullable=True, comment='发布人ID'),
        sa.Column('published_by_name', sa.String(length=50), nullable=True, comment='发布人姓名快照'),
        sa.Column('notes', sa.Text(), nullable=True, comment='说明备注'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['published_by_user_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_mps_version_id'), 'mm_erp_mps_version', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_version_is_deleted'), 'mm_erp_mps_version', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_version_version_no'), 'mm_erp_mps_version', ['version_no'], unique=True)

    # 2. 创建主生产计划明细行表 (mm_erp_mps_line)
    op.create_table(
        'mm_erp_mps_line',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('version_id', sa.BigInteger(), nullable=False, comment='所属MPS版本ID'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联项目ID'),
        sa.Column('order_id', sa.BigInteger(), nullable=True, comment='关联销售订单ID'),
        sa.Column('schedule_id', sa.BigInteger(), nullable=True, comment='关联订单交付计划行ID'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='计划物料ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('material_name', sa.String(length=100), nullable=False, comment='物料名称快照'),
        sa.Column('bucket_date', sa.Date(), nullable=False, comment='周桶起始日期'),
        sa.Column('week_num', sa.Integer(), nullable=False, default=1, comment='计划窗口内第几周'),
        sa.Column('source_type', sa.String(length=30), nullable=False, default='ORDER', comment='需求源类型: ORDER, PROTOTYPE, SPARE, STOCK'),
        sa.Column('demand_qty', sa.Float(), nullable=False, default=0.0, comment='计划毛需求数量'),
        sa.Column('produce_qty', sa.Float(), nullable=False, default=0.0, comment='调整后计划产出量'),
        sa.Column('pir_qty', sa.Float(), nullable=False, default=0.0, comment='计划独立需求量(PIR)'),
        sa.Column('status', sa.String(length=30), nullable=False, default='PLANNED', comment='状态: PLANNED, IN_PRODUCTION, COMPLETED'),
        sa.Column('notes', sa.Text(), nullable=True, comment='备注说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['order_id'], ['mm_erp_sales_order.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['schedule_id'], ['mm_erp_so_schedule.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['version_id'], ['mm_erp_mps_version.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_mps_line_bucket_date'), 'mm_erp_mps_line', ['bucket_date'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_id'), 'mm_erp_mps_line', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_is_deleted'), 'mm_erp_mps_line', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_job_no'), 'mm_erp_mps_line', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_material_code'), 'mm_erp_mps_line', ['material_code'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_material_id'), 'mm_erp_mps_line', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_order_id'), 'mm_erp_mps_line', ['order_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_project_id'), 'mm_erp_mps_line', ['project_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_schedule_id'), 'mm_erp_mps_line', ['schedule_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mps_line_version_id'), 'mm_erp_mps_line', ['version_id'], unique=False)

    # 3. 创建物料需求计划批次表 (mm_erp_mrp_run)
    op.create_table(
        'mm_erp_mrp_run',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('run_no', sa.String(length=50), nullable=False, comment='MRP运行批次号'),
        sa.Column('mps_version_id', sa.BigInteger(), nullable=True, comment='关联MPS版本ID'),
        sa.Column('scope', sa.String(length=30), nullable=False, default='ALL', comment='运行范围: ALL, PRODUCT_LINE, JOB'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='单作业号运算过滤'),
        sa.Column('as_of_date', sa.Date(), nullable=False, comment='计划基准日'),
        sa.Column('param_json', sa.JSON(), nullable=True, comment='运行配置参数'),
        sa.Column('status', sa.String(length=30), nullable=False, default='QUEUED', comment='状态: QUEUED, RUNNING, SUCCESS, FAILED'),
        sa.Column('total_suggestions', sa.Integer(), nullable=False, default=0, comment='生成建议条数'),
        sa.Column('duration_ms', sa.Integer(), nullable=False, default=0, comment='运算耗时(毫秒)'),
        sa.Column('error_msg', sa.Text(), nullable=True, comment='失败原因'),
        sa.Column('triggered_by_user_id', sa.BigInteger(), nullable=True, comment='触发用户ID'),
        sa.Column('triggered_by_name', sa.String(length=50), nullable=True, comment='触发用户姓名'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['mps_version_id'], ['mm_erp_mps_version.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['triggered_by_user_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_mrp_run_id'), 'mm_erp_mrp_run', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_run_is_deleted'), 'mm_erp_mrp_run', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_run_job_no'), 'mm_erp_mrp_run', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_run_mps_version_id'), 'mm_erp_mrp_run', ['mps_version_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_run_run_no'), 'mm_erp_mrp_run', ['run_no'], unique=True)

    # 4. 创建物料需求计划建议表 (mm_erp_mrp_suggestion)
    op.create_table(
        'mm_erp_mrp_suggestion',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('run_id', sa.BigInteger(), nullable=False, comment='所属MRP运行批次ID'),
        sa.Column('suggest_no', sa.String(length=50), nullable=False, comment='建议流水号'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='追溯作业号'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联项目ID'),
        sa.Column('order_id', sa.BigInteger(), nullable=True, comment='关联订单ID'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='物料ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('material_name', sa.String(length=100), nullable=False, comment='物料名称快照'),
        sa.Column('suggest_type', sa.String(length=20), nullable=False, comment='建议类型: PUR, PRO'),
        sa.Column('bom_level', sa.Integer(), nullable=False, default=0, comment='BOM展开层级'),
        sa.Column('parent_material_id', sa.BigInteger(), nullable=True, comment='父项物料ID'),
        sa.Column('parent_suggestion_id', sa.BigInteger(), nullable=True, comment='父项建议ID'),
        sa.Column('gross_demand', sa.Float(), nullable=False, default=0.0, comment='毛需求量'),
        sa.Column('stock_available', sa.Float(), nullable=False, default=0.0, comment='可用库存量'),
        sa.Column('stock_reserved', sa.Float(), nullable=False, default=0.0, comment='专属占用量'),
        sa.Column('stock_in_transit', sa.Float(), nullable=False, default=0.0, comment='在途采购量'),
        sa.Column('safety_stock', sa.Float(), nullable=False, default=0.0, comment='安全库存'),
        sa.Column('net_demand', sa.Float(), nullable=False, default=0.0, comment='净需求量'),
        sa.Column('suggest_qty', sa.Float(), nullable=False, default=0.0, comment='建议数量'),
        sa.Column('lot_rule', sa.String(length=20), nullable=False, default='LFL', comment='批量规则: LFL, MOQ, INCREMENT'),
        sa.Column('need_date', sa.Date(), nullable=False, comment='需求到期日'),
        sa.Column('start_date', sa.Date(), nullable=False, comment='建议开工/下单日'),
        sa.Column('lead_time_days', sa.Integer(), nullable=False, default=0, comment='提前期天数'),
        sa.Column('source_type', sa.String(length=30), nullable=False, default='MPS_PIR', comment='需求来源'),
        sa.Column('source_id', sa.BigInteger(), nullable=True, comment='需求源主键ID'),
        sa.Column('is_firm', sa.Boolean(), nullable=False, default=False, comment='是否人工锁定'),
        sa.Column('conflict_flag', sa.Boolean(), nullable=False, default=False, comment='锁定冲突标记'),
        sa.Column('status', sa.String(length=30), nullable=False, default='PENDING', comment='状态: PENDING, CONVERTED, IGNORED'),
        sa.Column('converted_to', sa.String(length=30), nullable=True, comment='转化目标: PR, WORK_ORDER'),
        sa.Column('converted_doc_id', sa.BigInteger(), nullable=True, comment='转化单据ID'),
        sa.Column('converted_doc_no', sa.String(length=50), nullable=True, comment='转化单据号'),
        sa.Column('notes', sa.Text(), nullable=True, comment='说明备注'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['order_id'], ['mm_erp_sales_order.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['parent_material_id'], ['mm_plm_item.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['parent_suggestion_id'], ['mm_erp_mrp_suggestion.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['run_id'], ['mm_erp_mrp_run.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_id'), 'mm_erp_mrp_suggestion', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_is_deleted'), 'mm_erp_mrp_suggestion', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_job_no'), 'mm_erp_mrp_suggestion', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_material_code'), 'mm_erp_mrp_suggestion', ['material_code'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_material_id'), 'mm_erp_mrp_suggestion', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_need_date'), 'mm_erp_mrp_suggestion', ['need_date'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_order_id'), 'mm_erp_mrp_suggestion', ['order_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_parent_material_id'), 'mm_erp_mrp_suggestion', ['parent_material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_parent_suggestion_id'), 'mm_erp_mrp_suggestion', ['parent_suggestion_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_project_id'), 'mm_erp_mrp_suggestion', ['project_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_run_id'), 'mm_erp_mrp_suggestion', ['run_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_start_date'), 'mm_erp_mrp_suggestion', ['start_date'], unique=False)
    op.create_index(op.f('ix_mm_erp_mrp_suggestion_suggest_no'), 'mm_erp_mrp_suggestion', ['suggest_no'], unique=True)

    # 5. 创建低层码快照表 (mm_erp_llc_snapshot)
    op.create_table(
        'mm_erp_llc_snapshot',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('run_id', sa.BigInteger(), nullable=False, comment='所属MRP批次ID'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='物料ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('llc_level', sa.Integer(), nullable=False, default=0, comment='低层码'),
        sa.Column('calculated_at', sa.DateTime(), nullable=False, comment='计算时间'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['run_id'], ['mm_erp_mrp_run.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_llc_snapshot_id'), 'mm_erp_llc_snapshot', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_llc_snapshot_is_deleted'), 'mm_erp_llc_snapshot', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_llc_snapshot_llc_level'), 'mm_erp_llc_snapshot', ['llc_level'], unique=False)
    op.create_index(op.f('ix_mm_erp_llc_snapshot_material_id'), 'mm_erp_llc_snapshot', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_llc_snapshot_run_id'), 'mm_erp_llc_snapshot', ['run_id'], unique=False)

    # 6. 扩展销售订单交付计划行表 (mm_erp_so_schedule)
    op.add_column('mm_erp_so_schedule', sa.Column('is_mps_planned', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='是否已被MPS主生产计划排产纳入'))
    op.add_column('mm_erp_so_schedule', sa.Column('mps_line_id', sa.BigInteger(), nullable=True, comment='关联MPS明细行ID'))
    op.create_foreign_key('fk_so_schedule_mps_line', 'mm_erp_so_schedule', 'mm_erp_mps_line', ['mps_line_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_mm_erp_so_schedule_mps_line_id'), 'mm_erp_so_schedule', ['mps_line_id'], unique=False)

def downgrade() -> None:
    # 1. 恢复 mm_erp_so_schedule
    op.drop_constraint('fk_so_schedule_mps_line', 'mm_erp_so_schedule', type_='foreignkey')
    op.drop_index(op.f('ix_mm_erp_so_schedule_mps_line_id'), table_name='mm_erp_so_schedule')
    op.drop_column('mm_erp_so_schedule', 'mps_line_id')
    op.drop_column('mm_erp_so_schedule', 'is_mps_planned')

    # 2. 删除低层码快照表
    op.drop_index(op.f('ix_mm_erp_llc_snapshot_run_id'), table_name='mm_erp_llc_snapshot')
    op.drop_index(op.f('ix_mm_erp_llc_snapshot_material_id'), table_name='mm_erp_llc_snapshot')
    op.drop_index(op.f('ix_mm_erp_llc_snapshot_llc_level'), table_name='mm_erp_llc_snapshot')
    op.drop_index(op.f('ix_mm_erp_llc_snapshot_is_deleted'), table_name='mm_erp_llc_snapshot')
    op.drop_index(op.f('ix_mm_erp_llc_snapshot_id'), table_name='mm_erp_llc_snapshot')
    op.drop_table('mm_erp_llc_snapshot')

    # 3. 删除 MRP 建议表
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_suggest_no'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_start_date'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_run_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_project_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_parent_suggestion_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_parent_material_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_order_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_need_date'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_material_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_material_code'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_job_no'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_is_deleted'), table_name='mm_erp_mrp_suggestion')
    op.drop_index(op.f('ix_mm_erp_mrp_suggestion_id'), table_name='mm_erp_mrp_suggestion')
    op.drop_table('mm_erp_mrp_suggestion')

    # 4. 删除 MRP 运行表
    op.drop_index(op.f('ix_mm_erp_mrp_run_run_no'), table_name='mm_erp_mrp_run')
    op.drop_index(op.f('ix_mm_erp_mrp_run_mps_version_id'), table_name='mm_erp_mrp_run')
    op.drop_index(op.f('ix_mm_erp_mrp_run_job_no'), table_name='mm_erp_mrp_run')
    op.drop_index(op.f('ix_mm_erp_mrp_run_is_deleted'), table_name='mm_erp_mrp_run')
    op.drop_index(op.f('ix_mm_erp_mrp_run_id'), table_name='mm_erp_mrp_run')
    op.drop_table('mm_erp_mrp_run')

    # 5. 删除 MPS 明细行表
    op.drop_index(op.f('ix_mm_erp_mps_line_version_id'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_schedule_id'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_project_id'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_order_id'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_material_id'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_material_code'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_job_no'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_is_deleted'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_id'), table_name='mm_erp_mps_line')
    op.drop_index(op.f('ix_mm_erp_mps_line_bucket_date'), table_name='mm_erp_mps_line')
    op.drop_table('mm_erp_mps_line')

    # 6. 删除 MPS 版本表
    op.drop_index(op.f('ix_mm_erp_mps_version_version_no'), table_name='mm_erp_mps_version')
    op.drop_index(op.f('ix_mm_erp_mps_version_is_deleted'), table_name='mm_erp_mps_version')
    op.drop_index(op.f('ix_mm_erp_mps_version_id'), table_name='mm_erp_mps_version')
    op.drop_table('mm_erp_mps_version')
