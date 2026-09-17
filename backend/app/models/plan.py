from sqlalchemy import JSON, BigInteger, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class MpsVersion(BaseModel):
    __tablename__ = 'mm_erp_mps_version'
    version_no = Column(String(50), unique=True, index=True, nullable=False, comment='MPS版本号')
    title = Column(String(150), nullable=False, comment='计划主题')
    plan_weeks = Column(Integer, default=8, nullable=False, comment='计划周期窗口周数')
    start_date = Column(Date, nullable=False, comment='计划窗口起始周一')
    end_date = Column(Date, nullable=False, comment='计划窗口截止周日')
    status = Column(String(30), default='DRAFT', nullable=False, comment='状态: DRAFT, SIMULATED, PENDING_APPROVAL, RELEASED, FROZEN')
    approve_flow_id = Column(BigInteger, nullable=True, comment='关联审批流实例ID')
    published_at = Column(DateTime, nullable=True, comment='发布时间')
    published_by_user_id = Column(BigInteger, ForeignKey('mm_base_user.id', ondelete='SET NULL'), nullable=True, comment='发布人ID')
    published_by_name = Column(String(50), nullable=True, comment='发布人姓名快照')
    notes = Column(Text, nullable=True, comment='说明备注')

    lines = relationship('MpsLine', back_populates='version', cascade='all, delete-orphan', order_by='MpsLine.id')
    published_by = relationship('User', foreign_keys=[published_by_user_id])

class MpsLine(BaseModel):
    __tablename__ = 'mm_erp_mps_line'
    version_id = Column(BigInteger, ForeignKey('mm_erp_mps_version.id', ondelete='CASCADE'), nullable=False, index=True, comment='所属MPS版本ID')
    job_no = Column(String(20), index=True, nullable=True, comment='非标作业号')
    project_id = Column(BigInteger, ForeignKey('mm_erp_project.id', ondelete='SET NULL'), nullable=True, index=True, comment='关联项目ID')
    order_id = Column(BigInteger, ForeignKey('mm_erp_sales_order.id', ondelete='SET NULL'), nullable=True, index=True, comment='关联销售订单ID')
    schedule_id = Column(BigInteger, ForeignKey('mm_erp_so_schedule.id', ondelete='SET NULL'), nullable=True, index=True, comment='关联订单交付计划行ID')
    material_id = Column(BigInteger, ForeignKey('mm_plm_item.id', ondelete='RESTRICT'), nullable=False, index=True, comment='计划物料ID')
    material_code = Column(String(50), nullable=False, index=True, comment='物料编码快照')
    material_name = Column(String(100), nullable=False, comment='物料名称快照')
    bucket_date = Column(Date, nullable=False, index=True, comment='周桶起始日期')
    week_num = Column(Integer, default=1, nullable=False, comment='计划窗口内第几周')
    source_type = Column(String(30), default='ORDER', nullable=False, comment='需求源类型: ORDER, PROTOTYPE, SPARE, STOCK')
    demand_qty = Column(Float, default=0.0, nullable=False, comment='计划毛需求数量')
    produce_qty = Column(Float, default=0.0, nullable=False, comment='调整后计划产出量')
    pir_qty = Column(Float, default=0.0, nullable=False, comment='计划独立需求量(PIR)')
    status = Column(String(30), default='PLANNED', nullable=False, comment='状态: PLANNED, IN_PRODUCTION, COMPLETED')
    notes = Column(Text, nullable=True, comment='备注说明')

    version = relationship('MpsVersion', back_populates='lines')
    material = relationship('Material', foreign_keys=[material_id])
    order = relationship('SalesOrder', foreign_keys=[order_id])
    project = relationship('Project', foreign_keys=[project_id])
    schedule = relationship('SalesOrderSchedule', foreign_keys=[schedule_id])

class MrpRun(BaseModel):
    __tablename__ = 'mm_erp_mrp_run'
    run_no = Column(String(50), unique=True, index=True, nullable=False, comment='MRP运行批次号')
    mps_version_id = Column(BigInteger, ForeignKey('mm_erp_mps_version.id', ondelete='SET NULL'), nullable=True, index=True, comment='关联MPS版本ID')
    scope = Column(String(30), default='ALL', nullable=False, comment='运行范围: ALL, PRODUCT_LINE, JOB')
    job_no = Column(String(20), index=True, nullable=True, comment='单作业号运算过滤')
    as_of_date = Column(Date, nullable=False, comment='计划基准日')
    param_json = Column(JSON, nullable=True, default=dict, comment='运行配置参数')
    status = Column(String(30), default='QUEUED', nullable=False, comment='状态: QUEUED, RUNNING, SUCCESS, FAILED')
    total_suggestions = Column(Integer, default=0, nullable=False, comment='生成建议条数')
    duration_ms = Column(Integer, default=0, nullable=False, comment='运算耗时(毫秒)')
    error_msg = Column(Text, nullable=True, comment='失败原因')
    triggered_by_user_id = Column(BigInteger, ForeignKey('mm_base_user.id', ondelete='SET NULL'), nullable=True, comment='触发用户ID')
    triggered_by_name = Column(String(50), nullable=True, comment='触发用户姓名')

    suggestions = relationship('MrpSuggestion', back_populates='run', cascade='all, delete-orphan', order_by='MrpSuggestion.id')
    llc_snapshots = relationship('LlcSnapshot', back_populates='run', cascade='all, delete-orphan')
    mps_version = relationship('MpsVersion', foreign_keys=[mps_version_id])
    triggered_by = relationship('User', foreign_keys=[triggered_by_user_id])

class MrpSuggestion(BaseModel):
    __tablename__ = 'mm_erp_mrp_suggestion'
    run_id = Column(BigInteger, ForeignKey('mm_erp_mrp_run.id', ondelete='CASCADE'), nullable=False, index=True, comment='所属MRP运行批次ID')
    suggest_no = Column(String(50), unique=True, index=True, nullable=False, comment='建议流水号')
    job_no = Column(String(20), index=True, nullable=True, comment='追溯作业号')
    project_id = Column(BigInteger, ForeignKey('mm_erp_project.id', ondelete='SET NULL'), nullable=True, index=True, comment='关联项目ID')
    order_id = Column(BigInteger, ForeignKey('mm_erp_sales_order.id', ondelete='SET NULL'), nullable=True, index=True, comment='关联订单ID')
    material_id = Column(BigInteger, ForeignKey('mm_plm_item.id', ondelete='RESTRICT'), nullable=False, index=True, comment='物料ID')
    material_code = Column(String(50), nullable=False, index=True, comment='物料编码快照')
    material_name = Column(String(100), nullable=False, comment='物料名称快照')
    suggest_type = Column(String(20), nullable=False, comment='建议类型: PUR, PRO')
    bom_level = Column(Integer, default=0, nullable=False, comment='BOM展开层级')
    parent_material_id = Column(BigInteger, ForeignKey('mm_plm_item.id', ondelete='SET NULL'), nullable=True, index=True, comment='父项物料ID')
    parent_suggestion_id = Column(BigInteger, ForeignKey('mm_erp_mrp_suggestion.id', ondelete='SET NULL'), nullable=True, index=True, comment='父项建议ID')
    gross_demand = Column(Float, default=0.0, nullable=False, comment='毛需求量')
    stock_available = Column(Float, default=0.0, nullable=False, comment='可用库存量')
    stock_reserved = Column(Float, default=0.0, nullable=False, comment='专属占用量')
    stock_in_transit = Column(Float, default=0.0, nullable=False, comment='在途采购量')
    safety_stock = Column(Float, default=0.0, nullable=False, comment='安全库存')
    net_demand = Column(Float, default=0.0, nullable=False, comment='净需求量')
    suggest_qty = Column(Float, default=0.0, nullable=False, comment='建议数量')
    lot_rule = Column(String(20), default='LFL', nullable=False, comment='批量规则: LFL, MOQ, INCREMENT')
    need_date = Column(Date, nullable=False, index=True, comment='需求到期日')
    start_date = Column(Date, nullable=False, index=True, comment='建议开工/下单日')
    lead_time_days = Column(Integer, default=0, nullable=False, comment='提前期天数')
    source_type = Column(String(30), default='MPS_PIR', nullable=False, comment='需求来源')
    source_id = Column(BigInteger, nullable=True, comment='需求源主键ID')
    is_firm = Column(Boolean, default=False, nullable=False, comment='是否人工锁定')
    conflict_flag = Column(Boolean, default=False, nullable=False, comment='锁定冲突标记')
    status = Column(String(30), default='PENDING', nullable=False, comment='状态: PENDING, CONVERTED, IGNORED')
    converted_to = Column(String(30), nullable=True, comment='转化目标: PR, WORK_ORDER')
    converted_doc_id = Column(BigInteger, nullable=True, comment='转化单据ID')
    converted_doc_no = Column(String(50), nullable=True, comment='转化单据号')
    notes = Column(Text, nullable=True, comment='说明备注')

    run = relationship('MrpRun', back_populates='suggestions')
    material = relationship('Material', foreign_keys=[material_id])
    parent_material = relationship('Material', foreign_keys=[parent_material_id])
    parent_suggestion = relationship('MrpSuggestion', remote_side='MrpSuggestion.id', foreign_keys=[parent_suggestion_id])
    order = relationship('SalesOrder', foreign_keys=[order_id])
    project = relationship('Project', foreign_keys=[project_id])

    @property
    def action_type(self):
        return self.suggest_type

    @property
    def suggested_qty(self):
        return self.suggest_qty

class LlcSnapshot(BaseModel):
    __tablename__ = 'mm_erp_llc_snapshot'
    run_id = Column(BigInteger, ForeignKey('mm_erp_mrp_run.id', ondelete='CASCADE'), nullable=False, index=True, comment='所属MRP批次ID')
    material_id = Column(BigInteger, ForeignKey('mm_plm_item.id', ondelete='RESTRICT'), nullable=False, index=True, comment='物料ID')
    material_code = Column(String(50), nullable=False, index=True, comment='物料编码快照')
    llc_level = Column(Integer, default=0, nullable=False, index=True, comment='低层码')
    calculated_at = Column(DateTime, nullable=False, comment='计算时间')

    run = relationship('MrpRun', back_populates='llc_snapshots')
    material = relationship('Material', foreign_keys=[material_id])
