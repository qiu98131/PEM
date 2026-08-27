"""initial_schema_v1

Revision ID: 11eb2cae03d8
Revises: 
Create Date: 2026-08-27 11:42:05.902851

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '11eb2cae03d8'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ### Baseline Initial Schema V1 ###
    pass
    op.add_column('mm_base_data_service', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_data_service', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.alter_column('mm_base_data_service', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_data_service',
        existing_comment='数据中心低代码 RESTful 数据服务接口表',
        schema=None
    )
    op.add_column('mm_base_data_source', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_data_source', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.alter_column('mm_base_data_source', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_data_source',
        existing_comment='数据中心多数据源连接配置表',
        schema=None
    )
    op.add_column('mm_base_data_type', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_data_type', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.alter_column('mm_base_data_type', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_data_type',
        existing_comment='数据中心基准数据类型映射表',
        schema=None
    )
    op.add_column('mm_base_dataset', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_dataset', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.alter_column('mm_base_dataset', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_dataset',
        existing_comment='数据中心 SQL 数据集与视图表',
        schema=None
    )
    op.alter_column('mm_base_organize', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_organize',
        existing_comment='组织架构与部门架构表',
        schema=None
    )
    op.alter_column('mm_base_permission', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_permission',
        existing_comment='菜单权限与操作按钮资源表',
        schema=None
    )
    op.alter_column('mm_base_position', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_position',
        existing_comment='岗位与职位字典表',
        schema=None
    )
    op.alter_column('mm_base_role', 'category',
               existing_type=sa.VARCHAR(length=50),
               comment='角色分类: 全局角色, 业务角色, 工位角色',
               existing_nullable=True,
               existing_server_default=sa.text("'全局角色'::character varying"))
    op.alter_column('mm_base_role', 'data_scope',
               existing_type=sa.VARCHAR(length=30),
               comment='数据权限范围: ALL(全部), DEPT_AND_CHILD(本部门及子部门), DEPT(本部门), SELF(仅本人), CUSTOM(自定义部门)',
               existing_nullable=True,
               existing_server_default=sa.text("'ALL'::character varying"))
    op.alter_column('mm_base_role', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_role',
        existing_comment='系统角色与数据范围表',
        schema=None
    )
    op.add_column('mm_base_role_dept', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_role_dept', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_role_dept', sa.Column('is_deleted', sa.Boolean(), nullable=False))
    op.alter_column('mm_base_role_dept', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.create_index(op.f('ix_mm_base_role_dept_is_deleted'), 'mm_base_role_dept', ['is_deleted'], unique=False)
    op.drop_table_comment(
        'mm_base_role_dept',
        existing_comment='角色自定义数据权限部门关联表',
        schema=None
    )
    op.alter_column('mm_base_role_permission', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.create_index(op.f('ix_mm_base_role_permission_is_deleted'), 'mm_base_role_permission', ['is_deleted'], unique=False)
    op.drop_table_comment(
        'mm_base_role_permission',
        existing_comment='角色与权限多对多关联表',
        schema=None
    )
    op.add_column('mm_base_standard_field', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_standard_field', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.alter_column('mm_base_standard_field', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_standard_field',
        existing_comment='数据中心基准标准字段规范表',
        schema=None
    )
    op.alter_column('mm_base_user_role', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.create_index(op.f('ix_mm_base_user_role_is_deleted'), 'mm_base_user_role', ['is_deleted'], unique=False)
    op.drop_constraint(op.f('mm_base_user_role_user_id_fkey'), 'mm_base_user_role', type_='foreignkey')
    op.create_foreign_key(None, 'mm_base_user_role', 'mm_base_user', ['user_id'], ['id'], ondelete='CASCADE')
    op.drop_table_comment(
        'mm_base_user_role',
        existing_comment='用户与角色多对多关联表',
        schema=None
    )
    op.add_column('mm_base_widget_mapping', sa.Column('created_by', sa.String(length=50), nullable=True))
    op.add_column('mm_base_widget_mapping', sa.Column('updated_by', sa.String(length=50), nullable=True))
    op.alter_column('mm_base_widget_mapping', 'id',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_table_comment(
        'mm_base_widget_mapping',
        existing_comment='数据中心控件映射规则表',
        schema=None
    )
    # ### end Alembic commands ###


def downgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table_comment(
        'mm_base_widget_mapping',
        '数据中心控件映射规则表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_widget_mapping', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_widget_mapping', 'updated_by')
    op.drop_column('mm_base_widget_mapping', 'created_by')
    op.create_table_comment(
        'mm_base_user_role',
        '用户与角色多对多关联表',
        existing_comment=None,
        schema=None
    )
    op.drop_constraint(None, 'mm_base_user_role', type_='foreignkey')
    op.create_foreign_key(op.f('mm_base_user_role_user_id_fkey'), 'mm_base_user_role', 'users', ['user_id'], ['id'], ondelete='CASCADE')
    op.drop_index(op.f('ix_mm_base_user_role_is_deleted'), table_name='mm_base_user_role')
    op.alter_column('mm_base_user_role', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.create_table_comment(
        'mm_base_standard_field',
        '数据中心基准标准字段规范表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_standard_field', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_standard_field', 'updated_by')
    op.drop_column('mm_base_standard_field', 'created_by')
    op.create_table_comment(
        'mm_base_role_permission',
        '角色与权限多对多关联表',
        existing_comment=None,
        schema=None
    )
    op.drop_index(op.f('ix_mm_base_role_permission_is_deleted'), table_name='mm_base_role_permission')
    op.alter_column('mm_base_role_permission', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.create_table_comment(
        'mm_base_role_dept',
        '角色自定义数据权限部门关联表',
        existing_comment=None,
        schema=None
    )
    op.drop_index(op.f('ix_mm_base_role_dept_is_deleted'), table_name='mm_base_role_dept')
    op.alter_column('mm_base_role_dept', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_role_dept', 'is_deleted')
    op.drop_column('mm_base_role_dept', 'updated_by')
    op.drop_column('mm_base_role_dept', 'created_by')
    op.create_table_comment(
        'mm_base_role',
        '系统角色与数据范围表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_role', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.alter_column('mm_base_role', 'data_scope',
               existing_type=sa.VARCHAR(length=30),
               comment=None,
               existing_comment='数据权限范围: ALL(全部), DEPT_AND_CHILD(本部门及子部门), DEPT(本部门), SELF(仅本人), CUSTOM(自定义部门)',
               existing_nullable=True,
               existing_server_default=sa.text("'ALL'::character varying"))
    op.alter_column('mm_base_role', 'category',
               existing_type=sa.VARCHAR(length=50),
               comment=None,
               existing_comment='角色分类: 全局角色, 业务角色, 工位角色',
               existing_nullable=True,
               existing_server_default=sa.text("'全局角色'::character varying"))
    op.create_table_comment(
        'mm_base_position',
        '岗位与职位字典表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_position', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.create_table_comment(
        'mm_base_permission',
        '菜单权限与操作按钮资源表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_permission', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.create_table_comment(
        'mm_base_organize',
        '组织架构与部门架构表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_organize', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.create_table_comment(
        'mm_base_dataset',
        '数据中心 SQL 数据集与视图表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_dataset', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_dataset', 'updated_by')
    op.drop_column('mm_base_dataset', 'created_by')
    op.create_table_comment(
        'mm_base_data_type',
        '数据中心基准数据类型映射表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_data_type', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_data_type', 'updated_by')
    op.drop_column('mm_base_data_type', 'created_by')
    op.create_table_comment(
        'mm_base_data_source',
        '数据中心多数据源连接配置表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_data_source', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_data_source', 'updated_by')
    op.drop_column('mm_base_data_source', 'created_by')
    op.create_table_comment(
        'mm_base_data_service',
        '数据中心低代码 RESTful 数据服务接口表',
        existing_comment=None,
        schema=None
    )
    op.alter_column('mm_base_data_service', 'id',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=False,
               autoincrement=True)
    op.drop_column('mm_base_data_service', 'updated_by')
    op.drop_column('mm_base_data_service', 'created_by')
    op.create_table('bom_items',
    sa.Column('bom_id', sa.INTEGER(), autoincrement=False, nullable=False),
    sa.Column('child_material_id', sa.INTEGER(), autoincrement=False, nullable=False),
    sa.Column('quantity', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=False),
    sa.Column('position_no', sa.VARCHAR(length=50), autoincrement=False, nullable=True),
    sa.Column('process_notes', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False),
    sa.ForeignKeyConstraint(['bom_id'], ['bom_headers.id'], name=op.f('bom_items_bom_id_fkey')),
    sa.ForeignKeyConstraint(['child_material_id'], ['materials.id'], name=op.f('bom_items_child_material_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('bom_items_pkey')),
    comment='PLM BOM 结构明细子项表'
    )
    op.create_index(op.f('ix_bom_items_id'), 'bom_items', ['id'], unique=False)
    op.create_table('bom_headers',
    sa.Column('bom_code', sa.VARCHAR(length=50), autoincrement=False, nullable=False),
    sa.Column('material_id', sa.INTEGER(), autoincrement=False, nullable=False),
    sa.Column('version', sa.VARCHAR(length=20), autoincrement=False, nullable=True),
    sa.Column('status', sa.VARCHAR(length=20), autoincrement=False, nullable=True),
    sa.Column('notes', sa.TEXT(), autoincrement=False, nullable=True),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False),
    sa.ForeignKeyConstraint(['material_id'], ['materials.id'], name=op.f('bom_headers_material_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('bom_headers_pkey')),
    comment='PLM 多级 BOM 单据主表'
    )
    op.create_index(op.f('ix_bom_headers_id'), 'bom_headers', ['id'], unique=False)
    op.create_index(op.f('ix_bom_headers_bom_code'), 'bom_headers', ['bom_code'], unique=True)
    op.create_table('work_orders',
    sa.Column('order_no', sa.VARCHAR(length=50), autoincrement=False, nullable=False, comment='生产工单编号 (如 WO-2026-001)'),
    sa.Column('project_id', sa.INTEGER(), autoincrement=False, nullable=True, comment='关联所属项目ID'),
    sa.Column('material_id', sa.INTEGER(), autoincrement=False, nullable=False, comment='生产目标主物料ID'),
    sa.Column('plan_qty', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='计划生产任务数量'),
    sa.Column('completed_qty', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='实际累计报工完成数量'),
    sa.Column('scrap_qty', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='生产报废不合格数量'),
    sa.Column('current_step', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='当前生产工艺工序'),
    sa.Column('status', sa.VARCHAR(length=30), autoincrement=False, nullable=True, comment='工单状态: PENDING待排产 IN_PROGRESS生产中 COMPLETED已完工 CANCELLED已取消'),
    sa.Column('priority', sa.VARCHAR(length=20), autoincrement=False, nullable=True, comment='生产优先级: NORMAL正常 HIGH高 URGENT紧急'),
    sa.Column('start_time', postgresql.TIMESTAMP(), autoincrement=False, nullable=True, comment='计划开工时间'),
    sa.Column('due_time', postgresql.TIMESTAMP(), autoincrement=False, nullable=True, comment='要求完工交付时间'),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False, comment='工单主键ID'),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='创建时间'),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='更新时间'),
    sa.ForeignKeyConstraint(['material_id'], ['materials.id'], name=op.f('work_orders_material_id_fkey')),
    sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('work_orders_project_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('work_orders_pkey')),
    comment='MES 车间生产排产工单表'
    )
    op.create_index(op.f('ix_work_orders_order_no'), 'work_orders', ['order_no'], unique=True)
    op.create_index(op.f('ix_work_orders_id'), 'work_orders', ['id'], unique=False)
    op.create_table('pressure_test_records',
    sa.Column('sn_code', sa.VARCHAR(length=50), autoincrement=False, nullable=False, comment='被测工件/出厂试验机序列号 SN'),
    sa.Column('project_id', sa.INTEGER(), autoincrement=False, nullable=True, comment='关联项目ID'),
    sa.Column('work_order_id', sa.INTEGER(), autoincrement=False, nullable=True, comment='关联生产工单ID'),
    sa.Column('test_type', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='试验类型: 气密性试验/水压耐压试验/爆破极限试验'),
    sa.Column('target_pressure_mpa', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=False, comment='目标设定保压压力 (MPa)'),
    sa.Column('hold_time_seconds', sa.INTEGER(), autoincrement=False, nullable=True, comment='设定稳压保压时长 (秒)'),
    sa.Column('allow_drop_mpa', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='允许最大压降值 (MPa)'),
    sa.Column('actual_max_pressure', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=False, comment='实际打压峰值压力 (MPa)'),
    sa.Column('actual_drop_mpa', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='实际稳压降压值 (MPa)'),
    sa.Column('result', sa.VARCHAR(length=20), autoincrement=False, nullable=True, comment='判定结果: PASS合格 FAIL不合格'),
    sa.Column('curve_data', postgresql.JSON(astext_type=sa.Text()), autoincrement=False, nullable=True, comment='PLC 高频时间-压力采样点曲线 JSONB'),
    sa.Column('operator_name', sa.VARCHAR(length=50), autoincrement=False, nullable=False, comment='打压操作工姓名'),
    sa.Column('inspector_name', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='质检复核员姓名'),
    sa.Column('test_time', postgresql.TIMESTAMP(), autoincrement=False, nullable=True, comment='打压试验执行时间'),
    sa.Column('cert_no', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='出厂压力检验合格证证书编号'),
    sa.Column('notes', sa.TEXT(), autoincrement=False, nullable=True, comment='试验过程异常与备注'),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False, comment='测试记录主键ID'),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='创建时间'),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='更新时间'),
    sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('pressure_test_records_project_id_fkey')),
    sa.ForeignKeyConstraint(['work_order_id'], ['work_orders.id'], name=op.f('pressure_test_records_work_order_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('pressure_test_records_pkey')),
    sa.UniqueConstraint('cert_no', name=op.f('pressure_test_records_cert_no_key'), postgresql_include=[], postgresql_nulls_not_distinct=False),
    comment='MES PLC 压力检测与保压测试主记录表'
    )
    op.create_index(op.f('ix_pressure_test_records_sn_code'), 'pressure_test_records', ['sn_code'], unique=False)
    op.create_index(op.f('ix_pressure_test_records_id'), 'pressure_test_records', ['id'], unique=False)
    op.create_table('projects',
    sa.Column('project_no', sa.VARCHAR(length=50), autoincrement=False, nullable=False, comment='项目编号'),
    sa.Column('name', sa.VARCHAR(length=100), autoincrement=False, nullable=False, comment='项目/订单名称'),
    sa.Column('customer', sa.VARCHAR(length=100), autoincrement=False, nullable=False),
    sa.Column('delivery_date', sa.DATE(), autoincrement=False, nullable=True, comment='承诺交货日期'),
    sa.Column('status', sa.VARCHAR(length=30), autoincrement=False, nullable=True, comment='项目状态: 立项/设计中/加工制造/试验验收/已交付'),
    sa.Column('total_amount', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('target_material_id', sa.INTEGER(), autoincrement=False, nullable=True),
    sa.Column('bom_id', sa.INTEGER(), autoincrement=False, nullable=True),
    sa.Column('manager_name', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='项目负责人/工程师'),
    sa.Column('notes', sa.TEXT(), autoincrement=False, nullable=True, comment='项目履约备注'),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False, comment='项目主键ID'),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='创建时间'),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='更新时间'),
    sa.ForeignKeyConstraint(['bom_id'], ['bom_headers.id'], name=op.f('projects_bom_id_fkey')),
    sa.ForeignKeyConstraint(['target_material_id'], ['materials.id'], name=op.f('projects_target_material_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('projects_pkey')),
    comment='ERP 项目立项与销售订单主表'
    )
    op.create_index(op.f('ix_projects_project_no'), 'projects', ['project_no'], unique=True)
    op.create_index(op.f('ix_projects_id'), 'projects', ['id'], unique=False)
    op.create_table('users',
    sa.Column('username', sa.VARCHAR(length=50), autoincrement=False, nullable=False, comment='工号/系统登录名'),
    sa.Column('name', sa.VARCHAR(length=50), autoincrement=False, nullable=False, comment='真实姓名'),
    sa.Column('dingtalk_userid', sa.VARCHAR(length=100), autoincrement=False, nullable=True, comment='钉钉用户ID (UserID)'),
    sa.Column('avatar', sa.VARCHAR(length=255), autoincrement=False, nullable=True, comment='头像URL'),
    sa.Column('mobile', sa.VARCHAR(length=20), autoincrement=False, nullable=True, comment='手机号码'),
    sa.Column('department', sa.VARCHAR(length=100), autoincrement=False, nullable=True, comment='所属部门名称'),
    sa.Column('role', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='系统主角色编码'),
    sa.Column('hashed_password', sa.VARCHAR(length=255), autoincrement=False, nullable=True, comment='密码哈希'),
    sa.Column('is_active', sa.BOOLEAN(), autoincrement=False, nullable=True, comment='账号启用状态: true启用 false停用'),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False, comment='员工主键ID'),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='创建时间'),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='更新时间'),
    sa.Column('organize_id', sa.INTEGER(), autoincrement=False, nullable=True, comment='所属组织部门ID'),
    sa.Column('position_id', sa.INTEGER(), autoincrement=False, nullable=True, comment='所属岗位ID'),
    sa.Column('dingtalk_unionid', sa.VARCHAR(length=100), autoincrement=False, nullable=True, comment='钉钉唯一标识 (UnionID)'),
    sa.Column('email', sa.VARCHAR(length=100), autoincrement=False, nullable=True, comment='电子邮箱'),
    sa.Column('gender', sa.INTEGER(), server_default=sa.text('1'), autoincrement=False, nullable=True, comment='性别: 1男 2女'),
    sa.Column('is_deleted', sa.BOOLEAN(), server_default=sa.text('false'), autoincrement=False, nullable=True, comment='软删除标记'),
    sa.Column('notes', sa.TEXT(), autoincrement=False, nullable=True, comment='备注说明'),
    sa.ForeignKeyConstraint(['organize_id'], ['mm_base_organize.id'], name=op.f('users_organize_id_fkey'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['position_id'], ['mm_base_position.id'], name=op.f('users_position_id_fkey'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('users_pkey')),
    comment='系统员工与用户档案表'
    )
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.create_index(op.f('ix_users_dingtalk_userid'), 'users', ['dingtalk_userid'], unique=True)
    op.create_table('materials',
    sa.Column('code', sa.VARCHAR(length=50), autoincrement=False, nullable=False),
    sa.Column('name', sa.VARCHAR(length=100), autoincrement=False, nullable=False, comment='物料名称'),
    sa.Column('spec', sa.VARCHAR(length=100), autoincrement=False, nullable=True),
    sa.Column('category', sa.VARCHAR(length=50), autoincrement=False, nullable=True),
    sa.Column('unit', sa.VARCHAR(length=20), autoincrement=False, nullable=True, comment='计量单位: 个/件/套/kg/m'),
    sa.Column('material_type', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='物料属性: 自制件/外协件/标准件/外购件/原料'),
    sa.Column('pressure_rating', sa.VARCHAR(length=50), autoincrement=False, nullable=True),
    sa.Column('drawing_no', sa.VARCHAR(length=50), autoincrement=False, nullable=True, comment='设计图纸图号'),
    sa.Column('drawing_url', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('stock_qty', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('safety_stock', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='安全库存下限'),
    sa.Column('cost_price', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True, comment='标准核算采购单价'),
    sa.Column('notes', sa.TEXT(), autoincrement=False, nullable=True, comment='工程备注与技术要求'),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False, comment='物料主键ID'),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='创建时间'),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False, comment='更新时间'),
    sa.PrimaryKeyConstraint('id', name=op.f('materials_pkey')),
    comment='PLM 主物料与零部件图号字典表'
    )
    op.create_index(op.f('ix_materials_name'), 'materials', ['name'], unique=False)
    op.create_index(op.f('ix_materials_id'), 'materials', ['id'], unique=False)
    op.create_index(op.f('ix_materials_code'), 'materials', ['code'], unique=True)
    op.create_table('work_reports',
    sa.Column('work_order_id', sa.INTEGER(), autoincrement=False, nullable=False),
    sa.Column('step_name', sa.VARCHAR(length=50), autoincrement=False, nullable=False),
    sa.Column('worker_id', sa.VARCHAR(length=50), autoincrement=False, nullable=True),
    sa.Column('worker_name', sa.VARCHAR(length=50), autoincrement=False, nullable=False),
    sa.Column('report_qty', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('scrap_qty', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('hours_spent', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True),
    sa.Column('notes', sa.TEXT(), autoincrement=False, nullable=True),
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(), autoincrement=False, nullable=False),
    sa.ForeignKeyConstraint(['work_order_id'], ['work_orders.id'], name=op.f('work_reports_work_order_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('work_reports_pkey')),
    comment='MES 车间扫码报工记录明细表'
    )
    op.create_index(op.f('ix_work_reports_id'), 'work_reports', ['id'], unique=False)
    # ### end Alembic commands ###
