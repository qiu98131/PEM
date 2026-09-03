"""fix_norm_code_and_add_typical_bom_type

Revision ID: e7f8a9b0c1d2
Revises: 9f022e6b0c1f
Create Date: 2026-09-03 14:35:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = 'e7f8a9b0c1d2'
down_revision: Union[str, None] = '9f022e6b0c1f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 更新 mm_plm_bom_header.bom_type 注释支持 TYPICAL 典型结构 BOM
    op.alter_column(
        'mm_plm_bom_header',
        'bom_type',
        existing_type=sa.String(length=20),
        comment='BOM类型: EBOM(工程), MBOM(制造), PBOM(工艺), TYPICAL(典型结构)'
    )

    # 2. 全量清洗存量物料规范化编码 norm_code，全面对齐 Python 版规范化口径
    conn = op.get_bind()
    conn.execute(sa.text('''
        UPDATE mm_plm_item
        SET norm_code = UPPER(
            REPLACE(
                REPLACE(
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                REPLACE(TRIM(code), '/', '-'),
                                '×', 'X'
                            ),
                            '✕', 'X'
                        ),
                        '－', '-'
                    ),
                    '．', '.'
                ),
                ' ', ''
            )
        );
    '''))


def downgrade() -> None:
    op.alter_column(
        'mm_plm_bom_header',
        'bom_type',
        existing_type=sa.String(length=20),
        comment='BOM类型: EBOM(工程), MBOM(制造), PBOM(工艺)'
    )
