from enum import IntEnum

from app.core.exceptions import AppException


class MESErrorCode(IntEnum):
    """MES 制造执行系统错误码分段 (4xxxx)"""
    WORK_CENTER_CODE_EXISTS = 40001     # 工作中心/工位编码已存在
    WORK_CENTER_NOT_FOUND = 40002       # 工作中心不存在或已停用
    KITTING_SHORTAGE_FORBIDDEN = 40003  # 物料/毛坯/图纸齐套性未满足，防呆阻断禁止派工下发
    WORK_ORDER_NOT_READY = 40004        # 生产工单状态不满足下发派工条件
    ROUTING_SNAPSHOT_MISSING = 40005    # 生产工单未绑定有效工艺路线，无法冻结 BOP 工艺快照
    TRAVELER_NOT_FOUND = 40006          # 电子工单流转卡不存在
    OPERATION_EXEC_NOT_FOUND = 40007    # 工序过站执行记录不存在
    OPERATION_NOT_STARTED = 40008       # 工序尚未开工打卡，禁止直接办理完工报工
    QUANTITY_OVERFLOW = 40009           # 报工完工数与报废数之和超过工序计划投产数
    PREVIOUS_OP_NOT_COMPLETED = 40010   # 前置工序尚未交验完工，禁止越级跳序加工
    ANDON_EVENT_NOT_FOUND = 40011       # 安灯异常呼叫记录不存在
    ANDON_ALREADY_RESPONDED = 40012     # 安灯事件已被接单响应，无需重复接单
    ANDON_ALREADY_RESOLVED = 40013      # 安灯事件已排除恢复，不可重复消警
    STATION_NOT_FOUND = 40014           # 未找到指定的工作中心或工位机
    EWI_DOC_NOT_FOUND = 40015           # 未找到当前工序关联的电子作业指导书或受控图纸


class MESBusinessError(AppException):
    """MES 业务逻辑异常基类"""
    def __init__(self, code: MESErrorCode, message: str, detail: any = None):
        super().__init__(code=code.value, msg=message, data=detail)
