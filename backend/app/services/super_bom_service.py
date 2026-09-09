import ast
import datetime
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.bom import BOMHeader, BOMItem, SuperBOMRule, VariantFeature, VariantOption
from app.models.material import ItemRevision, Material
from app.schemas.bom import (
    BOMReverseImportConfirmOut,
    BOMReverseImportPreviewOut,
    BOMReverseImportPreviewRow,
    BOMReverseImportRequest,
    SuperBOMConfigureOut,
    SuperBOMConfigureRequest,
    SuperBOMPreviewItem,
    SuperBOMRuleCreate,
    VariantFeatureCreate,
    VariantFeatureUpdate,
    VariantOptionCreate,
    VariantOptionUpdate,
)
from app.services.material_coding_service import normalize_code, to_half_width

SAFE_OPERATORS = {
    ast.Eq: lambda a, b: a == b,
    ast.NotEq: lambda a, b: a != b,
    ast.Lt: lambda a, b: a < b,
    ast.LtE: lambda a, b: a <= b,
    ast.Gt: lambda a, b: a > b,
    ast.GtE: lambda a, b: a >= b,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}


def safe_eval_rule(expr: str, context: Dict[str, Any]) -> bool:
    """
    基于 Python AST 抽象语法树的安全布尔规则表达式评估器
    严格限制白名单语法节点，彻底阻断 eval() 注入与系统级函数调用
    """
    if not expr or not expr.strip():
        return True

    normalized_context = {str(k).upper(): v for k, v in context.items()}

    try:
        parsed = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as e:
        raise ValueError(f"规则表达式语法错误: {e}")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        elif isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Name):
            name = node.id.upper()
            if name == "TRUE":
                return True
            if name == "FALSE":
                return False
            if name == "NONE":
                return None
            return normalized_context.get(name, None)
        elif isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return all(_eval(v) for v in node.values)
            elif isinstance(node.op, ast.Or):
                return any(_eval(v) for v in node.values)
        elif isinstance(node, ast.UnaryOp):
            val = _eval(node.operand)
            if isinstance(node.op, ast.Not):
                return not bool(val)
            elif isinstance(node.op, ast.USub):
                return -val
            elif isinstance(node.op, ast.UAdd):
                return +val
        elif isinstance(node, ast.Compare):
            left = _eval(node.left)
            for op, comp in zip(node.ops, node.comparators, strict=False):
                right = _eval(comp)
                op_type = type(op)
                if op_type not in SAFE_OPERATORS:
                    raise ValueError(f"不支持的比较操作符: {op_type.__name__}")

                # 字符串大小写宽松比对
                if isinstance(left, str) and isinstance(right, str):
                    c_left, c_right = left.upper(), right.upper()
                elif isinstance(left, str) and isinstance(right, (list, tuple, set)):
                    c_left = left.upper()
                    c_right = [r.upper() if isinstance(r, str) else r for r in right]
                else:
                    c_left, c_right = left, right

                if not SAFE_OPERATORS[op_type](c_left, c_right):
                    return False
                left = right
            return True
        elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return [_eval(e) for e in node.elts]
        else:
            raise ValueError(f"禁止或不受支持的表达式元素: {type(node).__name__}")

    return bool(_eval(parsed))


class SuperBOMService:
    """
    PLM 超级 BOM 选配引擎与装配清单逆向导入服务
    """

    @classmethod
    def _create_material_helper(
        cls,
        db: Session,
        code: str,
        name: str,
        category: str = "LJ",
        spec: Optional[str] = None,
        unit: str = "件",
        user_id: Optional[str] = None,
    ) -> Material:
        """辅助创建新物料主档及其首版 Revision A"""
        code_clean = code.strip()
        mat = Material(
            code=code_clean,
            norm_code=code_clean.upper(),
            name=name.strip(),
            category=category,
            unit=unit or "件",
            status=1,
            created_by=user_id,
        )
        db.add(mat)
        db.flush()

        rev = ItemRevision(
            item_id=mat.id,
            revision="A",
            lifecycle_state="DRAFT",
            spec=spec,
            created_by=user_id,
        )
        db.add(rev)
        db.flush()

        mat.current_revision_id = rev.id
        db.flush()
        return mat

    @classmethod
    def init_default_variant_features(cls, db: Session) -> None:
        """
        初始化试压设备领域常用选配特征池
        """
        count = db.query(VariantFeature).filter(VariantFeature.is_deleted == False).count()
        if count > 0:
            return

        preset_data = [
            {
                "feature_code": "PRESSURE",
                "feature_name": "工作压力等级",
                "data_type": "STRING",
                "is_required": True,
                "sort_order": 10.0,
                "description": "试压装备额定最高工作试验压力",
                "options": [
                    {"option_code": "35MPA", "option_name": "35MPa 常压级", "spec_value": "35", "cost_factor": 1.0, "sort_order": 1.0},
                    {"option_code": "70MPA", "option_name": "70MPa 超高压级", "spec_value": "70", "cost_factor": 1.15, "sort_order": 2.0},
                    {"option_code": "100MPA", "option_name": "100MPa 极高压级", "spec_value": "100", "cost_factor": 1.35, "sort_order": 3.0},
                    {"option_code": "140MPA", "option_name": "140MPa 特种极限级", "spec_value": "140", "cost_factor": 1.6, "sort_order": 4.0},
                    {"option_code": "200MPA", "option_name": "200MPa 航天军工级", "spec_value": "200", "cost_factor": 2.0, "sort_order": 5.0},
                ],
            },
            {
                "feature_code": "POWER",
                "feature_name": "动力驱动源",
                "data_type": "STRING",
                "is_required": True,
                "sort_order": 20.0,
                "description": "泵组主驱动动力形式",
                "options": [
                    {"option_code": "ELECTRIC", "option_name": "380V工业电动驱动", "spec_value": "380V_AC", "cost_factor": 1.0, "sort_order": 1.0},
                    {"option_code": "DIESEL", "option_name": "康明斯柴油机驱动", "spec_value": "DIESEL_110KW", "cost_factor": 1.45, "sort_order": 2.0},
                    {"option_code": "PNEUMATIC", "option_name": "气动增压驱动", "spec_value": "AIR_DRIVE", "cost_factor": 0.85, "sort_order": 3.0},
                ],
            },
            {
                "feature_code": "CHASSIS",
                "feature_name": "底盘装配形态",
                "data_type": "STRING",
                "is_required": True,
                "sort_order": 30.0,
                "description": "成套设备机械承载与运移结构",
                "options": [
                    {"option_code": "SKID", "option_name": "重型撬装固定式底盘", "spec_value": "SKID", "cost_factor": 1.0, "sort_order": 1.0},
                    {"option_code": "WHEELED", "option_name": "充气轮式现场牵引底盘", "spec_value": "WHEELED", "cost_factor": 1.12, "sort_order": 2.0},
                    {"option_code": "VEHICLE", "option_name": "专用特种车辆车载集成底盘", "spec_value": "VEHICLE", "cost_factor": 1.8, "sort_order": 3.0},
                ],
            },
            {
                "feature_code": "EXPLOSION_PROOF",
                "feature_name": "防爆防护等级",
                "data_type": "STRING",
                "is_required": False,
                "sort_order": 40.0,
                "description": "电气控制箱与传感线路防爆设计",
                "options": [
                    {"option_code": "EX_NON", "option_name": "常规非防爆型", "spec_value": "IP55", "cost_factor": 1.0, "sort_order": 1.0},
                    {"option_code": "EX_DIIBT4", "option_name": "Ex d IIB T4 隔爆型", "spec_value": "EX_DIIBT4", "cost_factor": 1.25, "sort_order": 2.0},
                    {"option_code": "EX_DIIC", "option_name": "Ex d IIC T6 氢气/乙炔级最高防爆", "spec_value": "EX_DIIC", "cost_factor": 1.5, "sort_order": 3.0},
                ],
            },
        ]

        for item in preset_data:
            options_data = item.pop("options")
            feat = VariantFeature(**item)
            db.add(feat)
            db.flush()
            for opt_data in options_data:
                opt = VariantOption(feature_id=feat.id, **opt_data)
                db.add(opt)
        db.commit()

    @classmethod
    def list_features(cls, db: Session) -> List[VariantFeature]:
        cls.init_default_variant_features(db)
        return db.query(VariantFeature).filter(
            VariantFeature.is_deleted == False
        ).order_by(VariantFeature.sort_order.asc(), VariantFeature.id.asc()).all()

    @classmethod
    def get_feature(cls, db: Session, feature_id: int) -> Optional[VariantFeature]:
        return db.query(VariantFeature).filter(
            VariantFeature.id == feature_id,
            VariantFeature.is_deleted == False
        ).first()

    @classmethod
    def create_feature(cls, db: Session, data: VariantFeatureCreate) -> VariantFeature:
        existing = db.query(VariantFeature).filter(
            VariantFeature.feature_code == data.feature_code.strip().upper(),
            VariantFeature.is_deleted == False
        ).first()
        if existing:
            raise PLMException(code=20401, msg=f"特征编码 {data.feature_code} 已存在")

        feat = VariantFeature(
            feature_code=data.feature_code.strip().upper(),
            feature_name=data.feature_name,
            data_type=data.data_type,
            is_required=data.is_required,
            sort_order=data.sort_order,
            description=data.description
        )
        db.add(feat)
        db.flush()

        if data.options:
            for opt_in in data.options:
                opt = VariantOption(
                    feature_id=feat.id,
                    option_code=opt_in.option_code.strip().upper(),
                    option_name=opt_in.option_name,
                    spec_value=opt_in.spec_value,
                    cost_factor=opt_in.cost_factor or 1.0,
                    sort_order=opt_in.sort_order or 0.0,
                    description=opt_in.description
                )
                db.add(opt)

        db.commit()
        db.refresh(feat)
        return feat

    @classmethod
    def update_feature(cls, db: Session, feature_id: int, data: VariantFeatureUpdate) -> VariantFeature:
        feat = cls.get_feature(db, feature_id)
        if not feat:
            raise PLMException(code=20402, msg="选配特征不存在")

        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(feat, k, v)
        db.commit()
        db.refresh(feat)
        return feat

    @classmethod
    def delete_feature(cls, db: Session, feature_id: int) -> bool:
        feat = cls.get_feature(db, feature_id)
        if not feat:
            raise PLMException(code=20402, msg="选配特征不存在")
        feat.is_deleted = True
        for opt in feat.options:
            opt.is_deleted = True
        db.commit()
        return True

    @classmethod
    def create_option(cls, db: Session, feature_id: int, data: VariantOptionCreate) -> VariantOption:
        feat = cls.get_feature(db, feature_id)
        if not feat:
            raise PLMException(code=20402, msg="所属选配特征不存在")

        opt_code = data.option_code.strip().upper()
        existing = db.query(VariantOption).filter(
            VariantOption.feature_id == feature_id,
            VariantOption.option_code == opt_code,
            VariantOption.is_deleted == False
        ).first()
        if existing:
            raise PLMException(code=20403, msg=f"选项代码 {opt_code} 在当前特征下已存在")

        opt = VariantOption(
            feature_id=feature_id,
            option_code=opt_code,
            option_name=data.option_name,
            spec_value=data.spec_value,
            cost_factor=data.cost_factor or 1.0,
            sort_order=data.sort_order or 0.0,
            description=data.description
        )
        db.add(opt)
        db.commit()
        db.refresh(opt)
        return opt

    @classmethod
    def update_option(cls, db: Session, option_id: int, data: VariantOptionUpdate) -> VariantOption:
        opt = db.query(VariantOption).filter(
            VariantOption.id == option_id,
            VariantOption.is_deleted == False
        ).first()
        if not opt:
            raise PLMException(code=20404, msg="特征选项不存在")

        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(opt, k, v)
        db.commit()
        db.refresh(opt)
        return opt

    @classmethod
    def delete_option(cls, db: Session, option_id: int) -> bool:
        opt = db.query(VariantOption).filter(
            VariantOption.id == option_id,
            VariantOption.is_deleted == False
        ).first()
        if not opt:
            raise PLMException(code=20404, msg="特征选项不存在")
        opt.is_deleted = True
        db.commit()
        return True

    @classmethod
    def add_item_rule(cls, db: Session, data: SuperBOMRuleCreate, user_id: Optional[str] = None) -> SuperBOMRule:
        """
        向指定的 BOMItem 挂载超级选配规则表达式
        """
        item = db.query(BOMItem).filter(BOMItem.id == data.bom_item_id, BOMItem.is_deleted == False).first()
        if not item:
            raise PLMException(code=20405, msg=f"BOM 子项行 [ID: {data.bom_item_id}] 不存在")

        try:
            safe_eval_rule(data.rule_expression, {})
        except Exception as e:
            raise PLMException(code=20406, msg=f"规则表达式校验失败: {str(e)}")

        rule = SuperBOMRule(
            bom_item_id=data.bom_item_id,
            rule_type=data.rule_type or "INCLUDE",
            rule_expression=data.rule_expression.strip(),
            mutex_group=data.mutex_group,
            description=data.description,
            created_by=user_id
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        return rule

    @classmethod
    def delete_item_rule(cls, db: Session, rule_id: int) -> bool:
        rule = db.query(SuperBOMRule).filter(SuperBOMRule.id == rule_id, SuperBOMRule.is_deleted == False).first()
        if not rule:
            raise PLMException(code=20407, msg=f"选配规则 [ID: {rule_id}] 不存在")
        rule.is_deleted = True
        db.commit()
        return True

    @classmethod
    def configure_super_bom(
        cls, db: Session, bom_id: int, req: SuperBOMConfigureRequest, user_id: Optional[str] = None
    ) -> SuperBOMConfigureOut:
        """
        超级 BOM 选配核心引擎：
        1. 读取母版 BOM (150% 结构) 所有子项及其挂载规则
        2. 根据选中的特征字典 (selected_features) 进行 AST 规则计算
        3. 处理互斥组 (mutex_group) 判定
        4. preview_only 为 True 时仅返回裁减比对视界
        5. preview_only 为 False 时一键生成 100% 专机实物生产 MBOM/EBOM
        """
        bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
        if not bom:
            raise PLMException(code=20408, msg=f"母版 BOM [ID: {bom_id}] 不存在")

        source_items = (
            db.query(BOMItem)
            .filter(BOMItem.bom_id == bom_id, BOMItem.is_deleted == False)
            .order_by(BOMItem.id.asc())
            .all()
        )

        preview_items: List[SuperBOMPreviewItem] = []
        matched_items: List[BOMItem] = []
        mutex_group_chosen: Dict[str, int] = {}

        for item in source_items:
            mat = item.child_material
            code = mat.code if mat else f"MAT-{item.child_material_id}"
            name = mat.name if mat else "未知物料"
            spec = mat.spec if mat else None

            active_rules = [r for r in item.super_rules if not r.is_deleted]

            if not active_rules:
                preview_items.append(
                    SuperBOMPreviewItem(
                        bom_item_id=item.id,
                        child_material_id=item.child_material_id,
                        child_code=code,
                        child_name=name,
                        spec=spec,
                        quantity=float(item.quantity),
                        unit=item.unit or "件",
                        position_no=item.position_no,
                        is_matched=True,
                        reason="通用标配必装项 (无特定特征规则约束)",
                    )
                )
                matched_items.append(item)
                continue

            is_matched = True
            rule_summaries = []
            reason = ""

            for r in active_rules:
                rule_summaries.append(f"[{r.rule_type}] {r.rule_expression}")
                try:
                    eval_res = safe_eval_rule(r.rule_expression, req.selected_features)
                except Exception as e:
                    eval_res = False
                    reason = f"规则计算异常: {str(e)}"

                if r.rule_type == "INCLUDE":
                    if not eval_res:
                        is_matched = False
                        reason = f"未满足包含规则: {r.rule_expression}"
                        break
                elif r.rule_type == "EXCLUDE":
                    if eval_res:
                        is_matched = False
                        reason = f"命中了排除规则: {r.rule_expression}"
                        break

            first_rule = active_rules[0]
            group = first_rule.mutex_group
            if is_matched and group:
                if group in mutex_group_chosen:
                    is_matched = False
                    reason = f"互斥组 [{group}] 冲突: 已有优先物料 [ID: {mutex_group_chosen[group]}] 命中"
                else:
                    mutex_group_chosen[group] = item.id

            if is_matched and not reason:
                reason = "符合选配特征规则，予以保留"

            preview_items.append(
                SuperBOMPreviewItem(
                    bom_item_id=item.id,
                    child_material_id=item.child_material_id,
                    child_code=code,
                    child_name=name,
                    spec=spec,
                    quantity=float(item.quantity),
                    unit=item.unit or "件",
                    position_no=item.position_no,
                    is_matched=is_matched,
                    rule_type=first_rule.rule_type,
                    rule_expression="; ".join(rule_summaries),
                    mutex_group=group,
                    reason=reason,
                )
            )

            if is_matched:
                matched_items.append(item)

        matched_count = len(matched_items)
        excluded_count = len(source_items) - matched_count

        derived_bom_id = None
        derived_bom_code = None
        derived_mat_id = None
        derived_mat_code = None

        if not req.preview_only:
            parent_mat = bom.material
            timestamp_str = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            short_id = uuid.uuid4().hex[:4].upper()

            if req.target_material_code:
                derived_mat_code = req.target_material_code.strip()
                derived_mat = db.query(Material).filter(Material.code == derived_mat_code).first()
                if not derived_mat:
                    derived_mat = cls._create_material_helper(
                        db=db,
                        code=derived_mat_code,
                        name=req.target_material_name or f"{parent_mat.name if parent_mat else '选配整机'}(定制)",
                        category="CP",
                        spec=f"选配规格: {req.selected_features}",
                        unit="台",
                        user_id=user_id,
                    )
                derived_mat_id = derived_mat.id
            else:
                base_code = parent_mat.code if parent_mat else "CUSTOM"
                derived_mat_code = f"{base_code}-CFG-{timestamp_str[-6:]}"
                derived_mat_name = req.target_material_name or f"{parent_mat.name if parent_mat else '选配整机'}(配置型)"
                derived_mat = cls._create_material_helper(
                    db=db,
                    code=derived_mat_code,
                    name=derived_mat_name,
                    category="CP",
                    spec=f"选配规格: {req.selected_features}",
                    unit="台",
                    user_id=user_id,
                )
                derived_mat_id = derived_mat.id

            derived_bom_code = f"BOM-{req.target_bom_type or 'MBOM'}-{derived_mat_code}-{short_id}"
            derived_bom = BOMHeader(
                bom_code=derived_bom_code,
                material_id=derived_mat_id,
                bom_type=req.target_bom_type or "MBOM",
                version=req.target_version or "V1.0",
                status="DRAFT",
                source_bom_id=bom.id,
                notes=req.notes or f"由母版超级 BOM [{bom.bom_code}] 自动裁减派生，特征: {req.selected_features}",
                created_by=user_id,
            )
            db.add(derived_bom)
            db.flush()
            derived_bom_id = derived_bom.id

            for m_item in matched_items:
                new_item = BOMItem(
                    bom_id=derived_bom.id,
                    child_material_id=m_item.child_material_id,
                    child_revision_id=m_item.child_revision_id,
                    source_bom_item_id=m_item.id,
                    item_category=m_item.item_category,
                    quantity=m_item.quantity,
                    spare_qty=m_item.spare_qty,
                    unit=m_item.unit,
                    position_no=m_item.position_no,
                    process_notes=m_item.process_notes,
                    is_substitute=m_item.is_substitute,
                    substitute_group=m_item.substitute_group,
                    is_wear_part=m_item.is_wear_part,
                    created_by=user_id,
                )
                db.add(new_item)

            db.commit()

        return SuperBOMConfigureOut(
            is_preview=bool(req.preview_only),
            source_bom_id=bom.id,
            source_bom_code=bom.bom_code or f"BOM-{bom.id}",
            selected_features=req.selected_features,
            total_source_items=len(source_items),
            matched_count=matched_count,
            excluded_count=excluded_count,
            items=preview_items,
            derived_bom_id=derived_bom_id,
            derived_bom_code=derived_bom_code,
            derived_material_id=derived_mat_id,
            derived_material_code=derived_mat_code,
        )

    @classmethod
    def parse_reverse_assembly_tree(cls, db: Session, req: BOMReverseImportRequest) -> BOMReverseImportPreviewOut:
        """
        CAD / Excel 装配清单逆向解析试算与比对
        """
        rows: List[BOMReverseImportPreviewRow] = []
        existing_count = 0
        placeholder_count = 0

        for item in req.items:
            raw_code = item.item_code.strip()
            code = to_half_width(raw_code).strip().upper().replace("×", "X")
            norm_code_val = normalize_code(code)
            mat = (
                db.query(Material)
                .filter(
                    or_(
                        func.upper(Material.code) == code,
                        Material.norm_code == norm_code_val,
                    ),
                    Material.is_deleted == False
                )
                .first()
            )
            if mat:
                existing_count += 1
                rows.append(
                    BOMReverseImportPreviewRow(
                        level=item.level,
                        parent_code=item.parent_code,
                        item_code=code,
                        item_name=mat.name,
                        spec=mat.spec or item.spec,
                        quantity=item.quantity,
                        unit=mat.unit or item.unit or "件",
                        item_category=item.item_category or "STANDARD",
                        position_no=item.position_no,
                        matched_material_id=mat.id,
                        is_existing=True,
                        status="EXISTING",
                        message=f"已匹配现有物料 [{mat.name}]",
                    )
                )
            else:
                placeholder_count += 1
                rows.append(
                    BOMReverseImportPreviewRow(
                        level=item.level,
                        parent_code=item.parent_code,
                        item_code=code,
                        item_name=item.item_name,
                        spec=item.spec,
                        quantity=item.quantity,
                        unit=item.unit or "件",
                        item_category=item.item_category or "STANDARD",
                        position_no=item.position_no,
                        matched_material_id=None,
                        is_existing=False,
                        status="NEW_PLACEHOLDER",
                        message="系统中无此物料，确认后将自动创建草稿占位物料",
                    )
                )

        return BOMReverseImportPreviewOut(
            total_items=len(req.items),
            existing_count=existing_count,
            new_placeholder_count=placeholder_count,
            rows=rows,
        )

    @classmethod
    def confirm_reverse_assembly_tree(
        cls, db: Session, req: BOMReverseImportRequest, user_id: Optional[str] = None
    ) -> BOMReverseImportConfirmOut:
        """
        确认导入装配清单并自动创建/绑定 BOM 结构
        """
        if not req.items:
            raise PLMException(code=20409, msg="装配清单明细项不能为空")

        top_mat = None
        if req.parent_material_id:
            top_mat = db.query(Material).filter(Material.id == req.parent_material_id).first()
            if not top_mat:
                raise PLMException(code=20410, msg=f"指定的顶层整机物料 [ID: {req.parent_material_id}] 不存在")
        else:
            top_code = req.top_assembly_code or f"ASSY-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
            top_name = req.top_assembly_name or "CAD逆向导入装配整机"
            top_mat = db.query(Material).filter(Material.code == top_code).first()
            if not top_mat:
                top_mat = cls._create_material_helper(
                    db=db,
                    code=top_code,
                    name=top_name,
                    category="CP",
                    unit="台",
                    user_id=user_id,
                )

        bom_code = f"BOM-{req.bom_type or 'EBOM'}-{top_mat.code}-{uuid.uuid4().hex[:4].upper()}"
        bom = BOMHeader(
            bom_code=bom_code,
            material_id=top_mat.id,
            bom_type=req.bom_type or "EBOM",
            version=req.version or "V1.0",
            status="DRAFT",
            notes="由 CAD/Excel 装配清单逆向智能导入生成",
            created_by=user_id,
        )
        db.add(bom)
        db.flush()

        created_materials_count = 0
        material_cache: Dict[str, Material] = {}

        for row in req.items:
            raw_code = row.item_code.strip()
            code = to_half_width(raw_code).strip().upper().replace("×", "X")
            norm_code_val = normalize_code(code)
            if code in material_cache:
                mat = material_cache[code]
            else:
                mat = (
                    db.query(Material)
                    .filter(
                        or_(
                            func.upper(Material.code) == code,
                            Material.norm_code == norm_code_val,
                        ),
                        Material.is_deleted == False
                    )
                    .first()
                )
                if not mat:
                    mat = cls._create_material_helper(
                        db=db,
                        code=code,
                        name=row.item_name or code,
                        category="LJ",
                        spec=row.spec,
                        unit=row.unit or "件",
                        user_id=user_id,
                    )
                    created_materials_count += 1
                material_cache[code] = mat

            bom_item = BOMItem(
                bom_id=bom.id,
                child_material_id=mat.id,
                item_category=row.item_category or "STANDARD",
                quantity=row.quantity or 1.0,
                unit=row.unit or "件",
                position_no=row.position_no,
                process_notes=row.process_notes,
                created_by=user_id,
            )
            db.add(bom_item)

        db.commit()

        return BOMReverseImportConfirmOut(
            bom_id=bom.id,
            bom_code=bom.bom_code,
            material_id=top_mat.id,
            material_code=top_mat.code,
            material_name=top_mat.name,
            items_count=len(req.items),
            new_materials_created=created_materials_count,
        )
