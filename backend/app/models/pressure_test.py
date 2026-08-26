from sqlalchemy import Column, String, Float, Integer, ForeignKey, Text, DateTime, JSON
from datetime import datetime
from app.models.base import BaseModel

class PressureTestRecord(BaseModel):
    __tablename__ = "pressure_test_records"

    sn_code = Column(String(50), index=True, nullable=False) # 被测工件/出厂试验机序列号 SN
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id"), nullable=True)
    test_type = Column(String(50), default="水压耐压/爆破试验") # 气密性试验, 水压耐压试验, 爆破极限试验
    target_pressure_mpa = Column(Float, nullable=False) # 目标保压压力 MPa
    hold_time_seconds = Column(Integer, default=300)     # 设定保压时长(秒)
    allow_drop_mpa = Column(Float, default=0.5)          # 允许最大降压值 MPa
    actual_max_pressure = Column(Float, nullable=False)  # 实际打压峰值 MPa
    actual_drop_mpa = Column(Float, default=0.0)         # 实际降压值 MPa
    result = Column(String(20), default="PASS")          # PASS, FAIL
    curve_data = Column(JSON, nullable=True)             # 采集的时间-压力曲线 [{time: 0, pressure: 0}, ...]
    operator_name = Column(String(50), nullable=False)
    inspector_name = Column(String(50), nullable=True)
    test_time = Column(DateTime, default=datetime.utcnow)
    cert_no = Column(String(50), unique=True, nullable=True) # 压力标定出厂检验合格证编号
    notes = Column(Text, nullable=True)
