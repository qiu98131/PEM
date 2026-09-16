import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import MESException
from app.core.response import success_response
from app.models.pressure_test import PressureTestRecord
from app.models.user import User
from app.schemas.pressure_test import PressureTestCreate, PressureTestOut

router = APIRouter(prefix="/pressure-tests", tags=["打压测试与PLC数据(MES)"])

@router.get("", summary="获取打压测试记录列表")
def list_tests(
    sn_code: Optional[str] = None,
    job_no: Optional[str] = None,
    result: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:pressure:view"))
):
    q = db.query(PressureTestRecord).filter(PressureTestRecord.is_deleted == False)
    if sn_code:
        q = q.filter(PressureTestRecord.sn_code.ilike(f"%{sn_code.strip()}%"))
    if job_no:
        q = q.filter(PressureTestRecord.job_no.ilike(f"%{job_no.strip()}%"))
    if result:
        q = q.filter(PressureTestRecord.result == result)

    total = q.count()
    items = q.order_by(PressureTestRecord.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [PressureTestOut.model_validate(item).model_dump() for item in items],
        "total": total,
        "page": page,
        "size": size
    })

@router.post("", summary="录入打压测试数据与曲线")
def record_pressure_test(
    item: PressureTestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:pressure:create"))
):
    """录入或由PLC/组态自动上传打压测试数据与曲线"""
    # 自动生成出厂压力标定证书编号 (若关联作业号则体现作业号前缀)
    if item.job_no:
        cert_no = f"CERT-{item.job_no}-{datetime.datetime.now().strftime('%Y%m%d')}-{item.sn_code[-4:]}"
    else:
        cert_no = f"CALIB-{datetime.datetime.now().strftime('%Y%m%d')}-{item.sn_code[-4:]}"

    # 自动校验是否合格 (实际降压不超过允许降压值，且达到目标压力)
    is_pass = (item.actual_max_pressure >= item.target_pressure_mpa * 0.99) and (item.actual_drop_mpa <= item.allow_drop_mpa)
    result = "PASS" if is_pass else "FAIL"

    dump_data = item.model_dump(exclude={"result"})
    if not dump_data.get("operator_id"):
        dump_data["operator_id"] = current_user.id
    if not dump_data.get("operator_name"):
        dump_data["operator_name"] = current_user.name
    if not dump_data.get("dingtalk_userid"):
        dump_data["dingtalk_userid"] = current_user.dingtalk_userid

    obj = PressureTestRecord(
        **dump_data,
        result=result,
        cert_no=cert_no,
        created_by=current_user.name
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return success_response(data=PressureTestOut.model_validate(obj).model_dump(), msg="打压测试记录已保存")

@router.get("/{test_id}/certificate", summary="获取出厂压力检测合格报告数据")
def get_test_certificate(
    test_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:pressure:view"))
):
    record = db.query(PressureTestRecord).filter(
        PressureTestRecord.id == test_id,
        PressureTestRecord.is_deleted == False
    ).first()
    if not record:
        raise MESException(40003, "指定的打压测试记录不存在或已被删除")

    cert_data = {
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
        "test_time": record.test_time.strftime("%Y-%m-%d %H:%M:%S") if record.test_time else "",
        "curve": record.curve_data or []
    }
    return success_response(data=cert_data)

@router.delete("/{test_id}", summary="软删除打压测试记录")
def delete_test_record(
    test_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:pressure:delete"))
):
    record = db.query(PressureTestRecord).filter(
        PressureTestRecord.id == test_id,
        PressureTestRecord.is_deleted == False
    ).first()
    if not record:
        raise MESException(40003, "指定的打压测试记录不存在或已被删除")
    record.is_deleted = True
    record.updated_by = current_user.name
    record.updated_at = datetime.datetime.utcnow()
    db.commit()
    return success_response(data={"deleted_id": test_id}, msg="打压记录已成功软删除")
