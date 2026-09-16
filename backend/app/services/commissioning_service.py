import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.commissioning import CommissioningRecord
from app.models.project import Project
from app.models.user import User
from app.models.work_order import WorkOrder
from app.schemas.commissioning import (
    CommissioningCreate,
    CommissioningElecSign,
    CommissioningMechSign,
    CommissioningUpdate,
)
from app.services.dingtalk_service import dingtalk_service

logger = logging.getLogger(__name__)


class CommissioningService:
    """MES 机械与自动化协同联机调试服务"""

    DEFAULT_TEST_ITEMS = [
        {
            "item_name": "电机相序与正反转试验",
            "category": "ELECTRICAL",
            "standard": "符合旋转指示箭头，无反转抖动，相间绝缘电阻>100MΩ",
            "actual": "实测正转正常，绝缘电阻500MΩ",
            "result": "PASS",
            "notes": "电气安全符合企业GB规范",
        },
        {
            "item_name": "PLC与触控屏(HMI)通讯链路",
            "category": "ELECTRICAL",
            "standard": "工业以太网心跳实时无丢包，参量刷新延迟<50ms",
            "actual": "通讯握手正常，画面参数实时刷新",
            "result": "PASS",
            "notes": "自动化控制系统通讯稳定",
        },
        {
            "item_name": "变频器无极调速与加减速响应",
            "category": "ELECTRICAL",
            "standard": "0~50Hz线性升降速平稳，电流平顺无冲击，故障保护自锁灵敏",
            "actual": "加减速曲线平滑，过载保护动作正常",
            "result": "PASS",
            "notes": "调速机构参数校正完毕",
        },
        {
            "item_name": "高压柱塞泵机械装配同轴度与温升",
            "category": "MECHANICAL",
            "standard": "对中联轴器径向跳动<0.05mm，主轴轴承连续空载运转温升<35℃",
            "actual": "径向跳动0.028mm，空载运行40分钟轴承温升24℃",
            "result": "PASS",
            "notes": "机械装配精密对中合格",
        },
        {
            "item_name": "低压通水排气与安全急停连锁",
            "category": "SAFETY",
            "standard": "系统充水排气通畅无微渗，拍下急停按钮主回路与气控阀即刻断开",
            "actual": "低压循环通畅，按下急停实现毫秒级动力切断与安全泄压",
            "result": "PASS",
            "notes": "现场安全防护双重闭环",
        },
    ]

    @staticmethod
    def get_next_comm_no(db: Session, job_no: str) -> str:
        job_no = job_no.strip().upper()
        count = (
            db.query(func.count(CommissioningRecord.id))
            .filter(
                CommissioningRecord.job_no == job_no,
                CommissioningRecord.is_deleted == False,
            )
            .scalar()
            or 0
        )
        return f"COMM-{job_no}-{count + 1:02d}"

    @classmethod
    def create_commissioning(
        cls, db: Session, payload: CommissioningCreate, current_user: User
    ) -> CommissioningRecord:
        job_no = payload.job_no.strip().upper()
        project = (
            db.query(Project)
            .filter(Project.job_no == job_no, Project.is_deleted == False)
            .first()
        )

        work_order = None
        if payload.work_order_id:
            work_order = (
                db.query(WorkOrder)
                .filter(
                    WorkOrder.id == payload.work_order_id,
                    WorkOrder.is_deleted == False,
                )
                .first()
            )

        comm_no = cls.get_next_comm_no(db, job_no)

        # 测试项初始化
        test_items_data = []
        if payload.test_items and len(payload.test_items) > 0:
            test_items_data = [item.model_dump() for item in payload.test_items]
        else:
            test_items_data = cls.DEFAULT_TEST_ITEMS

        record = CommissioningRecord(
            comm_no=comm_no,
            job_no=job_no,
            project_id=project.id if project else payload.project_id,
            work_order_id=work_order.id if work_order else payload.work_order_id,
            title=payload.title,
            test_items=test_items_data,
            mech_engineer_id=payload.mech_engineer_id or current_user.id,
            mech_engineer_name=payload.mech_engineer_name or current_user.name,
            elec_engineer_id=payload.elec_engineer_id,
            elec_engineer_name=payload.elec_engineer_name,
            notes=payload.notes,
            status="IN_PROGRESS",
            overall_result="IN_DEBUGGING",
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(record)

        # 将项目状态流转为 COMMISSIONING (联机调试中)
        if project and project.status in ["PLANNING", "IN_PRODUCTION"]:
            project.status = "COMMISSIONING"

        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def get_commissioning(db: Session, comm_id: int) -> CommissioningRecord:
        record = (
            db.query(CommissioningRecord)
            .filter(
                CommissioningRecord.id == comm_id,
                CommissioningRecord.is_deleted == False,
            )
            .first()
        )
        if not record:
            raise PLMException(404, f"未找到ID为 {comm_id} 的联机调试单")
        return record

    @staticmethod
    def list_commissionings(
        db: Session,
        job_no: Optional[str] = None,
        status: Optional[str] = None,
        overall_result: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[List[CommissioningRecord], int]:
        query = db.query(CommissioningRecord).filter(
            CommissioningRecord.is_deleted == False
        )
        if job_no:
            query = query.filter(
                CommissioningRecord.job_no.ilike(f"%{job_no.strip()}%")
            )
        if status:
            query = query.filter(CommissioningRecord.status == status)
        if overall_result:
            query = query.filter(
                CommissioningRecord.overall_result == overall_result
            )

        total = query.count()
        items = (
            query.order_by(CommissioningRecord.id.desc())
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total

    @staticmethod
    def update_commissioning(
        db: Session, comm_id: int, payload: CommissioningUpdate, current_user: User
    ) -> CommissioningRecord:
        record = (
            db.query(CommissioningRecord)
            .filter(
                CommissioningRecord.id == comm_id,
                CommissioningRecord.is_deleted == False,
            )
            .first()
        )
        if not record:
            raise PLMException(404, "联机调试记录不存在")

        if payload.title is not None:
            record.title = payload.title
        if payload.test_items is not None:
            record.test_items = [
                item.model_dump() for item in payload.test_items
            ]
        if payload.notes is not None:
            record.notes = payload.notes
        if payload.attachments is not None:
            record.attachments = payload.attachments

        record.updated_by = current_user.username
        db.commit()
        db.refresh(record)
        return record

    @classmethod
    def sign_mech(
        cls,
        db: Session,
        comm_id: int,
        payload: CommissioningMechSign,
        current_user: User,
    ) -> CommissioningRecord:
        record = (
            db.query(CommissioningRecord)
            .filter(
                CommissioningRecord.id == comm_id,
                CommissioningRecord.is_deleted == False,
            )
            .first()
        )
        if not record:
            raise PLMException(404, "联机调试记录不存在")

        record.mech_engineer_id = current_user.id
        record.mech_engineer_name = current_user.name
        record.mech_status = payload.mech_status.upper()
        record.mech_notes = payload.mech_notes
        record.mech_sign_time = datetime.utcnow()
        record.updated_by = current_user.username

        cls._evaluate_overall_status(db, record)
        db.commit()
        db.refresh(record)
        return record

    @classmethod
    def sign_elec(
        cls,
        db: Session,
        comm_id: int,
        payload: CommissioningElecSign,
        current_user: User,
    ) -> CommissioningRecord:
        record = (
            db.query(CommissioningRecord)
            .filter(
                CommissioningRecord.id == comm_id,
                CommissioningRecord.is_deleted == False,
            )
            .first()
        )
        if not record:
            raise PLMException(404, "联机调试记录不存在")

        record.elec_engineer_id = current_user.id
        record.elec_engineer_name = current_user.name
        record.elec_status = payload.elec_status.upper()
        record.elec_notes = payload.elec_notes
        record.elec_sign_time = datetime.utcnow()
        record.updated_by = current_user.username

        cls._evaluate_overall_status(db, record)
        db.commit()
        db.refresh(record)
        return record

    @classmethod
    def _evaluate_overall_status(cls, db: Session, record: CommissioningRecord):
        """双签判定核心逻辑：机械与电气自动化双人双签闭环"""
        if record.mech_status == "PASS" and record.elec_status == "PASS":
            record.overall_result = "PASS"
            record.status = "PASSED"

            # 推进关联项目状态为 TESTING (待压力检验/质检试验)
            if record.project_id:
                project = (
                    db.query(Project)
                    .filter(Project.id == record.project_id)
                    .first()
                )
                if project:
                    project.status = "TESTING"

            # 发送钉钉工作通知给质检员
            try:
                dingtalk_service.send_work_notice_sync(
                    user_ids=["quality_dept", "chenjian", "qiufubin"],
                    title=f"【联机调试合格】非标作业号 {record.job_no} 试车完成",
                    text=f"机械签字: {record.mech_engineer_name} (PASS)；电气自动化签字: {record.elec_engineer_name} (PASS)。现场试车与安全连锁全部合格，已流转至质保部打压检测站！",
                    single_url=f"/erp/job-chains?job_no={record.job_no}"
                )
            except Exception as e:
                logger.warning(f"推送调试合格钉钉通知失败(不影响业务事务): {e}")

        elif record.mech_status == "FAIL" or record.elec_status == "FAIL":
            record.overall_result = "RETEST"
            record.status = "REJECTED"
        else:
            record.overall_result = "IN_DEBUGGING"
            record.status = "IN_PROGRESS"
