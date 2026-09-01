import copy
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BasePlatformException
from app.models.form_design import FormDataRecord, FormDesign
from app.schemas.form_design import (
    FormDataSubmitRequest,
    FormDesignCreate,
    FormDesignUpdate,
)

# 预置 3 大典型智能制造行业表单模板配置
PRESET_TEMPLATES: List[Dict[str, Any]] = [
    {
        "key": "tpl_plm_rd_apply",
        "form_code": "FORM_PLM_RD_APPLY",
        "form_name": "PLM 压力检测设备非标研发申请单",
        "category": "PLM",
        "form_type": "SYSTEM",
        "description": "用于非标特种打压机、气驱液压爆破台定制项目的立项设计申请与图号评审",
        "icon": "Document",
        "version": "V1.0",
        "status": "PUBLISHED",
        "form_schema": {
            "formConfig": {
                "labelPosition": "right",
                "labelWidth": 130,
                "size": "default",
                "disabled": False,
                "hideRequiredAsterisk": False
            },
            "fields": [
                {
                    "id": "f_divider_1",
                    "type": "divider",
                    "label": "项目与研发基本信息",
                    "span": 24
                },
                {
                    "id": "f_project_name",
                    "type": "input",
                    "label": "项目名称",
                    "field": "projectName",
                    "placeholder": "请输入非标定制项目名称，如：70MPa汽车制动软管爆破试验台",
                    "defaultValue": "70MPa 汽车高压制动软管爆破试验台定制研发",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_drawing_no",
                    "type": "input",
                    "label": "总图号/设计号",
                    "field": "drawingNo",
                    "placeholder": "请输入总图号，如：DWG-RD-2026-070",
                    "defaultValue": "DWG-RD-2026-070",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_customer_name",
                    "type": "input",
                    "label": "定制客户名称",
                    "field": "customerName",
                    "placeholder": "请输入需求客户单位",
                    "defaultValue": "中国重汽特种流体管路事业部",
                    "required": False,
                    "span": 12
                },
                {
                    "id": "f_designer_user",
                    "type": "user_select",
                    "label": "主设研发工程师",
                    "field": "leadEngineer",
                    "placeholder": "请选择主设工程师",
                    "defaultValue": "张工",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_dept",
                    "type": "organize_select",
                    "label": "承接研发室",
                    "field": "rdDepartment",
                    "placeholder": "请选择研发部门",
                    "defaultValue": "结构与高压水路设计室",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_target_date",
                    "type": "date_picker",
                    "label": "要求完成交付期",
                    "field": "targetDate",
                    "placeholder": "请选择交付目标日期",
                    "defaultValue": "2026-10-31",
                    "dateType": "date",
                    "format": "YYYY-MM-DD",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_divider_2",
                    "type": "divider",
                    "label": "核心技术指标与高压规格",
                    "span": 24
                },
                {
                    "id": "f_max_pressure",
                    "type": "number",
                    "label": "最高试验压力(MPa)",
                    "field": "maxPressure",
                    "min": 0,
                    "max": 300,
                    "step": 5,
                    "precision": 1,
                    "defaultValue": 70.0,
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_test_medium",
                    "type": "select",
                    "label": "试验介质",
                    "field": "testMedium",
                    "placeholder": "请选择打压试验介质",
                    "options": [
                        {"label": "清洁纯水 / 乳化液", "value": "WATER"},
                        {"label": "ISO 46# 液压油", "value": "HYDRAULIC_OIL"},
                        {"label": "高纯氮气 / 氦气 (气压气密)", "value": "GAS_N2"},
                        {"label": "刹车制动液 (DOT4)", "value": "BRAKE_FLUID"}
                    ],
                    "defaultValue": "WATER",
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_control_mode",
                    "type": "select",
                    "label": "电气控制模式",
                    "field": "controlMode",
                    "placeholder": "请选择控制方式",
                    "options": [
                        {"label": "西门子 S7-1200 PLC + 工控机上位机", "value": "PLC_IPC"},
                        {"label": "PLC 触摸屏一体机", "value": "PLC_HMI"},
                        {"label": "高精度手动比例调压", "value": "MANUAL"}
                    ],
                    "defaultValue": "PLC_IPC",
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_pressure_holding",
                    "type": "number",
                    "label": "保压时长(秒)",
                    "field": "holdingTimeSec",
                    "min": 0,
                    "max": 86400,
                    "step": 30,
                    "defaultValue": 180,
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_burst_detection",
                    "type": "switch",
                    "label": "带自动爆破捕捉",
                    "field": "autoBurstCapture",
                    "defaultValue": True,
                    "span": 8
                },
                {
                    "id": "f_report_export",
                    "type": "switch",
                    "label": "出厂证书自动生成",
                    "field": "autoCertExport",
                    "defaultValue": True,
                    "span": 8
                },
                {
                    "id": "f_tech_notes",
                    "type": "textarea",
                    "label": "非标技术要求与说明",
                    "field": "techNotes",
                    "placeholder": "详细描述防爆防护箱、进气气源要求、升压速率曲线梯度等特殊要求...",
                    "rows": 3,
                    "defaultValue": "1. 试验箱体需配备 10mm 防弹有机玻璃视窗及安全门磁连锁保护；\n2. 升压速率梯度控制：0-35MPa 按 5MPa/s，35-70MPa 按 1.5MPa/s；\n3. 需支持实时压力曲线 100Hz 高频采样并在软件端导出 PDF 报告。",
                    "span": 24
                },
                {
                    "id": "f_divider_3",
                    "type": "divider",
                    "label": "主要高压部件初步选型清单 (明细子表)",
                    "span": 24
                },
                {
                    "id": "f_parts_subtable",
                    "type": "sub_table",
                    "label": "拟用高压核心零部件清单",
                    "field": "partsList",
                    "span": 24,
                    "columns": [
                        {"field": "partName", "title": "部件/零件名称", "type": "input", "required": True, "width": "220px"},
                        {"field": "materialCode", "title": "规格/物料编码", "type": "input", "required": True, "width": "200px"},
                        {"field": "pressureRating", "title": "耐压等级(MPa)", "type": "number", "required": True, "width": "160px"},
                        {"field": "qty", "title": "需求数量", "type": "number", "required": True, "width": "120px"},
                        {"field": "sourceType", "title": "来源方式", "type": "select", "options": [{"label": "五轴自制件", "value": "SELF"}, {"label": "标准外购件", "value": "BUY"}], "width": "150px"}
                    ],
                    "defaultValue": [
                        {"partName": "高压不锈钢集成阀块体", "materialCode": "MFG-VB-001", "pressureRating": 100, "qty": 1, "sourceType": "SELF"},
                        {"partName": "气动超高压增压泵", "materialCode": "BUY-PUMP-MAXPRO", "pressureRating": 140, "qty": 1, "sourceType": "BUY"},
                        {"partName": "高频高精度压力变送器", "materialCode": "BUY-PT-01", "pressureRating": 100, "qty": 2, "sourceType": "BUY"}
                    ]
                },
                {
                    "id": "f_attachment",
                    "type": "file_upload",
                    "label": "客户技术协议/初期图纸附件",
                    "field": "techAttachments",
                    "accept": ".pdf,.dwg,.step,.zip,.png,.jpg",
                    "span": 24
                }
            ]
        }
    },
    {
        "key": "tpl_plm_ecn_notice",
        "form_code": "FORM_PLM_ECN_NOTICE",
        "form_name": "PLM 工程变更通知单 (ECN)",
        "category": "PLM",
        "form_type": "SYSTEM",
        "description": "PLM 研发工程变更与图纸图号版本升版评审、受影响物料及在制库存处置通知",
        "icon": "Share",
        "version": "V1.0",
        "status": "PUBLISHED",
        "form_schema": {
            "formConfig": {
                "labelPosition": "right",
                "labelWidth": 130,
                "size": "default"
            },
            "fields": [
                {
                    "id": "f_ecn_no",
                    "type": "input",
                    "label": "ECN 单号",
                    "field": "ecnNo",
                    "defaultValue": "ECN-202608-001",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_ecn_title",
                    "type": "input",
                    "label": "变更主题",
                    "field": "ecnTitle",
                    "defaultValue": "高压阀块密封槽由 O 型圈改为梯形组合密封圈",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_change_level",
                    "type": "select",
                    "label": "变更等级",
                    "field": "changeLevel",
                    "options": [
                        {"label": "A级: 涉及外形尺寸/安装接口/核心性能", "value": "LEVEL_A"},
                        {"label": "B级: 涉及内部材质/加工工艺/不影响接口", "value": "LEVEL_B"},
                        {"label": "C级: 图纸尺寸标注规范/文档错别字修正", "value": "LEVEL_C"}
                    ],
                    "defaultValue": "LEVEL_A",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_change_reason",
                    "type": "select",
                    "label": "变更原因分类",
                    "field": "changeReason",
                    "options": [
                        {"label": "打压质检渗漏质量改进", "value": "QUALITY"},
                        {"label": "客户现场非标需求变更", "value": "CUSTOMER"},
                        {"label": "五轴机加工艺降本优化", "value": "COST_REDUCTION"},
                        {"label": "关键元器件停产替代", "value": "REPLACEMENT"}
                    ],
                    "defaultValue": "QUALITY",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_applicant",
                    "type": "user_select",
                    "label": "申请工程师",
                    "field": "applicant",
                    "defaultValue": "王工",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_effective_date",
                    "type": "date_picker",
                    "label": "生效实施日期",
                    "field": "effectiveDate",
                    "defaultValue": "2026-09-01",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_subtable_materials",
                    "type": "sub_table",
                    "label": "受影响物料及在制库存处置方案",
                    "field": "affectedMaterials",
                    "span": 24,
                    "columns": [
                        {"field": "materialCode", "title": "物料编码", "type": "input", "required": True, "width": "180px"},
                        {"field": "oldVersion", "title": "原版本", "type": "input", "required": True, "width": "100px"},
                        {"field": "newVersion", "title": "新版本", "type": "input", "required": True, "width": "100px"},
                        {"field": "stockQty", "title": "当前库存", "type": "number", "width": "110px"},
                        {"field": "disposition", "title": "在制/库存处置", "type": "select", "options": [{"label": "自然消耗完毕后切换", "value": "USE_UP"}, {"label": "立即报废处理", "value": "SCRAP"}, {"label": "返工修整密封槽", "value": "REWORK"}], "width": "180px"}
                    ],
                    "defaultValue": [
                        {"materialCode": "MFG-VB-001", "oldVersion": "V1.0", "newVersion": "V1.1", "stockQty": 8, "disposition": "REWORK"}
                    ]
                },
                {
                    "id": "f_detail_desc",
                    "type": "textarea",
                    "label": "变更详细说明及验证结果",
                    "field": "detailDesc",
                    "rows": 3,
                    "defaultValue": "在 70MPa 打压保压 30 分钟连续测试中，原 O 型圈在第 18 分钟出现微渗漏（压降 0.4MPa）。变更为梯形四氟组合密封圈后，经 105MPa 超压 1.5 倍爆破验证，无任何渗漏，保压压降 < 0.05MPa。",
                    "span": 24
                }
            ]
        }
    },
    {
        "key": "tpl_mes_pressure_qc",
        "form_code": "FORM_MES_PRESSURE_QC",
        "form_name": "70MPa 气驱智能液压爆破出厂质检单",
        "category": "MES",
        "form_type": "SYSTEM",
        "description": "MES 车间设备总装下线打压试验与出厂校验证书质检记录表",
        "icon": "Compass",
        "version": "V1.0",
        "status": "PUBLISHED",
        "form_schema": {
            "formConfig": {
                "labelPosition": "right",
                "labelWidth": 130,
                "size": "default"
            },
            "fields": [
                {
                    "id": "f_qc_no",
                    "type": "input",
                    "label": "检验单号",
                    "field": "qcNo",
                    "defaultValue": "QC-PTE-20260828-01",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_serial_no",
                    "type": "input",
                    "label": "设备出厂铭牌号",
                    "field": "serialNo",
                    "defaultValue": "SN-2026-PTE-008",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_tester",
                    "type": "user_select",
                    "label": "打压质检员",
                    "field": "tester",
                    "defaultValue": "赵主管",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_qc_date",
                    "type": "date_picker",
                    "label": "试验检验日期",
                    "field": "qcDate",
                    "defaultValue": "2026-08-28",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_target_bar",
                    "type": "number",
                    "label": "目标打压值(MPa)",
                    "field": "targetPressure",
                    "defaultValue": 70.0,
                    "min": 0,
                    "max": 200,
                    "step": 5,
                    "precision": 1,
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_actual_bar",
                    "type": "number",
                    "label": "实测最高峰值(MPa)",
                    "field": "actualPeakPressure",
                    "defaultValue": 70.8,
                    "min": 0,
                    "max": 200,
                    "step": 0.1,
                    "precision": 2,
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_pressure_drop",
                    "type": "number",
                    "label": "保压压降(MPa)",
                    "field": "pressureDrop",
                    "defaultValue": 0.08,
                    "min": 0,
                    "max": 10,
                    "step": 0.01,
                    "precision": 2,
                    "required": True,
                    "span": 8
                },
                {
                    "id": "f_qc_result",
                    "type": "select",
                    "label": "打压质检总判定",
                    "field": "qcResult",
                    "options": [
                        {"label": "合格 (PASS - 允许出厂交付)", "value": "PASS"},
                        {"label": "不合格 (FAIL - 需返工排查)", "value": "FAIL"},
                        {"label": "降级让步接收 (CONCESSION)", "value": "CONCESSION"}
                    ],
                    "defaultValue": "PASS",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_cert_no",
                    "type": "input",
                    "label": "校验证书编号",
                    "field": "certNo",
                    "defaultValue": "CERT-2026-HQ-70MPA",
                    "span": 12
                },
                {
                    "id": "f_qc_notes",
                    "type": "textarea",
                    "label": "质检结论与观察记录",
                    "field": "qcNotes",
                    "rows": 3,
                    "defaultValue": "各高压管路接头与阀块密封面无渗漏、无结构变形；保压 180 秒压降 0.08MPa（标准要求 <= 0.2MPa），判定出厂检验合格。",
                    "span": 24
                }
            ]
        }
    }
]


class FormDesignService:
    @staticmethod
    def get_form_list(
        db: Session,
        page: int = 1,
        size: int = 20,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """获取表单设计列表（带搜索与分页）"""
        query = db.query(FormDesign).filter(FormDesign.is_deleted == False)

        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter((FormDesign.form_code.ilike(kw)) | (FormDesign.form_name.ilike(kw)) | (FormDesign.description.ilike(kw)))

        if category:
            query = query.filter(FormDesign.category == category)

        if status:
            query = query.filter(FormDesign.status == status)

        total = query.count()
        items = query.order_by(FormDesign.created_at.desc()).offset((page - 1) * size).limit(size).all()

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def get_form_by_id(db: Session, form_id: int) -> FormDesign:
        """根据 ID 获取表单设计详情"""
        form = db.query(FormDesign).filter(FormDesign.id == form_id, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10030, f"未找到 ID 为 {form_id} 的表单设计")
        return form

    @staticmethod
    def get_form_by_code(db: Session, form_code: str) -> FormDesign:
        """根据编码获取表单设计详情"""
        form = db.query(FormDesign).filter(FormDesign.form_code == form_code, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10031, f"未找到编码为 {form_code} 的表单设计")
        return form

    @staticmethod
    def create_form(db: Session, req: FormDesignCreate, current_user: str = "Admin") -> FormDesign:
        """创建新表单设计"""
        existing = db.query(FormDesign).filter(
            FormDesign.form_code == req.form_code,
            FormDesign.is_deleted == False
        ).first()
        if existing:
            raise BasePlatformException(10032, f"表单编码 '{req.form_code}' 已存在，请更换唯一编码")

        form = FormDesign(
            form_code=req.form_code.strip(),
            form_name=req.form_name.strip(),
            category=req.category,
            description=req.description,
            form_schema=req.form_schema or {},
            form_type=req.form_type,
            version=req.version or "V1.0",
            status=req.status or "DRAFT",
            icon=req.icon or "Document",
            created_by=current_user,
            updated_by=current_user
        )
        db.add(form)
        db.commit()
        db.refresh(form)
        return form

    @staticmethod
    def update_form(db: Session, form_id: int, req: FormDesignUpdate, current_user: str = "Admin") -> FormDesign:
        """更新已有表单设计配置"""
        form = db.query(FormDesign).filter(FormDesign.id == form_id, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10030, f"未找到 ID 为 {form_id} 的表单设计")

        if req.form_name is not None:
            form.form_name = req.form_name
        if req.category is not None:
            form.category = req.category
        if req.description is not None:
            form.description = req.description
        if req.form_schema is not None:
            form.form_schema = req.form_schema
        if req.form_type is not None:
            form.form_type = req.form_type
        if req.version is not None:
            form.version = req.version
        if req.status is not None:
            form.status = req.status
        if req.icon is not None:
            form.icon = req.icon

        form.updated_by = current_user
        db.commit()
        db.refresh(form)
        return form

    @staticmethod
    def delete_form(db: Session, form_id: int, current_user: str = "Admin") -> bool:
        """软删除表单设计"""
        form = db.query(FormDesign).filter(FormDesign.id == form_id, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10030, f"未找到 ID 为 {form_id} 的表单设计")

        form.is_deleted = True
        form.updated_by = current_user
        db.commit()
        return True

    @staticmethod
    def publish_form(db: Session, form_id: int, publish: bool = True, current_user: str = "Admin") -> FormDesign:
        """发布或下线表单设计"""
        form = db.query(FormDesign).filter(FormDesign.id == form_id, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10030, f"未找到 ID 为 {form_id} 的表单设计")

        form.status = "PUBLISHED" if publish else "DRAFT"
        form.updated_by = current_user
        db.commit()
        db.refresh(form)
        return form

    @staticmethod
    def copy_form(db: Session, form_id: int, current_user: str = "Admin") -> FormDesign:
        """复制表单为新副本"""
        form = db.query(FormDesign).filter(FormDesign.id == form_id, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10030, f"未找到 ID 为 {form_id} 的表单设计")

        # 生成不重复的副本编码
        import time
        suffix = int(time.time()) % 10000
        new_code = f"{form.form_code}_COPY_{suffix}"

        new_form = FormDesign(
            form_code=new_code,
            form_name=f"{form.form_name} (副本)",
            category=form.category,
            description=form.description,
            form_schema=copy.deepcopy(form.form_schema),
            form_type="DYNAMIC",
            version="V1.0",
            status="DRAFT",
            icon=form.icon,
            created_by=current_user,
            updated_by=current_user
        )
        db.add(new_form)
        db.commit()
        db.refresh(new_form)
        return new_form

    @staticmethod
    def submit_form_data(db: Session, form_id: int, req: FormDataSubmitRequest, current_user: str = "User") -> FormDataRecord:
        """提交并收集动态表单填报数据"""
        form = db.query(FormDesign).filter(FormDesign.id == form_id, FormDesign.is_deleted == False).first()
        if not form:
            raise BasePlatformException(10030, f"未找到关联表单设计 ID={form_id}")

        record = FormDataRecord(
            form_id=str(form.id),
            form_code=form.form_code,
            form_name=form.form_name,
            form_data=req.form_data,
            submitter_name=req.submitter_name or current_user,
            submitter_dept=req.submitter_dept or "智能流体制造部",
            version=form.version,
            status="SUBMITTED",
            created_by=current_user,
            updated_by=current_user
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def get_form_data_list(db: Session, form_id: int, page: int = 1, size: int = 20) -> Dict[str, Any]:
        """获取指定表单已收集的历史填报数据"""
        query = db.query(FormDataRecord).filter(
            FormDataRecord.form_id == str(form_id),
            FormDataRecord.is_deleted == False
        )
        total = query.count()
        items = query.order_by(FormDataRecord.created_at.desc()).offset((page - 1) * size).limit(size).all()
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def get_preset_templates() -> List[Dict[str, Any]]:
        """获取系统预置的 3 大典型制造行业模板"""
        return PRESET_TEMPLATES

    @staticmethod
    def init_preset_forms(db: Session):
        """初始化预置表单到数据库中"""
        for tpl in PRESET_TEMPLATES:
            exists = db.query(FormDesign).filter(FormDesign.form_code == tpl["form_code"]).first()
            if not exists:
                form = FormDesign(
                    form_code=tpl["form_code"],
                    form_name=tpl["form_name"],
                    category=tpl["category"],
                    description=tpl["description"],
                    form_schema=tpl["form_schema"],
                    form_type=tpl["form_type"],
                    version=tpl["version"],
                    status=tpl["status"],
                    icon=tpl["icon"],
                    created_by="SystemInit",
                    updated_by="SystemInit"
                )
                db.add(form)
        db.commit()


form_design_service = FormDesignService()
