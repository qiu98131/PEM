import enum
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class AndonEventType(str, enum.Enum):
    """安灯异常类型"""
    MATERIAL = "MATERIAL"      # 缺料 (原材料/辅料/标准件缺失)
    EQUIPMENT = "EQUIPMENT"    # 设备故障 (机床报警/刀具损坏/夹具异常)
    QUALITY = "QUALITY"        # 质量疑问 (首件超差/毛坯裂纹/装配干涉)
    TECHNICAL = "TECHNICAL"    # 工艺图纸疑问 (图纸不清/工步不详/BOP快照疑问)
    SAFETY = "SAFETY"          # 安全风险 (防护失效/油气泄漏/行车异常)


class AndonSeverity(str, enum.Enum):
    """安灯严重等级"""
    NORMAL = "NORMAL"          # 普通异常 (不影响当前节拍)
    URGENT = "URGENT"          # 紧急异常 (工序即将受阻)
    CRITICAL = "CRITICAL"      # 严重停线 (当前机台或全线停产)


class AndonStatus(str, enum.Enum):
    """安灯事件生命周期状态"""
    TRIGGERED = "TRIGGERED"    # 已呼叫，声光报警中，等待责任人响应
    RESPONDED = "RESPONDED"    # 责任人已接单到场排查处置
    RESOLVED = "RESOLVED"      # 故障已排除，机台恢复运行，待工人/班组长确认
    CLOSED = "CLOSED"          # 验证通过，已闭环归档


class AndonEvent(BaseModel):
    """
    MES 车间现场安灯（Andon）异常呼叫与多级响应记录表
    对标西门子 Opcenter 现场异常响应与停线升级管理标准。
    支持与工位机、电子流转卡、执行工序强关联，闭环追踪响应时长与停机工时。
    """
    __tablename__ = "mm_mes_andon_event"

    event_no = Column(String(50), unique=True, index=True, nullable=False, comment="安灯呼叫单号 (如 AND-20260918-0001)")
    work_center_id = Column(BigInteger, ForeignKey("mm_mes_work_center.id"), nullable=False, index=True, comment="发生工位/工作中心ID")
    traveler_id = Column(BigInteger, ForeignKey("mm_mes_traveler.id"), nullable=True, index=True, comment="当前加工流转卡ID (可空)")
    operation_execution_id = Column(BigInteger, ForeignKey("mm_mes_operation_execution.id"), nullable=True, index=True, comment="当前执行工序行ID (可空)")

    event_type = Column(String(30), default=AndonEventType.EQUIPMENT.value, nullable=False, index=True, comment="异常类别: MATERIAL, EQUIPMENT, QUALITY, TECHNICAL, SAFETY")
    severity = Column(String(20), default=AndonSeverity.URGENT.value, nullable=False, comment="紧急程度: NORMAL, URGENT, CRITICAL")
    title = Column(String(100), nullable=False, comment="异常简述标题 (如 CNC-01 主轴油压低报警停机)")
    description = Column(Text, nullable=True, comment="异常详细描述与工单工艺上下文")

    status = Column(String(20), default=AndonStatus.TRIGGERED.value, nullable=False, index=True, comment="状态: TRIGGERED, RESPONDED, RESOLVED, CLOSED")

    # 上报信息
    reporter_id = Column(BigInteger, ForeignKey("mm_base_user.id"), nullable=True, comment="呼叫发起人用户ID")
    reporter_name = Column(String(50), nullable=False, comment="呼叫发起人姓名/工号")

    # 响应接单信息
    responder_id = Column(BigInteger, ForeignKey("mm_base_user.id"), nullable=True, comment="响应处理责任人ID")
    responder_name = Column(String(50), nullable=True, comment="响应责任人姓名")
    response_time = Column(DateTime, nullable=True, comment="接单响应时间戳")

    # 排除解决信息
    resolved_by_id = Column(BigInteger, ForeignKey("mm_base_user.id"), nullable=True, comment="排除解决人ID")
    resolved_by_name = Column(String(50), nullable=True, comment="排除解决人姓名")
    resolve_time = Column(DateTime, nullable=True, comment="故障排除消警时间戳")
    solution = Column(Text, nullable=True, comment="根因分析与纠正预防处理措施")
    downtime_minutes = Column(Float, default=0.0, nullable=False, comment="累计停机影响时长 (分钟)")

    # 超时升级阶梯 (1: 班组长, 2: 车间主任与技术质量部, 3: 生产副总)
    escalation_level = Column(Integer, default=1, nullable=False, comment="当前升级梯级: 1(15分班组长), 2(30分主任), 3(60分副总)")
    last_escalated_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="最近一次升级或呼叫时间戳")

    # 钉钉官方待办与工作通知协同
    dingtalk_task_id = Column(String(100), nullable=True, index=True, comment="绑定的钉钉官方待办任务ID")
    dingtalk_record_id = Column(String(100), nullable=True, comment="钉钉工作通知推送消息ID")

    # 关系映射
    work_center = relationship("WorkCenter", foreign_keys=[work_center_id])
    traveler = relationship("Traveler", foreign_keys=[traveler_id])
    operation_execution = relationship("OperationExecution", foreign_keys=[operation_execution_id])
    reporter = relationship("User", foreign_keys=[reporter_id])
    responder = relationship("User", foreign_keys=[responder_id])
