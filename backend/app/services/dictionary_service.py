from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.dictionary import DictionaryData, DictionaryType
from app.schemas.dictionary import (
    DictionaryDataCreate,
    DictionaryDataUpdate,
    DictionaryOptionItem,
    DictionaryTypeCreate,
    DictionaryTypeUpdate,
)


class DictionaryService:
    # ==================== 1. 字典类型/分类管理 ====================
    @staticmethod
    def get_type_tree(db: Session, keyword: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取字典分类树形结构（包含子节点与数据项计数）"""
        query = db.query(DictionaryType).filter(DictionaryType.is_deleted == False)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter((DictionaryType.name.ilike(kw)) | (DictionaryType.code.ilike(kw)))

        types = query.order_by(DictionaryType.sort_order.asc(), DictionaryType.id.asc()).all()

        # 统计每个类型下的字典项数量
        item_counts = db.query(
            DictionaryData.type_id, func.count(DictionaryData.id)
        ).filter(
            DictionaryData.is_deleted == False
        ).group_by(DictionaryData.type_id).all()
        count_map = {item[0]: item[1] for item in item_counts}

        node_map: Dict[int, Dict[str, Any]] = {}
        for t in types:
            node_map[t.id] = {
                "id": t.id,
                "parent_id": t.parent_id,
                "name": t.name,
                "code": t.code,
                "is_tree": t.is_tree,
                "sort_order": t.sort_order,
                "status": t.status,
                "notes": t.notes,
                "item_count": count_map.get(t.id, 0),
                "created_at": t.created_at,
                "updated_at": t.updated_at,
                "children": []
            }

        tree: List[Dict[str, Any]] = []
        for _tid, node in node_map.items():
            pid = node["parent_id"]
            if pid and pid in node_map:
                node_map[pid]["children"].append(node)
            else:
                tree.append(node)

        return tree

    @staticmethod
    def create_type(db: Session, data: DictionaryTypeCreate) -> DictionaryType:
        """新建字典分类/类型"""
        # 校验 code 唯一性
        exists = db.query(DictionaryType).filter(
            DictionaryType.code == data.code.strip(),
            DictionaryType.is_deleted == False
        ).first()
        if exists:
            raise ValueError(f"字典类型编码 [{data.code}] 已存在")

        dt = DictionaryType(
            parent_id=data.parent_id,
            name=data.name.strip(),
            code=data.code.strip(),
            is_tree=bool(data.is_tree),
            sort_order=data.sort_order or 0,
            status=data.status if data.status is not None else 1,
            notes=data.notes
        )
        db.add(dt)
        db.commit()
        db.refresh(dt)
        return dt

    @staticmethod
    def update_type(db: Session, type_id: int, data: DictionaryTypeUpdate) -> DictionaryType:
        """修改字典分类/类型"""
        dt = db.query(DictionaryType).filter(DictionaryType.id == type_id, DictionaryType.is_deleted == False).first()
        if not dt:
            raise ValueError("字典类型不存在")

        if data.code and data.code.strip() != dt.code:
            exists = db.query(DictionaryType).filter(
                DictionaryType.code == data.code.strip(),
                DictionaryType.id != type_id,
                DictionaryType.is_deleted == False
            ).first()
            if exists:
                raise ValueError(f"字典类型编码 [{data.code}] 已被占用")
            # 同步更新数据项里的冗余 type_code
            db.query(DictionaryData).filter(DictionaryData.type_id == type_id).update(
                {DictionaryData.type_code: data.code.strip()}
            )
            dt.code = data.code.strip()

        update_dict = data.model_dump(exclude_unset=True, exclude={"code"})
        for k, v in update_dict.items():
            setattr(dt, k, v)

        db.commit()
        db.refresh(dt)
        return dt

    @staticmethod
    def delete_type(db: Session, type_id: int) -> bool:
        """软删除字典类型（级联软删除下属字典项）"""
        dt = db.query(DictionaryType).filter(DictionaryType.id == type_id, DictionaryType.is_deleted == False).first()
        if not dt:
            raise ValueError("字典类型不存在")

        dt.is_deleted = True
        # 级联软删除字典项
        db.query(DictionaryData).filter(DictionaryData.type_id == type_id).update(
            {DictionaryData.is_deleted: True}
        )
        db.commit()
        return True

    # ==================== 2. 字典数据项管理 ====================
    @staticmethod
    def get_data_page(
        db: Session,
        type_id: Optional[int] = None,
        type_code: Optional[str] = None,
        keyword: Optional[str] = None,
        status: Optional[int] = None,
        page: int = 1,
        size: int = 20
    ) -> Dict[str, Any]:
        """分页获取字典数据项"""
        query = db.query(DictionaryData).filter(DictionaryData.is_deleted == False)

        if type_id:
            query = query.filter(DictionaryData.type_id == type_id)
        elif type_code:
            query = query.filter(DictionaryData.type_code == type_code.strip())

        if status is not None:
            query = query.filter(DictionaryData.status == status)

        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter((DictionaryData.label.ilike(kw)) | (DictionaryData.value.ilike(kw)))

        total = query.count()
        items = query.order_by(DictionaryData.sort_order.asc(), DictionaryData.id.asc()).offset((page - 1) * size).limit(size).all()

        res_items = []
        for item in items:
            res_items.append({
                "id": item.id,
                "type_id": item.type_id,
                "type_code": item.type_code,
                "type_name": item.dictionary_type.name if item.dictionary_type else "",
                "parent_id": item.parent_id,
                "label": item.label,
                "value": item.value,
                "css_tag": item.css_tag or "default",
                "sort_order": item.sort_order,
                "status": item.status,
                "is_default": item.is_default,
                "notes": item.notes,
                "created_at": item.created_at,
                "updated_at": item.updated_at
            })

        return {
            "items": res_items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def get_data_tree(db: Session, type_id: Optional[int] = None, type_code: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取多级树形字典数据项结构"""
        query = db.query(DictionaryData).filter(DictionaryData.is_deleted == False)
        if type_id:
            query = query.filter(DictionaryData.type_id == type_id)
        elif type_code:
            query = query.filter(DictionaryData.type_code == type_code.strip())

        items = query.order_by(DictionaryData.sort_order.asc(), DictionaryData.id.asc()).all()

        node_map = {}
        for item in items:
            node_map[item.id] = {
                "id": item.id,
                "type_id": item.type_id,
                "type_code": item.type_code,
                "type_name": item.dictionary_type.name if item.dictionary_type else "",
                "parent_id": item.parent_id,
                "label": item.label,
                "value": item.value,
                "css_tag": item.css_tag or "default",
                "sort_order": item.sort_order,
                "status": item.status,
                "is_default": item.is_default,
                "notes": item.notes,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
                "children": []
            }

        tree: List[Dict[str, Any]] = []
        for _iid, node in node_map.items():
            pid = node["parent_id"]
            if pid and pid in node_map:
                node_map[pid]["children"].append(node)
            else:
                tree.append(node)

        return tree

    @staticmethod
    def create_data(db: Session, data: DictionaryDataCreate) -> DictionaryData:
        """新建字典数据项"""
        # 获取所属类型
        dt = db.query(DictionaryType).filter(DictionaryType.id == data.type_id, DictionaryType.is_deleted == False).first()
        if not dt:
            raise ValueError("指定的字典类型不存在")

        # 检查同一字典下 value 唯一性
        exists = db.query(DictionaryData).filter(
            DictionaryData.type_id == data.type_id,
            DictionaryData.value == data.value.strip(),
            DictionaryData.is_deleted == False
        ).first()
        if exists:
            raise ValueError(f"该字典下已存在键值 [{data.value}]")

        # 如果设为默认值，取消该字典其他默认值
        if data.is_default:
            db.query(DictionaryData).filter(
                DictionaryData.type_id == data.type_id,
                DictionaryData.is_deleted == False
            ).update({DictionaryData.is_default: False})

        item = DictionaryData(
            type_id=data.type_id,
            type_code=dt.code,
            parent_id=data.parent_id,
            label=data.label.strip(),
            value=data.value.strip(),
            css_tag=data.css_tag or "default",
            sort_order=data.sort_order or 0,
            status=data.status if data.status is not None else 1,
            is_default=bool(data.is_default),
            notes=data.notes
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    @staticmethod
    def update_data(db: Session, data_id: int, data: DictionaryDataUpdate) -> DictionaryData:
        """修改字典数据项"""
        item = db.query(DictionaryData).filter(DictionaryData.id == data_id, DictionaryData.is_deleted == False).first()
        if not item:
            raise ValueError("字典数据项不存在")

        if data.value and data.value.strip() != item.value:
            exists = db.query(DictionaryData).filter(
                DictionaryData.type_id == item.type_id,
                DictionaryData.value == data.value.strip(),
                DictionaryData.id != data_id,
                DictionaryData.is_deleted == False
            ).first()
            if exists:
                raise ValueError(f"该字典下已存在键值 [{data.value}]")

        if data.is_default:
            db.query(DictionaryData).filter(
                DictionaryData.type_id == item.type_id,
                DictionaryData.id != data_id,
                DictionaryData.is_deleted == False
            ).update({DictionaryData.is_default: False})

        update_dict = data.model_dump(exclude_unset=True)
        for k, v in update_dict.items():
            setattr(item, k, v)

        db.commit()
        db.refresh(item)
        return item

    @staticmethod
    def delete_data(db: Session, data_id: int) -> bool:
        """软删除字典数据项"""
        item = db.query(DictionaryData).filter(DictionaryData.id == data_id, DictionaryData.is_deleted == False).first()
        if not item:
            raise ValueError("字典数据项不存在")
        item.is_deleted = True
        db.commit()
        return True

    # ==================== 3. 业务快捷下拉获取 ====================
    @staticmethod
    def get_options_by_type_code(db: Session, type_code: str) -> List[DictionaryOptionItem]:
        """根据字典编码获取启用的字典项列表 (供全系统下拉 Select 组件秒级渲染)"""
        items = db.query(DictionaryData).filter(
            DictionaryData.type_code == type_code.strip(),
            DictionaryData.status == 1,
            DictionaryData.is_deleted == False
        ).order_by(DictionaryData.sort_order.asc(), DictionaryData.id.asc()).all()

        return [
            DictionaryOptionItem(
                label=item.label,
                value=item.value,
                css_tag=item.css_tag or "default",
                is_default=item.is_default,
                sort_order=item.sort_order,
                notes=item.notes
            ) for item in items
        ]

    @staticmethod
    def batch_get_options(db: Session, type_codes: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """批量获取多个字典的下拉选项列表"""
        clean_codes = [c.strip() for c in type_codes if c.strip()]
        if not clean_codes:
            return {}

        items = db.query(DictionaryData).filter(
            DictionaryData.type_code.in_(clean_codes),
            DictionaryData.status == 1,
            DictionaryData.is_deleted == False
        ).order_by(DictionaryData.sort_order.asc(), DictionaryData.id.asc()).all()

        result: Dict[str, List[Dict[str, Any]]] = {c: [] for c in clean_codes}
        for item in items:
            result[item.type_code].append({
                "label": item.label,
                "value": item.value,
                "css_tag": item.css_tag or "default",
                "is_default": item.is_default,
                "sort_order": item.sort_order,
                "notes": item.notes
            })
        return result

    # ==================== 4. 制造系统预置默认核心字典初始化 ====================
    @staticmethod
    def init_default_dictionaries(db: Session, force_refresh: bool = False):
        """初始化制造管理系统高频核心业务数据字典"""
        if db.query(DictionaryType).count() > 0 and not force_refresh:
            return

        if force_refresh:
            print("正在重置制造管理系统数据字典...")
            db.query(DictionaryData).delete()
            db.query(DictionaryType).delete()
            db.commit()

        print("开始播种制造管理系统标准数据字典...")

        # 1. 基础平台字典分类
        cat_base = DictionaryType(name="基础平台底座", code="cat_base_platform", is_tree=False, sort_order=10, notes="组织、用户、系统通用字典")
        cat_plm = DictionaryType(name="PLM 研发工程", code="cat_plm_module", is_tree=False, sort_order=20, notes="物料图号、BOM分类字典")
        cat_erp = DictionaryType(name="ERP 计划采购", code="cat_erp_module", is_tree=False, sort_order=30, notes="项目类型、订单类别字典")
        cat_mes = DictionaryType(name="MES 车间质检", code="cat_mes_module", is_tree=False, sort_order=40, notes="工单优先级、检测判定字典")

        db.add_all([cat_base, cat_plm, cat_erp, cat_mes])
        db.flush()

        # 2. 具体字典类型与字典项定义
        dicts = [
            # 2.1 用户性别
            {
                "type": DictionaryType(parent_id=cat_base.id, name="用户性别", code="sys_gender", is_tree=False, sort_order=1),
                "items": [
                    {"label": "男", "value": "1", "css_tag": "primary", "sort_order": 1, "is_default": True},
                    {"label": "女", "value": "2", "css_tag": "danger", "sort_order": 2},
                    {"label": "未知", "value": "0", "css_tag": "info", "sort_order": 3},
                ]
            },
            # 2.2 组织分类
            {
                "type": DictionaryType(parent_id=cat_base.id, name="组织架构分类", code="org_category", is_tree=False, sort_order=2),
                "items": [
                    {"label": "公司/集团", "value": "COMPANY", "css_tag": "primary", "sort_order": 1},
                    {"label": "职能部门", "value": "DEPARTMENT", "css_tag": "info", "sort_order": 2},
                    {"label": "生产车间", "value": "WORKSHOP", "css_tag": "success", "sort_order": 3},
                    {"label": "工位班组", "value": "TEAM", "css_tag": "warning", "sort_order": 4},
                ]
            },
            # 2.3 岗位类别
            {
                "type": DictionaryType(parent_id=cat_base.id, name="岗位类别字典", code="position_category", is_tree=False, sort_order=3),
                "items": [
                    {"label": "高管类", "value": "高管类", "css_tag": "danger", "sort_order": 1},
                    {"label": "技术类", "value": "技术类", "css_tag": "primary", "sort_order": 2},
                    {"label": "生产类", "value": "生产类", "css_tag": "success", "sort_order": 3},
                    {"label": "质检类", "value": "质检类", "css_tag": "warning", "sort_order": 4},
                    {"label": "职能类", "value": "职能类", "css_tag": "info", "sort_order": 5},
                ]
            },
            # 2.4 PLM 物料类型
            {
                "type": DictionaryType(parent_id=cat_plm.id, name="物料属性类别", code="plm_material_type", is_tree=False, sort_order=1),
                "items": [
                    {"label": "自制件", "value": "MADE_IN_HOUSE", "css_tag": "success", "sort_order": 1},
                    {"label": "外购件", "value": "PURCHASED", "css_tag": "primary", "sort_order": 2},
                    {"label": "委外加工件", "value": "OUTSOURCED", "css_tag": "warning", "sort_order": 3},
                    {"label": "标准紧固件", "value": "STANDARD", "css_tag": "info", "sort_order": 4},
                ]
            },
            # 2.5 常用计量单位
            {
                "type": DictionaryType(parent_id=cat_plm.id, name="计量单位", code="sys_unit", is_tree=False, sort_order=2),
                "items": [
                    {"label": "台", "value": "台", "css_tag": "primary", "sort_order": 1, "is_default": True},
                    {"label": "套", "value": "套", "css_tag": "primary", "sort_order": 2},
                    {"label": "件", "value": "件", "css_tag": "primary", "sort_order": 3},
                    {"label": "个", "value": "个", "css_tag": "primary", "sort_order": 4},
                    {"label": "kg", "value": "kg", "css_tag": "success", "sort_order": 5},
                    {"label": "m", "value": "m", "css_tag": "info", "sort_order": 6},
                    {"label": "MPa", "value": "MPa", "css_tag": "danger", "sort_order": 7},
                    {"label": "bar", "value": "bar", "css_tag": "warning", "sort_order": 8},
                ]
            },
            # 2.6 MES 工单优先级
            {
                "type": DictionaryType(parent_id=cat_mes.id, name="生产工单优先级", code="mes_order_priority", is_tree=False, sort_order=1),
                "items": [
                    {"label": "普通", "value": "NORMAL", "css_tag": "info", "sort_order": 1, "is_default": True},
                    {"label": "急件", "value": "URGENT", "css_tag": "warning", "sort_order": 2},
                    {"label": "特急 (停线催产)", "value": "CRITICAL", "css_tag": "danger", "sort_order": 3},
                ]
            },
            # 2.7 打压检测结论
            {
                "type": DictionaryType(parent_id=cat_mes.id, name="打压质检判定结论", code="mes_test_result", is_tree=False, sort_order=2),
                "items": [
                    {"label": "合格 (Pass)", "value": "PASS", "css_tag": "success", "sort_order": 1, "is_default": True},
                    {"label": "不合格 (Fail)", "value": "FAIL", "css_tag": "danger", "sort_order": 2},
                    {"label": "待复测 (Retest)", "value": "RETEST", "css_tag": "warning", "sort_order": 3},
                ]
            }
        ]

        for d in dicts:
            dt_obj = d["type"]
            db.add(dt_obj)
            db.flush()
            for item in d["items"]:
                db.add(DictionaryData(
                    type_id=dt_obj.id,
                    type_code=dt_obj.code,
                    label=item["label"],
                    value=item["value"],
                    css_tag=item.get("css_tag", "default"),
                    sort_order=item.get("sort_order", 0),
                    is_default=item.get("is_default", False),
                    status=1
                ))

        db.commit()
        print("制造管理系统预置标准数据字典初始化完成！")


dictionary_service = DictionaryService()
