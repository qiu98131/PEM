import re
import unicodedata
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.dictionary import DictionaryData, DictionaryType
from app.models.material import Material, MaterialCategory


def to_half_width(text: str) -> str:
    """全角字符转半角字符并归一化特殊标点符号"""
    if not text:
        return ""
    norm = unicodedata.normalize('NFKC', text)
    replacements = {
        '×': 'X',  # U+00D7 乘号 -> 字母X
        '✕': 'X',  # U+2715
        '✖': 'X',  # U+2716
        '－': '-',  # 全角减号
        '—': '-',  # 破折号
        '．': '.',  # 全角点
        '。': '.',  # 句号误输
        '（': '(',  # 全角左括号
        '）': ')',  # 全角右括号
        '／': '/',  # 全角斜杠
    }
    for k, v in replacements.items():
        norm = norm.replace(k, v)
    return norm


def normalize_code(code: str) -> str:
    """
    规范化物料编码 (规则 4.1(1) 与 6(1))
    - 全角转半角 (含 × -> X, 全角标点转换)
    - 去除所有空白字符
    - 字母统一大写
    - 斜杠 '/' 转换为 '-'，用于系统去重比对、文件安全命名与检索场景
    """
    if not code:
        return ""
    cleaned = to_half_width(code.strip().upper())
    # 去除所有中间与首尾空白字符
    cleaned = re.sub(r"\s+", "", cleaned)
    # 斜杠转横杠
    return cleaned.replace("/", "-")


def check_code_unique(db: Session, code: str, current_item_id: Optional[int] = None) -> Tuple[bool, str]:
    """
    编码全局唯一性校验 (规则 2(1) 与 6(1))
    校验范围包含已停用 (status=0) 和软删除 (is_deleted=True) 档案。
    比对维度同时覆盖原始 code 与规范化 norm_code。
    """
    raw_code = code.strip()
    norm = normalize_code(raw_code)

    query = db.query(Material).filter(
        or_(
            Material.code == raw_code,
            Material.norm_code == norm,
            Material.code == norm
        )
    )
    if current_item_id:
        query = query.filter(Material.id != current_item_id)

    conflict = query.first()
    if conflict:
        del_status = "已软删除档案" if conflict.is_deleted else ("已停用档案" if conflict.status == 0 else "有效档案")
        return False, f"编码冲突：系统中已存在相同或等效编码 [{conflict.code}] (名称: {conflict.name}, 状态: {del_status})，禁止重复创建！"
    return True, ""


def init_plm_dictionaries(db: Session) -> None:
    """初始化 PLM 独立部件族与标准件字典"""
    dict_configs = [
        {
            "code": "plm_part_family",
            "name": "PLM常用独立部件族",
            "notes": "机械产品中具有独立代号的共用部件族库 (规则 4.1(5))",
            "items": [
                {"label": "ZF - 阀组总成 (相对0级)", "value": "ZF", "sort_order": 10},
                {"label": "QF - 各规格安全阀/阀组 (相对0级)", "value": "QF", "sort_order": 20},
                {"label": "MF - 密封组件/填料箱 (相对0级)", "value": "MF", "sort_order": 30},
                {"label": "AQF - 安全阀总成 (相对0级)", "value": "AQF", "sort_order": 40},
                {"label": "GAQF - 高压安全阀 (相对0级)", "value": "GAQF", "sort_order": 50},
                {"label": "SYL - 水压试验管路附件 (相对0级)", "value": "SYL", "sort_order": 60},
                {"label": "SCB - 手摇泵/辅助部件", "value": "SCB", "sort_order": 70},
                {"label": "KZFH - 控制阀盒部件", "value": "KZFH", "sort_order": 80},
            ]
        },
        {
            "code": "plm_standard_grade",
            "name": "PLM标准件性能等级",
            "notes": "标准件编码三段式性能等级后缀码 (规则 4.3(3))",
            "items": [
                {"label": "8.8 - 8.8级高强钢", "value": "8.8", "sort_order": 10},
                {"label": "10.9 - 10.9级高强钢", "value": "10.9", "sort_order": 20},
                {"label": "12.9 - 12.9级合金钢", "value": "12.9", "sort_order": 30},
                {"label": "A2-70 - 304奥氏体不锈钢", "value": "A2-70", "sort_order": 40},
                {"label": "A4-80 - 316奥氏体不锈钢", "value": "A4-80", "sort_order": 50},
                {"label": "45 - 45#优质碳素结构钢", "value": "45", "sort_order": 60},
                {"label": "4 - 4级螺母 (GB/T 3098.2)", "value": "4", "sort_order": 70},
                {"label": "5 - 5级螺母 (GB/T 3098.2)", "value": "5", "sort_order": 80},
                {"label": "6 - 6级螺母 (GB/T 3098.2)", "value": "6", "sort_order": 90},
                {"label": "8 - 8级螺母 (GB/T 3098.2)", "value": "8", "sort_order": 100},
                {"label": "10 - 10级螺母 (GB/T 3098.2)", "value": "10", "sort_order": 110},
                {"label": "12 - 12级螺母 (GB/T 3098.2)", "value": "12", "sort_order": 120},
                {"label": "4.8 - 4.8级普通螺栓 (GB/T 3098.1)", "value": "4.8", "sort_order": 130},
                {"label": "0.4 - 0.4级压力表精度", "value": "0.4", "sort_order": 140},
                {"label": "1.6 - 1.6级压力表精度", "value": "1.6", "sort_order": 150},
                {"label": "2.5 - 2.5级压力表精度", "value": "2.5", "sort_order": 160},
            ]
        },
        {
            "code": "plm_standard_material",
            "name": "PLM标准件材质后缀",
            "notes": "标准件密封圈/垫圈材质后缀字典 (规则 4.3(3))",
            "items": [
                {"label": "NBR - 丁腈橡胶 (耐油橡胶)", "value": "NBR", "sort_order": 10},
                {"label": "FKM - 氟橡胶 (耐高温强酸)", "value": "FKM", "sort_order": 20},
                {"label": "PTFE - 聚四氟乙烯 (耐腐蚀垫片)", "value": "PTFE", "sort_order": 30},
                {"label": "EPDM - 三元乙丙橡胶", "value": "EPDM", "sort_order": 40},
                {"label": "65Mn - 65Mn弹簧钢", "value": "65Mn", "sort_order": 50},
                {"label": "304 - 304不锈钢", "value": "304", "sort_order": 60},
                {"label": "316L - 316L超低碳不锈钢", "value": "316L", "sort_order": 70},
            ]
        }
    ]

    for cfg in dict_configs:
        dtype = db.query(DictionaryType).filter(
            DictionaryType.code == cfg["code"],
            DictionaryType.is_deleted == False
        ).first()
        if not dtype:
            dtype = DictionaryType(
                name=cfg["name"],
                code=cfg["code"],
                is_tree=False,
                sort_order=50,
                status=1,
                notes=cfg["notes"],
                created_by="system"
            )
            db.add(dtype)
            db.flush()

        for it in cfg["items"]:
            existing = db.query(DictionaryData).filter(
                DictionaryData.type_id == dtype.id,
                DictionaryData.value == it["value"]
            ).first()
            if existing:
                if existing.is_deleted or existing.status != 1:
                    existing.is_deleted = False
                    existing.status = 1
                    existing.label = it["label"]
                    existing.sort_order = it["sort_order"]
            else:
                ditem = DictionaryData(
                    type_id=dtype.id,
                    type_code=cfg["code"],
                    label=it["label"],
                    value=it["value"],
                    sort_order=it["sort_order"],
                    status=1,
                    created_by="system"
                )
                db.add(ditem)
    db.commit()


def get_registered_part_families(db: Session) -> List[Dict[str, str]]:
    """获取系统已维护的常用独立部件族字典 (规则 4.1(5) 专属字典)"""
    dict_type = db.query(DictionaryType).filter(
        DictionaryType.code == "plm_part_family",
        DictionaryType.is_deleted == False
    ).first()
    if not dict_type:
        init_plm_dictionaries(db)
        dict_type = db.query(DictionaryType).filter(
            DictionaryType.code == "plm_part_family",
            DictionaryType.is_deleted == False
        ).first()

    items = db.query(DictionaryData).filter(
        DictionaryData.type_id == dict_type.id,
        DictionaryData.is_deleted == False,
        DictionaryData.status == 1
    ).order_by(DictionaryData.sort_order.asc()).all() if dict_type else []

    if len(items) < 8:
        init_plm_dictionaries(db)
        items = db.query(DictionaryData).filter(
            DictionaryData.type_id == dict_type.id,
            DictionaryData.is_deleted == False,
            DictionaryData.status == 1
        ).order_by(DictionaryData.sort_order.asc()).all() if dict_type else []

    return [{"code": item.value.upper(), "label": item.label} for item in items]


def get_registered_standard_suffixes(db: Session) -> Set[str]:
    """
    获取系统中注册的标准件性能等级与材质后缀字典 (规则 4.3(3))
    包含 plm_standard_grade 与 plm_standard_material 两本字典
    """
    grade_type = db.query(DictionaryType).filter(
        DictionaryType.code == "plm_standard_grade",
        DictionaryType.is_deleted == False
    ).first()
    mat_type = db.query(DictionaryType).filter(
        DictionaryType.code == "plm_standard_material",
        DictionaryType.is_deleted == False
    ).first()

    if not grade_type or not mat_type:
        init_plm_dictionaries(db)
        grade_type = db.query(DictionaryType).filter(
            DictionaryType.code == "plm_standard_grade",
            DictionaryType.is_deleted == False
        ).first()
        mat_type = db.query(DictionaryType).filter(
            DictionaryType.code == "plm_standard_material",
            DictionaryType.is_deleted == False
        ).first()

    suffixes: Set[str] = set()
    type_ids = []
    if grade_type:
        type_ids.append(grade_type.id)
    if mat_type:
        type_ids.append(mat_type.id)

    if type_ids:
        items = db.query(DictionaryData.value).filter(
            DictionaryData.type_id.in_(type_ids),
            DictionaryData.is_deleted == False,
            DictionaryData.status == 1
        ).all()
        for (v,) in items:
            if v:
                suffixes.add(v.strip().upper())

    return suffixes


def parse_and_validate_pump_model(raw_code: str) -> Tuple[bool, str, Dict[str, Any]]:
    """
    成品(CP)型号解析与物理一致性核验 (规则 3.1 & 行业标准)：
    1. 标准泵型号结构: {系列代号}{功率代号}-{公称流量}/{额定压力}
       例如: JT75-120/70, 3DY750-120/70, 3DY60-30/16
    2. 功率×10 智能换算与识别:
       若功率代号为 >= 100 且能被 10 整除 (如 750)，标称电机功率为 75kW；
       若直接为 < 100 (如 75, 60)，标称电机功率为 75kW, 60kW。
    3. 水力物理一致性校验:
       水力有效功率 N_e = (P[MPa] * Q[L/min]) / 60 (kW)
       必须满足 N_e <= N_motor * 1.05 (电机额定功率须覆盖水力有效负荷)
    4. 专机订单型号: T{5位流水}[-{2位批次}]，如 T12345, T12345-01
    5. 杜绝任意命名静默放行。
    """
    clean = to_half_width(raw_code.strip().upper())
    meta: Dict[str, Any] = {}

    # 1. 专机/非标成台订单型号匹配：支持裸作业号 / 台序后缀 / 作业号-基准成台编号 / 台序后缀 (如 -02)
    #    规则 V1.3：T/P + 5位流水，如 T26012, T26012-01, T26012-3DY400-60, T26012-3DY400-60-02, P26012-3DY400-60
    m_order = re.match(r"^([TP]\d{5})(?:-(?P<tail>.+))?$", clean)
    if m_order:
        meta["type"] = "CUSTOM_ORDER_MODEL"
        meta["order_no"] = m_order.group(1)
        tail = m_order.group("tail") or ""
        if tail:
            if re.match(r"^\d{2}$", tail):
                meta["unit_no"] = tail
                base_model = ""
            elif "-" in tail and re.search(r"-\d{2}$", tail):
                parts = tail.rsplit("-", 1)
                if len(parts) == 2 and parts[1].isdigit() and len(parts[1]) == 2 and ("-" in parts[0] or "/" in parts[0] or "." in parts[0]):
                    base_model = parts[0]
                    meta["unit_no"] = parts[1]
                else:
                    base_model = tail
            else:
                base_model = tail

            if base_model:
                meta["base_model"] = base_model
                if "/" in base_model:
                    ok_base, msg_base, b_meta = parse_and_validate_pump_model(base_model)
                    if not ok_base:
                        return False, f"专机订单成品 [{raw_code}] 的基准型号核验失败：{msg_base}", meta
                    meta["base_nominal_motor_power_kw"] = b_meta.get("nominal_motor_power_kw")
                    meta["base_hydraulic_power_kw"] = b_meta.get("hydraulic_power_kw")
        return True, "", meta

    # 2. 标准往复泵型号匹配: (系列前缀)(功率数字)-(流量)/(压力)
    # 系列前缀以字母结尾 (如 JT, 3DY, CZS)，紧随其后的数字必定为功率 (如 75, 750)
    pattern = re.compile(r"^([0-9]*[A-Z]+)(\d+)?-(\d+(?:\.\d+)?)\/(\d+(?:\.\d+)?)$")
    m = pattern.match(clean)
    if not m:
        return False, (
            f"成品(CP)编码 [{raw_code}] 不符合标准型号规范 (格式: {{系列代号}}{{功率}}-{{流量}}/{{压力}}，"
            f"如 JT75-120/70、3DY750-120/70) 或专机订单号格式 (如 T12345、T12345-01)，禁止任意命名建档！"
        ), meta

    series, power_str, flow_str, press_str = m.groups()
    try:
        flow = float(flow_str)
        pressure = float(press_str)
    except ValueError:
        return False, f"成品编码 [{raw_code}] 中流量或压力参数无法解析为有效数值", meta

    if flow <= 0 or pressure <= 0:
        return False, f"成品编码 [{raw_code}] 参数非法：公称流量与额定压力必须大于0", meta

    # 计算水力功率 (有效功率) N_e = (P[MPa] * Q[L/min]) / 60 [kW]
    hydraulic_power = (pressure * flow) / 60.0

    meta["type"] = "STANDARD_MODEL"
    meta["series"] = series
    meta["flow_l_min"] = flow
    meta["pressure_mpa"] = pressure
    meta["hydraulic_power_kw"] = round(hydraulic_power, 2)

    # 功率×10折算与水力一致性核算
    if power_str:
        raw_power_num = float(power_str)
        if raw_power_num >= 100 and raw_power_num % 10 == 0:
            nominal_motor_power = raw_power_num / 10.0
        else:
            nominal_motor_power = raw_power_num

        meta["nominal_motor_power_kw"] = nominal_motor_power

        # 物理一致性：有效水力功率不得显著超过电机额定功率
        if hydraulic_power > nominal_motor_power * 1.05:
            return False, (
                f"成品型号 [{raw_code}] 参数物理矛盾：额定压力 {pressure}MPa 与流量 {flow}L/min "
                f"计算所得水力有效功率为 {hydraulic_power:.2f}kW，已显著超过标称电机功率 {nominal_motor_power:.1f}kW！"
                f"请核实功率×10、流量或压力参数一致性。"
            ), meta

    return True, "", meta


def validate_item_code(db: Session, code: str, category: str) -> Tuple[bool, str, Dict[str, Any]]:
    """
    按物料分类校验编码结构规则 (对标第四次送审稿)
    返回: (is_valid, error_msg, parsed_meta)
    """
    raw = code.strip()
    norm = normalize_code(raw)
    meta: Dict[str, Any] = {"code": raw, "norm_code": norm}

    # 1. 系列总图标识卡控 (规则 3.1注二 / 4.1(2))
    # 无论是 CP、BJ 还是其他分类，*.0 结构 (含带规格后缀的 *.0-H) 严禁直接建档为物料
    # （仅允许注册在字典中的常用独立部件族作为 BJ）
    m_total = re.match(r"^([A-Z0-9]+)\.0(?:-[A-Z0-9]+(?:\.[0-9]+)?)?$", raw)
    if m_total:
        prefix = m_total.group(1).upper()
        registered_families = {item["code"] for item in get_registered_part_families(db)}
        if category == MaterialCategory.BJ.value and prefix in registered_families:
            meta["type"] = "PART_FAMILY_ASSEMBLY"
            return True, "", meta

        return False, (
            f"根据编码规则 3.1 注二：[{raw}] 为系列共用总图与典型结构 BOM 标识，归图文档与 BOM 模板体系，"
            f"禁止建档为成品物料，严禁建档为物料档案（包含成品与部件）！"
            f"若需建部件请使用具体部件分号（如 {prefix}.1 或 {prefix}.1-H）；若需生成整机请使用铭牌型号（如 {prefix}-120/70）或专机订单号。"
        ), meta

    # 2. 成品型号校验 (CP) - 杜绝静默放行，必须严格解析
    if category == MaterialCategory.CP.value:
        is_ok, msg, p_meta = parse_and_validate_pump_model(raw)
        meta.update(p_meta)
        if not is_ok:
            return False, msg, meta
        return True, "", meta

    # 3. 部件装配校验 (BJ)
    # 规则 4.1(3)：部件 = {系列代号}.{层级序号}[-{规格后缀}]
    #   - 层级序号自 1 起顺序编号，子部件继续以点分层 (JT75.1 -> JT75.1.1 -> JT75.1.3.1)；
    #   - 规格后缀以 "-" 连接，如 JT75.1-H (高速)、JT75.2.1-31.5 (压力31.5MPa)；
    #   - 规格后缀须含字母或小数点：纯整数 -N 为零件序号命名空间 (属自制件 LJ)，予以拦截。
    elif category == MaterialCategory.BJ.value:
        m = re.match(r"^([A-Z0-9]+(?:\.[0-9]+)+)(?:-([A-Z0-9]+(?:\.[0-9]+)?))?$", raw)
        if not m:
            return False, f"部件编码 [{raw}] 不符合点分层级规范 (示例: JT75.1, JT75.1.1, JT75.1-H, JT75.2.1-31.5, 独立部件族 ZF.0)", meta
        spec_suffix = m.group(2)
        if spec_suffix and re.match(r"^[0-9]+$", spec_suffix):
            return False, (
                f"部件编码 [{raw}] 的后缀 [-{spec_suffix}] 为纯整数，与零件序号命名空间冲突！"
                f"纯整数 -N 是自制件(LJ)零件序号 (如 JT75.1-1)；"
                f"部件规格后缀须含字母或小数点 (如 JT75.1-H 高速、JT75.2.1-31.5 压力31.5MPa)。"
            ), meta
        meta["type"] = "ASSEMBLY"
        if spec_suffix:
            meta["spec_suffix"] = spec_suffix
        return True, "", meta

    # 4. 自制件/零件校验 (LJ)
    # 规则 4.1(4)：自制件 = {所属部件代号}-{零件序号}[M]
    #   坯料在零件编码后增加 M，如 JT75.1-1M (机身75的毛坯/铸件)，M 前编码即所属零件代号。
    elif category == MaterialCategory.LJ.value:
        m_custom = re.match(r"^([TP]\d{5})-(.+)$", raw)
        if m_custom:
            is_blank = bool(re.search(r"\dM$", m_custom.group(2)))
            meta["type"] = "BLANK_STOCK" if is_blank else "CUSTOM_SELF_MADE"
            meta["order_no"] = m_custom.group(1)
            meta["base_part_code"] = m_custom.group(2)[:-1] if is_blank else m_custom.group(2)
            return True, "", meta

        blank_m = re.match(r"^([A-Z0-9]+(?:\.[0-9]+)*-[0-9]+)M$", raw)
        if blank_m:
            meta["type"] = "BLANK_STOCK"
            meta["part_code"] = blank_m.group(1)
            return True, "", meta
        if not re.match(r"^[A-Z0-9]+(?:\.[0-9]+)*-[0-9]+[A-Za-z0-9]*$", raw):
            if "-" not in raw:
                return False, (
                    f"自制件编码 [{raw}] 建议采用 '{{所属部件代号}}-{{零件序号}}' 结构 (如 JT75.1-1, JT75.1.1-2)；"
                    f"坯料编码在零件编码后加 M (如 JT75.1-1M)"
                ), meta
        return True, "", meta

    # 5. 外购件校验 (WG)
    elif category == MaterialCategory.WG.value:
        if re.match(r"^WG-\d{5}$", raw):
            meta["type"] = "SERIAL_PURCHASED"
            return True, "", meta
        meta["type"] = "VENDOR_PART"
        return True, "", meta

    # 6. 标准件校验 (BZ) - 强字典管控
    elif category == MaterialCategory.BZ.value:
        if "/" in raw or " " in raw:
            return False, f"标准件编码 [{raw}] 不应包含空格或斜杠，请使用标准规范化三段式 (如 GBT70.1-M6X10-8.8)", meta
        parts = raw.split("-")
        if len(parts) < 3:
            return False, f"标准件编码 [{raw}] 必须包含 '标准号-规格-材质/性能等级后缀' 三段式结构 (如 GBT70.1-M6X10-8.8, GB1235-76-80X2.4-NBR)", meta

        suffix = parts[-1].strip().upper()
        allowed_suffixes = get_registered_standard_suffixes(db)
        if suffix not in allowed_suffixes:
            return False, (
                f"标准件编码 [{raw}] 后缀码 [{suffix}] 未在受控字典中注册！"
                f"性能等级请参考 plm_standard_grade (如 8.8, 10.9, 12.9, A2-70, A4-80, 45 等)；"
                f"材质后缀请参考 plm_standard_material (如 NBR, FKM, PTFE, EPDM, 65Mn, 304, 316L 等)。"
            ), meta
        return True, "", meta

    # 7. 非标临时件校验 (LS) —— 订单/非标作业专用零部件为成本核算建档
    #   结构: {作业号T/P+5位}-{原始代号}[M]，末尾 M 表示毛坯 (规则 4.5 增补)
    #   原始代号部分须本身为合法部件(JT75.1)、零件(JT75.1-1)或产品/总成。
    elif category == MaterialCategory.LS.value:
        m = re.match(r"^([TP]\d{5})-(.+)$", raw)
        if not m:
            return False, (
                f"非标临时件(LS)编码 [{raw}] 须采用 '非标作业号-原始代号' 结构 "
                f"(如 T26012-JT75.1-1，毛坯在末尾加 M 如 T26012-JT75.1-1M，配件如 P26012-JT75.1-1)"
            ), meta
        order_no, inner = m.group(1), m.group(2)
        meta["order_no"] = order_no
        # 封堵把系列总图/典型结构 (*.0) 借临时件名义建档
        if re.match(r"^[A-Z0-9]+\.0(?:-[A-Z0-9.]+)?$", inner):
            return False, (
                f"非标临时件编码 [{raw}] 的原始代号 [{inner}] 为系列总图/典型结构标识，"
                f"归图文档与 BOM 模板体系，禁止建档为物料！"
            ), meta
        is_blank = bool(re.search(r"\dM$", inner))
        core = inner[:-1] if is_blank else inner
        part_ok = re.match(r"^[A-Z0-9]+(?:\.[0-9]+)+-[0-9]+[A-Za-z0-9]*$", core)
        asm_ok = re.match(r"^[A-Z0-9]+(?:\.[0-9]+)+$", core)
        model_ok = re.match(r"^[A-Z0-9]+-[A-Z0-9.\/]+$", core)
        single_part_ok = re.match(r"^[A-Z0-9.\-_]+$", core)
        if not (part_ok or asm_ok or model_ok or single_part_ok):
            return False, (
                f"非标临时件编码 [{raw}] 的原始代号部分 [{core}] 非法："
                f"应为合法部件代号 (如 JT75.1) 或零件代号 (如 JT75.1-1)"
            ), meta
        meta["type"] = "BLANK_STOCK" if is_blank else "TEMPORARY_PART"
        meta["base_part_code"] = core
        return True, "", meta

    return True, "", meta


def generate_next_purchased_code(db: Session) -> str:
    """
    自动生成下一个外购件 5 位流水号 (规则 4.2(3))
    格式: WG-{5位流水号}，如 WG-00001
    """
    items = db.query(Material.code).filter(
        Material.code.like("WG-%")
    ).all()

    max_seq = 0
    pattern = re.compile(r"^WG-(\d{5})$")
    for (code_val,) in items:
        if code_val:
            m = pattern.match(code_val.strip())
            if m:
                seq = int(m.group(1))
                if seq > max_seq:
                    max_seq = seq

    next_seq = max_seq + 1
    return f"WG-{next_seq:05d}"


def format_standard_part_code(std_no: str, spec: str, grade_or_material: str) -> str:
    """
    拼装标准件三段式规范编码 (规则 4.3)
    去除标准号中的斜杠与空格，如 GB/T 70.1 -> GBT70.1
    """
    clean_std = to_half_width(std_no.strip()).replace("/", "").replace(" ", "").upper()
    clean_spec = to_half_width(spec.strip()).replace(" ", "").upper()
    clean_suffix = to_half_width(grade_or_material.strip()).replace(" ", "").upper()
    return f"{clean_std}-{clean_spec}-{clean_suffix}"


# 别名兼容
validate_material_code = validate_item_code
