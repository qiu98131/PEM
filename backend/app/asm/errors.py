from enum import IntEnum
from typing import Any

from app.core.exceptions import ASMException


class ASMErrorCode(IntEnum):
    """ASM 售后服务与远程运维错误码分段 (5xxxx)"""

    COMMON_ERROR = 50000
    ASSET_NOT_FOUND = 50001                     # 出厂设备售后档案不存在
    ASSET_ALREADY_CREATED_FROM_SHIPPING = 50002 # 该发货单已关联建档出厂设备
    SHIPPING_NOT_FOUND = 50003                  # 包装发货单不存在或尚未确认发货
    SAT_NOT_FOUND = 50010                       # 现场安调与终验收单不存在
    SAT_ALREADY_PASSED = 50011                  # 该设备现场终验收已通过并锁定质保
    SAT_INVALID_STATUS = 50012                  # 当前终验收单状态不允许此操作
    TICKET_NOT_FOUND = 50020                    # 售后报修工单不存在
    TICKET_INVALID_TRANSITION = 50021           # 工单状态流转不合法
    TICKET_APPROVER_NOT_FOUND = 50022           # 指定的售后服务人员或审批人不存在
    REMOTE_AUTH_FAILED = 50060                  # 设备端一机一密 HMAC 签名校验失败
    REMOTE_TIMESTAMP_EXPIRED = 50061            # 设备请求时间戳超时或格式非法（防重放拦截）
    REMOTE_SAFETY_INTERLOCK_BLOCKED = 50062     # 命中超高压远程运维安全红线：禁止远程控制指令
    REMOTE_DISABLED = 50063                     # 该设备未启用远程运维或凭证已吊销
    REMOTE_OFFLINE_PACKAGE_INVALID = 50064      # 离线诊断包格式、清单或 SHA-256 校验失败


class ASMBusinessError(ASMException):
    """ASM 业务逻辑异常基类"""

    def __init__(self, code: ASMErrorCode, msg: str, data: Any = None):
        super().__init__(code=code.value, msg=msg, data=data)
