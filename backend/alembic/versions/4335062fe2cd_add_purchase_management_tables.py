"""add_purchase_management_tables

Revision ID: 4335062fe2cd
Revises: 3cd391c51c31
Create Date: 2026-09-17 08:36:49.309375

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '4335062fe2cd'
down_revision: Union[str, None] = '3cd391c51c31'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 采购请购单头表 (mm_erp_purchase_req)
    op.create_table(
        'mm_erp_purchase_req',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('req_no', sa.String(length=50), nullable=False, comment='请购单号 (如 PR-20260917-001)'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='请购主题'),
        sa.Column('source_type', sa.String(length=30), nullable=False, default='MANUAL', comment='来源类型: MRP, MANUAL, EMERGENCY'),
        sa.Column('source_id', sa.BigInteger(), nullable=True, comment='关联需求源ID (如 MRP Suggestion ID)'),
        sa.Column('applicant_id', sa.BigInteger(), nullable=True, comment='申请人用户ID'),
        sa.Column('applicant_name', sa.String(length=50), nullable=True, comment='申请人姓名快照'),
        sa.Column('applied_at', sa.DateTime(), nullable=False, comment='申请时间'),
        sa.Column('total_estimated_amount', sa.Float(), nullable=False, default=0.0, comment='预估总金额'),
        sa.Column('status', sa.String(length=30), nullable=False, default='DRAFT', comment='状态: DRAFT, PENDING_APPROVAL, APPROVED, REJECTED, CLOSED'),
        sa.Column('notes', sa.Text(), nullable=True, comment='请购原因与说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['applicant_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_req_id'), 'mm_erp_purchase_req', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_is_deleted'), 'mm_erp_purchase_req', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_req_no'), 'mm_erp_purchase_req', ['req_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_purchase_req_source_id'), 'mm_erp_purchase_req', ['source_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_status'), 'mm_erp_purchase_req', ['status'], unique=False)

    # 2. 采购订单头表 (mm_erp_purchase_order)
    op.create_table(
        'mm_erp_purchase_order',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('po_no', sa.String(length=50), nullable=False, comment='采购订单号 (如 PO-20260917-001)'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='订单主题'),
        sa.Column('supplier_id', sa.BigInteger(), nullable=False, comment='供应商ID'),
        sa.Column('total_amount', sa.Float(), nullable=False, default=0.0, comment='含税总金额'),
        sa.Column('tax_amount', sa.Float(), nullable=False, default=0.0, comment='税额合计'),
        sa.Column('currency', sa.String(length=10), nullable=False, default='CNY', comment='币种'),
        sa.Column('order_date', sa.Date(), nullable=False, comment='订购日期'),
        sa.Column('buyer_id', sa.BigInteger(), nullable=True, comment='采购员用户ID'),
        sa.Column('buyer_name', sa.String(length=50), nullable=True, comment='采购员姓名快照'),
        sa.Column('status', sa.String(length=30), nullable=False, default='DRAFT', comment='状态: DRAFT, PENDING_APPROVAL, APPROVED, IN_TRANSIT, PARTIALLY_RECEIVED, RECEIVED, CLOSED, CANCELLED'),
        sa.Column('price_over_limit', sa.Boolean(), nullable=False, default=False, comment='是否触发价格超限5%会签'),
        sa.Column('approved_at', sa.DateTime(), nullable=True, comment='审批通过时间'),
        sa.Column('notes', sa.Text(), nullable=True, comment='商务合同与技术条款说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['buyer_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['supplier_id'], ['mm_erp_supplier.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_order_id'), 'mm_erp_purchase_order', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_is_deleted'), 'mm_erp_purchase_order', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_po_no'), 'mm_erp_purchase_order', ['po_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_purchase_order_status'), 'mm_erp_purchase_order', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_supplier_id'), 'mm_erp_purchase_order', ['supplier_id'], unique=False)

    # 3. 采购请购单明细行表 (mm_erp_purchase_req_line)
    op.create_table(
        'mm_erp_purchase_req_line',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('req_id', sa.BigInteger(), nullable=False, comment='所属请购单ID'),
        sa.Column('line_no', sa.Integer(), nullable=False, default=1, comment='行号'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='物料ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('material_name', sa.String(length=100), nullable=False, comment='物料名称快照'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号 (T26xxx/P26xxx，空为公共件)'),
        sa.Column('qty', sa.Float(), nullable=False, default=1.0, comment='申请数量'),
        sa.Column('unit', sa.String(length=20), nullable=False, default='件', comment='单位'),
        sa.Column('estimated_price', sa.Float(), nullable=False, default=0.0, comment='预估单价'),
        sa.Column('need_date', sa.Date(), nullable=False, comment='期望到货日期'),
        sa.Column('suggested_supplier_id', sa.BigInteger(), nullable=True, comment='建议供应商ID'),
        sa.Column('status', sa.String(length=30), nullable=False, default='PENDING', comment='状态: PENDING, CONVERTED, REJECTED'),
        sa.Column('converted_po_id', sa.BigInteger(), nullable=True, comment='转化后采购订单ID'),
        sa.Column('converted_po_line_id', sa.BigInteger(), nullable=True, comment='转化后采购订单明细行ID'),
        sa.Column('notes', sa.Text(), nullable=True, comment='行备注'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['converted_po_id'], ['mm_erp_purchase_order.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['req_id'], ['mm_erp_purchase_req.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['suggested_supplier_id'], ['mm_erp_supplier.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_req_line_converted_po_id'), 'mm_erp_purchase_req_line', ['converted_po_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_converted_po_line_id'), 'mm_erp_purchase_req_line', ['converted_po_line_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_id'), 'mm_erp_purchase_req_line', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_is_deleted'), 'mm_erp_purchase_req_line', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_job_no'), 'mm_erp_purchase_req_line', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_material_code'), 'mm_erp_purchase_req_line', ['material_code'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_material_id'), 'mm_erp_purchase_req_line', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_need_date'), 'mm_erp_purchase_req_line', ['need_date'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_req_id'), 'mm_erp_purchase_req_line', ['req_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_status'), 'mm_erp_purchase_req_line', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_req_line_suggested_supplier_id'), 'mm_erp_purchase_req_line', ['suggested_supplier_id'], unique=False)

    # 4. 采购订单明细行表 (mm_erp_purchase_order_line)
    op.create_table(
        'mm_erp_purchase_order_line',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('po_id', sa.BigInteger(), nullable=False, comment='采购订单ID'),
        sa.Column('line_no', sa.Integer(), nullable=False, default=1, comment='行序号'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='物料ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('material_name', sa.String(length=100), nullable=False, comment='物料名称快照'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号 (T26xxx/P26xxx，空为公共件)'),
        sa.Column('qty', sa.Float(), nullable=False, default=1.0, comment='订购数量'),
        sa.Column('unit', sa.String(length=20), nullable=False, default='件', comment='物料单位'),
        sa.Column('unit_price', sa.Float(), nullable=False, default=0.0, comment='含税单价'),
        sa.Column('tax_rate', sa.Float(), nullable=False, default=0.13, comment='税率 (如 0.13 代表 13%)'),
        sa.Column('amount', sa.Float(), nullable=False, default=0.0, comment='含税行金额 (qty * unit_price)'),
        sa.Column('open_qty', sa.Float(), nullable=False, default=0.0, comment='未收货敞口数量 (初始为 qty)'),
        sa.Column('received_qty', sa.Float(), nullable=False, default=0.0, comment='已累计收货合格入库量'),
        sa.Column('need_date', sa.Date(), nullable=False, comment='承诺交期'),
        sa.Column('warehouse_id', sa.BigInteger(), nullable=True, comment='收货目标仓库ID'),
        sa.Column('req_line_id', sa.BigInteger(), nullable=True, comment='关联请购单行ID'),
        sa.Column('notes', sa.Text(), nullable=True, comment='行备注'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['po_id'], ['mm_erp_purchase_order.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['req_line_id'], ['mm_erp_purchase_req_line.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['warehouse_id'], ['mm_erp_warehouse.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_order_line_id'), 'mm_erp_purchase_order_line', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_is_deleted'), 'mm_erp_purchase_order_line', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_job_no'), 'mm_erp_purchase_order_line', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_material_code'), 'mm_erp_purchase_order_line', ['material_code'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_material_id'), 'mm_erp_purchase_order_line', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_need_date'), 'mm_erp_purchase_order_line', ['need_date'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_po_id'), 'mm_erp_purchase_order_line', ['po_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_order_line_req_line_id'), 'mm_erp_purchase_order_line', ['req_line_id'], unique=False)

    # 5. 采购收货通知主表 (mm_erp_purchase_receipt)
    op.create_table(
        'mm_erp_purchase_receipt',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('receipt_no', sa.String(length=50), nullable=False, comment='收货通知单号 (如 REC-20260917-001)'),
        sa.Column('po_id', sa.BigInteger(), nullable=False, comment='关联采购订单ID'),
        sa.Column('supplier_id', sa.BigInteger(), nullable=False, comment='供应商ID'),
        sa.Column('delivery_note_no', sa.String(length=50), nullable=True, comment='供应商送货单号/运单号'),
        sa.Column('received_date', sa.Date(), nullable=False, comment='到货签收日期'),
        sa.Column('receiver_id', sa.BigInteger(), nullable=True, comment='库管收货人ID'),
        sa.Column('receiver_name', sa.String(length=50), nullable=True, comment='库管收货人姓名快照'),
        sa.Column('status', sa.String(length=30), nullable=False, default='PENDING_INSPECTION', comment='状态: PENDING_INSPECTION(待质检), INSPECTED(已质检), POSTED(已入库过账)'),
        sa.Column('notes', sa.Text(), nullable=True, comment='收货外观与批次说明'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['po_id'], ['mm_erp_purchase_order.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['receiver_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['supplier_id'], ['mm_erp_supplier.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_receipt_id'), 'mm_erp_purchase_receipt', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_is_deleted'), 'mm_erp_purchase_receipt', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_po_id'), 'mm_erp_purchase_receipt', ['po_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_receipt_no'), 'mm_erp_purchase_receipt', ['receipt_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_status'), 'mm_erp_purchase_receipt', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_supplier_id'), 'mm_erp_purchase_receipt', ['supplier_id'], unique=False)

    # 6. 收货明细与 IQC 质检行表 (mm_erp_purchase_receipt_line)
    op.create_table(
        'mm_erp_purchase_receipt_line',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('receipt_id', sa.BigInteger(), nullable=False, comment='所属收货单ID'),
        sa.Column('po_line_id', sa.BigInteger(), nullable=False, comment='关联PO明细行ID'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='物料ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('material_name', sa.String(length=100), nullable=False, comment='物料名称快照'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号快照'),
        sa.Column('arrival_qty', sa.Float(), nullable=False, default=1.0, comment='本次实际到货签收量'),
        sa.Column('accepted_qty', sa.Float(), nullable=False, default=0.0, comment='IQC检验合格良品数'),
        sa.Column('concession_qty', sa.Float(), nullable=False, default=0.0, comment='让步接收数 (降级入库)'),
        sa.Column('scrap_qty', sa.Float(), nullable=False, default=0.0, comment='报废数'),
        sa.Column('returned_qty', sa.Float(), nullable=False, default=0.0, comment='退货数'),
        sa.Column('qc_status', sa.String(length=20), nullable=False, default='PENDING', comment='质检状态: PENDING, PASS, FAIL, CONCESSION'),
        sa.Column('qc_inspector_id', sa.BigInteger(), nullable=True, comment='检验员用户ID'),
        sa.Column('qc_inspector_name', sa.String(length=50), nullable=True, comment='检验员姓名快照'),
        sa.Column('qc_time', sa.DateTime(), nullable=True, comment='质检时间'),
        sa.Column('qc_notes', sa.Text(), nullable=True, comment='质检报告与不合格处置说明'),
        sa.Column('stock_movement_id', sa.BigInteger(), nullable=True, comment='关联入库凭证ID'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['po_line_id'], ['mm_erp_purchase_order_line.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['qc_inspector_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['receipt_id'], ['mm_erp_purchase_receipt.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['stock_movement_id'], ['mm_erp_stock_movement.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_id'), 'mm_erp_purchase_receipt_line', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_is_deleted'), 'mm_erp_purchase_receipt_line', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_job_no'), 'mm_erp_purchase_receipt_line', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_material_code'), 'mm_erp_purchase_receipt_line', ['material_code'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_material_id'), 'mm_erp_purchase_receipt_line', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_po_line_id'), 'mm_erp_purchase_receipt_line', ['po_line_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_receipt_id'), 'mm_erp_purchase_receipt_line', ['receipt_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_receipt_line_stock_movement_id'), 'mm_erp_purchase_receipt_line', ['stock_movement_id'], unique=False)

    # 7. 采购对账与发票付款登记台账表 (mm_erp_purchase_invoice)
    op.create_table(
        'mm_erp_purchase_invoice',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('invoice_no', sa.String(length=50), nullable=False, comment='发票号码'),
        sa.Column('supplier_id', sa.BigInteger(), nullable=False, comment='供应商ID'),
        sa.Column('invoice_amount', sa.Float(), nullable=False, default=0.0, comment='发票含税金额'),
        sa.Column('tax_amount', sa.Float(), nullable=False, default=0.0, comment='发票税额'),
        sa.Column('invoice_date', sa.Date(), nullable=False, comment='开票日期'),
        sa.Column('due_date', sa.Date(), nullable=True, comment='预计付款截止日期'),
        sa.Column('receipt_ids', sa.JSON(), nullable=True, comment='关联的一组收货单ID列表 [1, 2, ...]'),
        sa.Column('status', sa.String(length=30), nullable=False, default='REGISTERED', comment='状态: REGISTERED(已登记), APPROVED(已对账确认), PAID(已付清)'),
        sa.Column('paid_amount', sa.Float(), nullable=False, default=0.0, comment='已付金额'),
        sa.Column('notes', sa.Text(), nullable=True, comment='对账说明与付款备注'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False),
        sa.ForeignKeyConstraint(['supplier_id'], ['mm_erp_supplier.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_purchase_invoice_id'), 'mm_erp_purchase_invoice', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_invoice_invoice_no'), 'mm_erp_purchase_invoice', ['invoice_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_purchase_invoice_is_deleted'), 'mm_erp_purchase_invoice', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_invoice_status'), 'mm_erp_purchase_invoice', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_purchase_invoice_supplier_id'), 'mm_erp_purchase_invoice', ['supplier_id'], unique=False)


def downgrade() -> None:
    op.drop_table('mm_erp_purchase_invoice')
    op.drop_table('mm_erp_purchase_receipt_line')
    op.drop_table('mm_erp_purchase_receipt')
    op.drop_table('mm_erp_purchase_order_line')
    op.drop_table('mm_erp_purchase_req_line')
    op.drop_table('mm_erp_purchase_order')
    op.drop_table('mm_erp_purchase_req')
