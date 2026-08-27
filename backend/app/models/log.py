from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Text

from app.models.base import BaseModel


class OperationLog(BaseModel):
    """系统业务操作日志表"""
    __tablename__ = "mm_base_operation_log"

    module = Column(String(50), nullable=False, index=True, comment="业务模块名称: 基础平台, PLM研发, ERP计划, MES车间, 数据中心")
    business_type = Column(String(50), default="OTHER", index=True, nullable=False, comment="操作类型: INSERT, UPDATE, DELETE, EXPORT, IMPORT, SYNC, AUTH, OTHER")
    title = Column(String(200), nullable=False, comment="操作描述/动作标题")
    method = Column(String(20), nullable=False, comment="请求方式: GET, POST, PUT, DELETE")
    request_url = Column(String(500), nullable=False, comment="请求路径")
    operator_id = Column(BigInteger, nullable=True, index=True, comment="操作人ID")
    operator_name = Column(String(100), nullable=True, index=True, comment="操作人真实姓名")
    operator_dept = Column(String(100), nullable=True, comment="操作人所属部门")
    oper_ip = Column(String(100), nullable=True, comment="操作IP地址")
    oper_location = Column(String(100), nullable=True, comment="操作地点/终端环境")
    oper_param = Column(Text, nullable=True, comment="请求参数(脱敏后的JSON文本)")
    json_result = Column(Text, nullable=True, comment="响应结果摘要(脱敏后的JSON文本)")
    status = Column(Integer, default=1, index=True, nullable=False, comment="操作状态: 1成功 0失败")
    error_msg = Column(Text, nullable=True, comment="异常详细信息")
    cost_time = Column(BigInteger, default=0, nullable=False, comment="执行耗时(毫秒)")
    oper_time = Column(DateTime, default=datetime.now, index=True, nullable=False, comment="操作时间")


class LoginLog(BaseModel):
    """系统用户登录与免登审计日志表"""
    __tablename__ = "mm_base_login_log"

    username = Column(String(100), nullable=False, index=True, comment="登录账号/工号")
    user_name = Column(String(100), nullable=True, index=True, comment="用户姓名")
    login_type = Column(String(50), default="PASSWORD", nullable=False, comment="登录方式: PASSWORD, DINGTALK_JSAPI, DINGTALK_QR")
    ip_address = Column(String(100), nullable=True, comment="登录IP地址")
    login_location = Column(String(100), nullable=True, comment="登录地点")
    browser = Column(String(100), nullable=True, comment="浏览器/客户端标识")
    os = Column(String(100), nullable=True, comment="操作系统")
    status = Column(Integer, default=1, index=True, nullable=False, comment="登录状态: 1成功 0失败")
    msg = Column(String(255), nullable=True, comment="提示信息")
    login_time = Column(DateTime, default=datetime.now, index=True, nullable=False, comment="登录时间")
