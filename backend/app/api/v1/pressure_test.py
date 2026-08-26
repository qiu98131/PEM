from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import datetime
from app.core.database import get_db
from app.models.pressure_test import PressureTestRecord
from app.schemas.pressure_test import PressureTestCreate, PressureTestOut

router = APIRouter(prefix="/pressure-tests", tags=["打压测试与PLC数据"])

@router.get("/", response_model=List[PressureTestOut])
def list_tests(sn_code: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(PressureTestRecord)
    if sn_code:
        q = q.filter(PressureTestRecord.sn_code == sn_code)
    return q.order_by(PressureTestRecord.test_time.desc()).all()

@router.post("/", response_model=PressureTestOut)
def record_pressure_test(item: PressureTestCreate, db: Session = Depends(get_db)):
    """录入或由PLC/组态自动上传打压测试数据与曲线"""
    # 自动生成出厂压力标定证书编号
    cert_no = f"CALIB-{datetime.datetime.now().strftime('%Y%m%d')}-{item.sn_code[-4:]}"
    
    # 自动校验是否合格 (实际降压不超过允许降压值，且达到目标压力)
    is_pass = (item.actual_max_pressure >= item.target_pressure_mpa * 0.99) and (item.actual_drop_mpa <= item.allow_drop_mpa)
    result = "PASS" if is_pass else "FAIL"

    obj = PressureTestRecord(
        **item.model_dump(exclude={"result"}),
        result=result,
        cert_no=cert_no
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@router.get("/{test_id}/certificate")
def get_test_certificate(test_id: int, db: Session = Depends(get_db)):
    """获取出厂压力检测合格报告数据"""
    record = db.query(PressureTestRecord).filter(PressureTestRecord.id == test_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="测试记录不存在")
    return {
        "cert_no": record.cert_no,
        "sn_code": record.sn_code,
        "test_type": record.test_type,
        "target_pressure_mpa": record.target_pressure_mpa,
        "actual_max_pressure": record.actual_max_pressure,
        "hold_time_seconds": record.hold_time_seconds,
        "actual_drop_mpa": record.actual_drop_mpa,
        "result": record.result,
        "operator": record.operator_name,
        "inspector": record.inspector_name or "自动化校验系统",
        "test_time": record.test_time.strftime("%Y-%m-%d %H:%M:%S"),
        "curve": record.curve_data or []
    }
