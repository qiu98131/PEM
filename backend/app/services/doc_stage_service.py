import re
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.document import Document, DocumentRevision
from app.models.user import User


class DocStageServiceMixin:
    """PLM 图文档三阶段工程生命周期 (定型/临时/试制)、非标作业号与进主物料建档服务"""

    @classmethod
    def shelve_temporary_document(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        reason: Optional[str] = None
    ) -> Document:
        """
        临时非标图纸交付封存休眠 (SHELVE):
        产品交付后转入休眠库，停止车间生产投料调用，但保留工程图与技术沉淀以供未来同类非标再启用。
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if doc.drawing_stage != "TEMPORARY":
            raise PLMException(20020, f"当前图纸阶段为 [{doc.drawing_stage}]，仅临时非标图纸 (TEMPORARY) 允许执行封存休眠操作")

        if doc.temp_status == "SHELVED":
            raise PLMException(20021, "该图纸已处于封存休眠状态，无需重复封存")

        doc.temp_status = "SHELVED"
        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        shelve_log = f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 操作人: {user.name} 执行项目交付封存休眠: {reason or '项目结项归档'}"
        doc.notes = (doc.notes or "") + shelve_log

        if doc.current_revision:
            doc.current_revision.temp_status = "SHELVED"
            doc.current_revision.updated_by = user.name
            doc.current_revision.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(doc)
        return doc

    @classmethod
    def reactivate_temporary_document(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        project_id: Optional[int] = None,
        project_no: Optional[str] = None,
        customer_name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Document:
        """
        临时图纸同类非标再次来单【唤醒再启用】 (REACTIVATE):
        重新绑定新订货合同/项目，状态恢复为 ACTIVE。
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if doc.drawing_stage != "TEMPORARY":
            raise PLMException(20020, f"当前图纸阶段为 [{doc.drawing_stage}]，仅临时非标图纸允许执行再启用操作")

        doc.temp_status = "ACTIVE"
        if project_id is not None:
            doc.project_id = project_id
        if project_no:
            doc.project_no = project_no
        if customer_name:
            doc.customer_name = customer_name

        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        reactivate_log = f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 操作人: {user.name} 唤醒再启用: {notes or '同类非标订单再次启用'}"
        if project_no:
            reactivate_log += f" (新项目: {project_no})"
        doc.notes = (doc.notes or "") + reactivate_log

        if doc.current_revision:
            doc.current_revision.temp_status = "ACTIVE"
            if project_no:
                doc.current_revision.project_no = project_no
            if customer_name:
                doc.current_revision.customer_name = customer_name
            doc.current_revision.updated_by = user.name
            doc.current_revision.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(doc)
        return doc

    @classmethod
    def promote_prototype_to_standard(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        new_doc_code: Optional[str] = None,
        notes: Optional[str] = None,
        auto_link_material: bool = True
    ) -> Document:
        """
        试制图纸验证合格【申请转定型】 (PROMOTE):
        试制样机通过水压/气密/爆破测试验收合格后，将试制图转为成熟量产定型图 (STANDARD)。
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if doc.drawing_stage != "PROTOTYPE":
            raise PLMException(20022, f"当前图纸阶段为 [{doc.drawing_stage}]，仅试制图纸 (PROTOTYPE) 允许申请转定型")

        # 若指定了新的标准编码，检验唯一性
        old_code = doc.doc_code
        if new_doc_code and new_doc_code.strip() != old_code:
            clean_code = new_doc_code.strip().upper()
            exist = db.query(Document).filter(
                Document.doc_code == clean_code,
                Document.id != doc.id,
                Document.is_deleted == False
            ).first()
            if exist:
                raise PLMException(20001, f"定型图纸编码 [{clean_code}] 已存在，请更换编码")
            doc.doc_code = clean_code

        doc.prototype_source_id = doc.id
        doc.drawing_stage = "STANDARD"
        doc.temp_status = None
        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        promote_log = f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 操作人: {user.name} 试制合格转定型 (原试制编码: {old_code}): {notes or '试制合格转定型'}"
        doc.notes = (doc.notes or "") + promote_log

        if doc.current_revision:
            doc.current_revision.drawing_stage = "STANDARD"
            doc.current_revision.temp_status = None
            doc.current_revision.notes = (doc.current_revision.notes or "") + f" [试制转定型: {notes or '验收合格'}]"
            doc.current_revision.updated_by = user.name
            doc.current_revision.updated_at = datetime.utcnow()

        # 尝试图物同码自动关联
        if auto_link_material:
            cls.auto_link_material_by_code(db, doc, doc.current_revision)

        db.commit()
        db.refresh(doc)
        return doc

    @classmethod
    def clone_temporary_document_for_project(
        cls,
        db: Session,
        source_doc_id: int,
        user: User,
        target_project_id: Optional[int],
        target_project_no: str,
        target_customer_name: Optional[str],
        new_doc_code: str,
        new_doc_name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Document:
        """
        以已有图纸为基准【以图改图派生新项目临时图】:
        针对新客户/新订单的非标改制需求，完整派生独立主档与首版草稿。
        """
        source_doc = db.query(Document).filter(Document.id == source_doc_id, Document.is_deleted == False).first()
        if not source_doc:
            raise PLMException(20002, "源图文档未找到")

        clean_code = new_doc_code.strip().upper()
        exist = db.query(Document).filter(Document.doc_code == clean_code, Document.is_deleted == False).first()
        if exist:
            raise PLMException(20001, f"图文档编码 [{clean_code}] 已存在，请更换编码")

        source_rev = source_doc.current_revision

        # 创建新临时图主档
        new_doc = Document(
            doc_code=clean_code,
            doc_name=new_doc_name.strip() if new_doc_name else f"{source_doc.doc_name} ({target_project_no})",
            doc_type=source_doc.doc_type,
            drawing_stage="TEMPORARY",
            temp_status="ACTIVE",
            project_id=target_project_id,
            project_no=target_project_no,
            customer_name=target_customer_name,
            security_level=source_doc.security_level,
            status=1,
            notes=notes or f"以 [{source_doc.doc_code}] 为基线派生，用于项目 [{target_project_no}]",
            created_by=user.name
        )
        db.add(new_doc)
        db.flush()

        # 派生首版草稿版本
        new_rev = DocumentRevision(
            document_id=new_doc.id,
            revision="A",
            lifecycle_state="DRAFT",
            drawing_stage="TEMPORARY",
            temp_status="ACTIVE",
            project_no=target_project_no,
            customer_name=target_customer_name,
            file_name=source_rev.file_name if source_rev else None,
            file_path=source_rev.file_path if source_rev else None,
            file_size=source_rev.file_size if source_rev else 0,
            file_ext=source_rev.file_ext if source_rev else None,
            file_hash=source_rev.file_hash if source_rev else None,
            cad_software=source_rev.cad_software if source_rev else "CAXA",
            cad_drawing_type=source_rev.cad_drawing_type if source_rev else "PART_DRAWING",
            preview_url=source_rev.preview_url if source_rev else None,
            companion_3d_url=source_rev.companion_3d_url if source_rev else None,
            notes=f"从 [{source_doc.doc_code}] 派生初始版本",
            is_current=True,
            created_by=user.name
        )
        db.add(new_rev)
        db.flush()

        new_doc.current_revision_id = new_rev.id

        # 检查是否可图物同码关联
        cls.auto_link_material_by_code(db, new_doc, new_rev)

        db.commit()
        db.refresh(new_doc)
        return new_doc

    @classmethod
    def generate_next_custom_task_no(cls, db: Session, is_part: bool = False) -> str:
        """
        非标作业号编码生成器 (企业核心业务规范 V1.3):
        规则: (T|P)YYNNN (严禁使用 TP)
        - T: 代表特殊整机/成台
        - P: 代表配件
        - YY: 2位当前年份 (如 2026年 记为 26)
        - NNN: 3位流水顺序号 (如 001, 012 等)
        示例: T26001, T26012, P26001, P26012
        """
        now = datetime.now()
        year_str = now.strftime("%y")
        prefix = f"P{year_str}" if is_part else f"T{year_str}"

        docs = db.query(Document.project_no).filter(
            Document.project_no.isnot(None),
            Document.project_no.like(f"{prefix}%")
        ).all()

        max_seq = 0
        prefix_len = len(prefix)
        for (p_no,) in docs:
            if p_no and len(p_no) >= prefix_len:
                rest = p_no[prefix_len:].strip()
                match = re.match(r"^(\d{3})", rest)
                if match:
                    max_seq = max(max_seq, int(match.group(1)))
                elif rest.isdigit():
                    max_seq = max(max_seq, int(rest))

        next_seq = max_seq + 1
        return f"{prefix}{next_seq:03d}"

    @classmethod
    def create_or_link_custom_material(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        is_product: bool = False,
        is_blank: bool = False,
        unit_no: Optional[str] = None,
        custom_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        非标作业临时图纸【进主物料档案库】 (为成本核算建档):
        规则 V1.3:
        - 零部件编码: {非标作业号}-{原始零件码}[M]，分类归入 LS (非标临时件) 或 LJ (自制件)
        - 成台编码: {非标作业号}-{原始成品码}[-{台号序号}]，如 T26012-3DY400-60-02，分类归入 CP (成品)
        """
        from app.models.document import ItemDocument
        from app.models.material import ItemRevision, Material, MaterialCategory
        from app.services.material_coding_service import validate_material_code

        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if not doc.project_no:
            raise PLMException(20023, f"图纸 [{doc.doc_code}] 尚未绑定非标作业号，无法执行进主物料成本建档")

        task_no = doc.project_no.strip().upper()
        clean_doc_code = doc.doc_code.strip().upper()

        if custom_code:
            mat_code = custom_code.strip().upper()
            category = MaterialCategory.CP.value if is_product else MaterialCategory.LS.value
        else:
            if is_product:
                category = MaterialCategory.CP.value
                if unit_no and unit_no.strip():
                    clean_unit = unit_no.strip().zfill(2)
                    mat_code = f"{task_no}-{clean_doc_code}-{clean_unit}"
                else:
                    mat_code = f"{task_no}-{clean_doc_code}"
            else:
                category = MaterialCategory.LS.value
                blank_suffix = "M" if is_blank else ""
                mat_code = f"{task_no}-{clean_doc_code}{blank_suffix}"

        is_valid, err_msg, meta = validate_material_code(db, mat_code, category)
        if not is_valid:
            is_valid_ls, _, _ = validate_material_code(db, mat_code, MaterialCategory.LS.value)
            if is_valid_ls:
                category = MaterialCategory.LS.value
            else:
                raise PLMException(20024, f"非标物料编码 [{mat_code}] 规则校验未通过: {err_msg}")

        mat = db.query(Material).filter(Material.code == mat_code, Material.is_deleted == False).first()
        is_created = False
        if not mat:
            mat = Material(
                code=mat_code,
                norm_code=mat_code.replace("-", "").replace(".", "").upper(),
                name=f"{doc.doc_name} ({task_no})" if task_no not in doc.doc_name else doc.doc_name,
                category=category,
                status=1,
                notes=f"非标作业号 [{task_no}] 成本核算建档，关联受控图纸 [{doc.doc_code}]",
                created_by=user.name
            )
            db.add(mat)
            db.flush()

            item_rev = ItemRevision(
                item_id=mat.id,
                revision="A",
                lifecycle_state="RELEASED",
                document_id=doc.id,
                doc_revision_id=doc.current_revision_id,
                drawing_no=doc.doc_code,
                drawing_url=doc.current_revision.file_path if doc.current_revision else None,
                notes="非标定制初始化版本",
                is_current=True,
                created_by=user.name
            )
            db.add(item_rev)
            db.flush()
            mat.current_revision_id = item_rev.id
            is_created = True
        else:
            if mat.current_revision:
                mat.current_revision.document_id = doc.id
                mat.current_revision.doc_revision_id = doc.current_revision_id
                mat.current_revision.drawing_no = doc.doc_code
                if doc.current_revision and doc.current_revision.file_path:
                    mat.current_revision.drawing_url = doc.current_revision.file_path

        link = db.query(ItemDocument).filter(
            ItemDocument.item_id == mat.id,
            ItemDocument.document_id == doc.id,
            ItemDocument.is_deleted == False
        ).first()
        if not link:
            link = ItemDocument(
                item_id=mat.id,
                document_id=doc.id,
                doc_revision_id=doc.current_revision_id,
                relation_type="PRIMARY_DRAWING",
                created_by=user.name
            )
            db.add(link)

        db.commit()
        db.refresh(mat)

        return {
            "material_id": mat.id,
            "material_code": mat.code,
            "material_name": mat.name,
            "category": mat.category,
            "is_created": is_created,
            "document_id": doc.id,
            "document_code": doc.doc_code,
            "task_no": task_no
        }
