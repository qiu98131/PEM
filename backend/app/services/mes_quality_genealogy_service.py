import random
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.mes.errors import MESBusinessError, MESErrorCode
from app.models.material import Material
from app.models.mes_m1 import OperationExecution, Traveler
from app.models.mes_m3 import (
    AsBuiltGenealogy,
    InspectionResult,
    QualityInspection,
)
from app.models.pressure_test import PressureTestRecord
from app.models.user import User
from app.schemas.mes_m3 import (
    AsBuiltAssembleRequest,
    AsBuiltGenealogyOut,
    ProductGenealogyTraceOut,
    QualityInspectionCreateRequest,
    QualityInspectionOut,
)
from app.schemas.pressure_test import PressureTestOut


class MesQualityGenealogyService:
    """MES 质量门禁 (Quality Gate) 与装配谱系 (As-Built Genealogy) 业务服务"""

    # ==================== 1. 质量门禁检验与放行 ====================
    def create_quality_inspection(
        self,
        db: Session,
        req: QualityInspectionCreateRequest,
        inspector: User,
    ) -> QualityInspection:
        """录入工序质量门禁检验记录，判定合格放行或不合格拦截"""
        trv = db.query(Traveler).filter(
            Traveler.id == req.traveler_id,
            Traveler.is_deleted == False,
        ).first()
        if not trv:
            raise MESBusinessError(MESErrorCode.TRAVELER_NOT_FOUND, f"流转卡 [ID: {req.traveler_id}] 不存在")

        op_exec = db.query(OperationExecution).filter(
            OperationExecution.id == req.operation_execution_id,
            OperationExecution.traveler_id == trv.id,
            OperationExecution.is_deleted == False,
        ).first()
        if not op_exec:
            raise MESBusinessError(MESErrorCode.OPERATION_EXEC_NOT_FOUND, f"工序执行记录 [ID: {req.operation_execution_id}] 不存在")

        today_str = datetime.now().strftime("%Y%m%d")
        rand_code = f"{random.randint(100, 999)}"
        inspection_no = f"QC-{today_str}-{rand_code}"

        inspection = QualityInspection(
            inspection_no=inspection_no,
            traveler_id=trv.id,
            operation_execution_id=op_exec.id,
            work_center_id=op_exec.work_center_id,
            inspection_type=req.inspection_type,
            check_result=req.check_result,
            measured_data=req.measured_data,
            sample_qty=req.sample_qty,
            good_qty=req.good_qty,
            defect_qty=req.defect_qty,
            defect_reason=req.defect_reason,
            disposition=req.disposition,
            inspector_id=inspector.id,
            inspector_name=inspector.name,
            inspection_time=datetime.utcnow(),
            notes=req.notes,
            created_by=inspector.name,
        )
        db.add(inspection)

        # 质量门禁状态联动
        if req.check_result in [InspectionResult.PASS.value, InspectionResult.CONCESSION.value]:
            op_exec.quality_inspected = True
        else:
            op_exec.quality_inspected = False

        db.commit()
        db.refresh(inspection)
        return inspection

    def list_quality_inspections(
        self,
        db: Session,
        traveler_id: Optional[int] = None,
        operation_execution_id: Optional[int] = None,
        inspection_type: Optional[str] = None,
        check_result: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Dict[str, Any]:
        """分页查询车间质检与门禁放行台账"""
        q = db.query(QualityInspection).options(
            joinedload(QualityInspection.operation_execution),
            joinedload(QualityInspection.work_center),
        ).filter(QualityInspection.is_deleted == False)

        if traveler_id:
            q = q.filter(QualityInspection.traveler_id == traveler_id)
        if operation_execution_id:
            q = q.filter(QualityInspection.operation_execution_id == operation_execution_id)
        if inspection_type:
            q = q.filter(QualityInspection.inspection_type == inspection_type)
        if check_result:
            q = q.filter(QualityInspection.check_result == check_result)

        total = q.count()
        records = q.order_by(QualityInspection.id.desc()).offset((page - 1) * size).limit(size).all()

        items = [self._to_inspection_out(r) for r in records]
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
        }

    def _to_inspection_out(self, r: QualityInspection) -> QualityInspectionOut:
        return QualityInspectionOut(
            id=r.id,
            inspection_no=r.inspection_no,
            traveler_id=r.traveler_id,
            operation_execution_id=r.operation_execution_id,
            operation_no=r.operation_execution.operation_no if r.operation_execution else None,
            operation_name=r.operation_execution.operation_name if r.operation_execution else None,
            work_center_id=r.work_center_id,
            work_center_name=r.work_center.center_name if r.work_center else None,
            inspection_type=r.inspection_type,
            check_result=r.check_result,
            measured_data=r.measured_data,
            sample_qty=r.sample_qty,
            good_qty=r.good_qty,
            defect_qty=r.defect_qty,
            defect_reason=r.defect_reason,
            disposition=r.disposition,
            inspector_id=r.inspector_id,
            inspector_name=r.inspector_name,
            inspection_time=r.inspection_time,
            dingtalk_task_id=r.dingtalk_task_id,
            notes=r.notes,
            created_at=r.created_at,
        )

    # ==================== 2. 装配谱系扫码与防重装防混料 ====================
    def record_assembly_component(
        self,
        db: Session,
        req: AsBuiltAssembleRequest,
        operator: User,
    ) -> AsBuiltGenealogy:
        """整机装配工位扫码上件，记录零部件批次与序列号谱系"""
        trv = db.query(Traveler).options(joinedload(Traveler.material)).filter(
            Traveler.id == req.traveler_id,
            Traveler.is_deleted == False,
        ).first()
        if not trv:
            raise MESBusinessError(MESErrorCode.TRAVELER_NOT_FOUND, f"流转卡 [ID: {req.traveler_id}] 不存在")

        comp_mat = db.query(Material).filter(
            Material.code == req.component_code,
            Material.is_deleted == False,
        ).first()
        if not comp_mat:
            raise MESBusinessError(MESErrorCode.GENEALOGY_COMPONENT_MISMATCH, f"零部件物料编码 [{req.component_code}] 在主物料库中不存在")

        # 序列号唯一性防呆拦截 (防重装防混料)
        if req.component_serial_no:
            existing = db.query(AsBuiltGenealogy).filter(
                AsBuiltGenealogy.component_serial_no == req.component_serial_no,
                AsBuiltGenealogy.is_deleted == False,
            ).first()
            if existing:
                raise MESBusinessError(
                    MESErrorCode.GENEALOGY_SERIAL_DUPLICATED,
                    f"关键件序列号 [{req.component_serial_no}] 已被装配至成台整机 [{existing.parent_serial_no}]，严禁重复装配！"
                )

        parent_sn = trv.serial_no or f"{trv.job_no}-{trv.material.code if trv.material else 'UNIT'}-01"

        record = AsBuiltGenealogy(
            traveler_id=trv.id,
            operation_execution_id=req.operation_execution_id,
            parent_serial_no=parent_sn,
            component_material_id=comp_mat.id,
            component_code=comp_mat.code,
            component_name=comp_mat.name,
            component_spec=getattr(comp_mat, "spec", None),
            lot_no=req.lot_no,
            component_serial_no=req.component_serial_no,
            assembled_qty=req.assembled_qty,
            operator_id=operator.id,
            operator_name=operator.name,
            assembly_time=datetime.utcnow(),
            notes=req.notes,
            created_by=operator.name,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get_traveler_genealogy(
        self,
        db: Session,
        traveler_id: int,
    ) -> List[AsBuiltGenealogyOut]:
        """查询指定流转卡下所有已装配零部件谱系清单"""
        records = db.query(AsBuiltGenealogy).filter(
            AsBuiltGenealogy.traveler_id == traveler_id,
            AsBuiltGenealogy.is_deleted == False,
        ).order_by(AsBuiltGenealogy.id.asc()).all()

        return [AsBuiltGenealogyOut.model_validate(r) for r in records]

    # ==================== 3. 全息正反向质量履历追溯 (Digital Product Passport) ====================
    def trace_product_history(
        self,
        db: Session,
        query_code: str,
    ) -> ProductGenealogyTraceOut:
        """
        全息正反向产品履历追溯：
        - 支持按成台序列号 (SN)、电子流转卡号 (TRV)、工单号 (WO) 正向追溯装配谱系与质检单；
        - 支持按关键零部件序列号/批次号反向倒查被哪台设备使用、该机台的全部工序公差与保压曲线。
        """
        clean_code = query_code.strip()
        trv: Optional[Traveler] = None

        # 1. 尝试直接匹配流转卡号或序列号
        trv = db.query(Traveler).options(
            joinedload(Traveler.material),
            joinedload(Traveler.work_order),
        ).filter(
            or_(
                Traveler.serial_no == clean_code,
                Traveler.traveler_no == clean_code,
            ),
            Traveler.is_deleted == False,
        ).first()

        # 2. 尝试反向匹配关键零部件序列号或批次号
        if not trv:
            asbuilt_match = db.query(AsBuiltGenealogy).options(
                joinedload(AsBuiltGenealogy.traveler).joinedload(Traveler.material),
                joinedload(AsBuiltGenealogy.traveler).joinedload(Traveler.work_order),
            ).filter(
                or_(
                    AsBuiltGenealogy.component_serial_no == clean_code,
                    AsBuiltGenealogy.lot_no == clean_code,
                    AsBuiltGenealogy.parent_serial_no == clean_code,
                ),
                AsBuiltGenealogy.is_deleted == False,
            ).first()
            if asbuilt_match:
                trv = asbuilt_match.traveler

        # 3. 尝试匹配工单号
        if not trv and clean_code.startswith("WO-"):
            from app.models.work_order import WorkOrder
            wo = db.query(WorkOrder).filter(WorkOrder.order_no == clean_code, WorkOrder.is_deleted == False).first()
            if wo:
                trv = db.query(Traveler).options(
                    joinedload(Traveler.material),
                    joinedload(Traveler.work_order),
                ).filter(Traveler.work_order_id == wo.id, Traveler.is_deleted == False).first()

        if not trv:
            raise MESBusinessError(MESErrorCode.TRAVELER_NOT_FOUND, f"未能根据条码/序列号 [{clean_code}] 检索到有效的产品生产履历档案")

        # 收集装配谱系
        genealogies = db.query(AsBuiltGenealogy).filter(
            AsBuiltGenealogy.traveler_id == trv.id,
            AsBuiltGenealogy.is_deleted == False,
        ).order_by(AsBuiltGenealogy.id.asc()).all()
        asbuilt_outs = [AsBuiltGenealogyOut.model_validate(g) for g in genealogies]

        # 收集工序质量门禁记录
        inspections = db.query(QualityInspection).options(
            joinedload(QualityInspection.operation_execution),
            joinedload(QualityInspection.work_center),
        ).filter(
            QualityInspection.traveler_id == trv.id,
            QualityInspection.is_deleted == False,
        ).order_by(QualityInspection.id.asc()).all()
        inspection_outs = [self._to_inspection_out(i) for i in inspections]

        # 收集打压测试主记录与采样曲线
        pt_records = db.query(PressureTestRecord).filter(
            or_(
                PressureTestRecord.sn_code == trv.serial_no,
                PressureTestRecord.job_no == trv.job_no,
                PressureTestRecord.work_order_id == trv.work_order_id,
            ),
            PressureTestRecord.is_deleted == False,
        ).order_by(PressureTestRecord.id.desc()).all()
        pt_outs = [PressureTestOut.model_validate(p) for p in pt_records]

        mat = trv.material
        wo = trv.work_order

        return ProductGenealogyTraceOut(
            serial_no=trv.serial_no or trv.traveler_no,
            job_no=trv.job_no,
            material_code=mat.code if mat else "-",
            material_name=mat.name if mat else "-",
            material_spec=getattr(mat, "spec", None),
            traveler_no=trv.traveler_no,
            traveler_status=trv.status,
            work_order_no=wo.order_no if wo else f"WO-{trv.work_order_id}",
            assembled_components=asbuilt_outs,
            quality_inspections=inspection_outs,
            pressure_tests=pt_outs,
        )


mes_quality_service = MesQualityGenealogyService()
