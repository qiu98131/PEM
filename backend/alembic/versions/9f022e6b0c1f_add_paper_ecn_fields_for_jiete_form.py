"""add_paper_ecn_fields_for_jiete_form

Revision ID: 9f022e6b0c1f
Revises: c6e3a3856953
Create Date: 2026-09-03 11:11:37.507828

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '9f022e6b0c1f'
down_revision: Union[str, None] = 'c6e3a3856953'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为 mm_plm_ecn 主表增加四川杰特纸质更改单相关字段与工作流字段
    op.add_column('mm_plm_ecn', sa.Column('doc_form_no', sa.String(length=50), nullable=True, server_default='JT/QR（7.5）-J05', comment='表单代号 (如 JT/QR（7.5）-J05)'))
    op.add_column('mm_plm_ecn', sa.Column('initiator_dept', sa.String(length=50), nullable=True, server_default='技术部', comment='编制部门 (如 技术部)'))
    op.add_column('mm_plm_ecn', sa.Column('distribution_depts', sa.String(length=255), nullable=True, server_default='质保部、物保部、生计部、总装、综合、金工、技术部、资料室', comment='发放单位'))
    op.add_column('mm_plm_ecn', sa.Column('product_model', sa.String(length=100), nullable=True, comment='产品型号 (如 CZS.0 车载式箱体、3DY750.0)'))
    op.add_column('mm_plm_ecn', sa.Column('change_finish_time', sa.DateTime(), nullable=True, comment='更改完成时间'))
    op.add_column('mm_plm_ecn', sa.Column('craft_signer', sa.String(length=50), nullable=True, comment='工艺会签人'))
    op.add_column('mm_plm_ecn', sa.Column('quota_signer', sa.String(length=50), nullable=True, comment='定额会签人'))
    op.add_column('mm_plm_ecn', sa.Column('standard_signer', sa.String(length=50), nullable=True, comment='标准化审查人'))
    op.add_column('mm_plm_ecn', sa.Column('audit_signer', sa.String(length=50), nullable=True, comment='审核人'))
    op.add_column('mm_plm_ecn', sa.Column('approve_signer', sa.String(length=50), nullable=True, comment='审定人 (技术总监/副总)'))
    op.add_column('mm_plm_ecn', sa.Column('flow_instance_id', sa.BigInteger(), nullable=True, comment='关联工作流实例ID'))
    op.create_index(op.f('ix_mm_plm_ecn_flow_instance_id'), 'mm_plm_ecn', ['flow_instance_id'], unique=False)

    # 2. 为 mm_plm_ecn_affected_item 明细表增加杰特纸质明细字段
    op.add_column('mm_plm_ecn_affected_item', sa.Column('sort_order', sa.Integer(), nullable=True, server_default='1', comment='明细序号 (1, 2, 3...)'))
    op.add_column('mm_plm_ecn_affected_item', sa.Column('before_content', sa.Text(), nullable=True, comment='原为 (如 新增图纸, 2021年4月底图作废, Φ25X350)'))
    op.add_column('mm_plm_ecn_affected_item', sa.Column('change_mark', sa.String(length=20), nullable=True, server_default='——', comment='更改标记 (如 ——, a, b)'))
    op.add_column('mm_plm_ecn_affected_item', sa.Column('change_places', sa.String(length=20), nullable=True, server_default='1', comment='更改处数 (如 1, 2)'))
    op.add_column('mm_plm_ecn_affected_item', sa.Column('after_content', sa.Text(), nullable=True, comment='应改为 (如 执行2026年6月底图, Φ25X500)'))
    op.add_column('mm_plm_ecn_affected_item', sa.Column('change_item_reason', sa.String(length=255), nullable=True, server_default='设计调整', comment='更改原因 (如 设计调整)'))
    op.add_column('mm_plm_ecn_affected_item', sa.Column('disposition_req', sa.String(length=100), nullable=True, server_default='用完为止', comment='在制品和库存品处理要求 (如 用完为止, 报废, 返工)'))


def downgrade() -> None:
    op.drop_column('mm_plm_ecn_affected_item', 'disposition_req')
    op.drop_column('mm_plm_ecn_affected_item', 'change_item_reason')
    op.drop_column('mm_plm_ecn_affected_item', 'after_content')
    op.drop_column('mm_plm_ecn_affected_item', 'change_places')
    op.drop_column('mm_plm_ecn_affected_item', 'change_mark')
    op.drop_column('mm_plm_ecn_affected_item', 'before_content')
    op.drop_column('mm_plm_ecn_affected_item', 'sort_order')

    op.drop_index(op.f('ix_mm_plm_ecn_flow_instance_id'), table_name='mm_plm_ecn')
    op.drop_column('mm_plm_ecn', 'flow_instance_id')
    op.drop_column('mm_plm_ecn', 'approve_signer')
    op.drop_column('mm_plm_ecn', 'audit_signer')
    op.drop_column('mm_plm_ecn', 'standard_signer')
    op.drop_column('mm_plm_ecn', 'quota_signer')
    op.drop_column('mm_plm_ecn', 'craft_signer')
    op.drop_column('mm_plm_ecn', 'change_finish_time')
    op.drop_column('mm_plm_ecn', 'product_model')
    op.drop_column('mm_plm_ecn', 'distribution_depts')
    op.drop_column('mm_plm_ecn', 'initiator_dept')
    op.drop_column('mm_plm_ecn', 'doc_form_no')
