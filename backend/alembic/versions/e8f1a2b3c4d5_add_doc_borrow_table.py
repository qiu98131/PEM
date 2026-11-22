"""add_doc_borrow_table

Revision ID: e8f1a2b3c4d5
Revises: 241b97866265
Create Date: 2026-11-21 21:00:00.000000

PDM 先行启用修补：新增图文档借阅台账 mm_plm_doc_borrow。
此前系统只有“受控发放”（部门级），没有个人级“借阅/借用”登记与归还闭环，
发放台账与借阅台账无法区分，借出未还无从追踪。
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e8f1a2b3c4d5'
down_revision: Union[str, None] = '241b97866265'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mm_plm_doc_borrow',
        sa.Column('borrow_no', sa.String(length=50), nullable=False, comment='借阅单号 (如 BOR-20261121-AB12CD)'),
        sa.Column('document_id', sa.BigInteger(), nullable=False, comment='借阅图文档ID'),
        sa.Column('doc_revision_id', sa.BigInteger(), nullable=True, comment='借阅的具体图纸版本ID'),
        sa.Column('borrower_id', sa.BigInteger(), nullable=True, comment='借阅人用户ID'),
        sa.Column('borrower_name', sa.String(length=50), nullable=True, comment='借阅人姓名'),
        sa.Column('borrow_purpose', sa.String(length=200), nullable=True, comment='借阅用途 (如 车间加工查图、质检比对)'),
        sa.Column('expected_return_date', sa.DateTime(), nullable=True, comment='预计归还时间'),
        sa.Column('borrow_time', sa.DateTime(), nullable=False, comment='借阅时间'),
        sa.Column('return_time', sa.DateTime(), nullable=True, comment='实际归还时间'),
        sa.Column('returned_by', sa.String(length=50), nullable=True, comment='归还经办人姓名'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='BORROWED', comment='状态: BORROWED(借出未还), RETURNED(已归还)'),
        sa.Column('notes', sa.Text(), nullable=True, comment='备注'),
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['mm_plm_document.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doc_revision_id'], ['mm_plm_document_revision.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['borrower_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_mm_plm_doc_borrow_borrow_no'), 'mm_plm_doc_borrow', ['borrow_no'], unique=True)
    op.create_index(op.f('ix_mm_plm_doc_borrow_document_id'), 'mm_plm_doc_borrow', ['document_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_doc_borrow_id'), 'mm_plm_doc_borrow', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_doc_borrow_is_deleted'), 'mm_plm_doc_borrow', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_doc_borrow_status'), 'mm_plm_doc_borrow', ['status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_plm_doc_borrow_status'), table_name='mm_plm_doc_borrow')
    op.drop_index(op.f('ix_mm_plm_doc_borrow_is_deleted'), table_name='mm_plm_doc_borrow')
    op.drop_index(op.f('ix_mm_plm_doc_borrow_id'), table_name='mm_plm_doc_borrow')
    op.drop_index(op.f('ix_mm_plm_doc_borrow_document_id'), table_name='mm_plm_doc_borrow')
    op.drop_index(op.f('ix_mm_plm_doc_borrow_borrow_no'), table_name='mm_plm_doc_borrow')
    op.drop_table('mm_plm_doc_borrow')
