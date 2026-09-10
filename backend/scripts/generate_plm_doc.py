"""生成 GB/T 8567-2006 规范的《制造管理系统（PLM）子系统模块设计说明书V1.1》 Word 与 Markdown 文档"""
import os

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor


def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def format_table(table, col_widths, header_bg="1F497D", stripe=True):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # 标题行
    for i, cell in enumerate(table.rows[0].cells):
        set_cell_background(cell, header_bg)
        set_cell_margins(cell, top=140, bottom=140, left=150, right=150)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.bold = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(255, 255, 255)
    # 数据行
    for r_idx, row in enumerate(table.rows[1:], start=1):
        bg = "F2F5F9" if (stripe and r_idx % 2 == 0) else "FFFFFF"
        for c_idx, cell in enumerate(row.cells):
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
                    r.font.color.rgb = RGBColor(51, 51, 51)
    # 设置列宽
    for row in table.rows:
        for i, w in enumerate(col_widths):
            if i < len(row.cells):
                row.cells[i].width = Inches(w)

def add_custom_heading(doc, text, level):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.keep_with_next = True
    r = h.runs[0]
    if level == 1:
        h.paragraph_format.space_before = Pt(18)
        h.paragraph_format.space_after = Pt(8)
        r.font.size = Pt(16)
        r.font.color.rgb = RGBColor(31, 73, 125) # 工业深蓝
        r.font.bold = True
    elif level == 2:
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
        r.font.size = Pt(13)
        r.font.color.rgb = RGBColor(54, 96, 146)
        r.font.bold = True
    elif level == 3:
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(4)
        r.font.size = Pt(11)
        r.font.color.rgb = RGBColor(79, 129, 189)
        r.font.bold = True
    return h

def main():
    print("正在构建《制造管理系统（PLM）子系统模块设计说明书V1.1》...")
    doc = Document()
    
    # 页面设置 A4, 边距 2.2 cm
    for s in doc.sections:
        s.top_margin = Inches(0.9)
        s.bottom_margin = Inches(0.9)
        s.left_margin = Inches(0.9)
        s.right_margin = Inches(0.9)

    # 1. 封面 Cover
    p_sec = doc.add_paragraph()
    r_sec = p_sec.add_run("内部受控资料 · 密级：商密(C)")
    r_sec.font.size = Pt(9.5)
    r_sec.font.color.rgb = RGBColor(128, 128, 128)

    for _ in range(4):
        doc.add_paragraph()

    p_title1 = doc.add_paragraph()
    p_title1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p_title1.add_run("制造管理系统（PLM+ERP+MES）")
    r1.font.size = Pt(22)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(31, 73, 125)

    p_title2 = doc.add_paragraph()
    p_title2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p_title2.add_run("PLM 研发工程子系统模块设计说明书")
    r2.font.size = Pt(26)
    r2.font.bold = True
    r2.font.color.rgb = RGBColor(192, 0, 0)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("—— 覆盖物料字典、多级BOM树、图文档CAD、ECN闭环、CAPP工艺路线与机台备件全数字主线")
    r_sub.font.size = Pt(12)
    r_sub.font.color.rgb = RGBColor(89, 89, 89)

    for _ in range(6):
        doc.add_paragraph()

    # 封面元数据表格
    t_meta = doc.add_table(rows=6, cols=2)
    meta_info = [
        ("文 档 编 号：", "MMS-DOC-PLM-2026-003"),
        ("版   本   号：", "V1.3（非标作业号与成本核算主物料深化版）"),
        ("主 导 部 门：", "研发技术中心 / 信息化推进办公室"),
        ("联 合 编 制：", "高压泵研发室、工艺技术科、生产装配部、售后服务科"),
        ("最 近 更 新：", "2026 年 09 月 10 日"),
        ("适 用 范 围：", "全公司研发设计、工艺工程、生产制造、质量检验与后市场配件业务")
    ]
    for i, (k, v) in enumerate(meta_info):
        t_meta.rows[i].cells[0].text = k
        t_meta.rows[i].cells[1].text = v
        t_meta.rows[i].cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        t_meta.rows[i].cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
        t_meta.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True
        t_meta.rows[i].cells[0].paragraphs[0].runs[0].font.size = Pt(10.5)
        t_meta.rows[i].cells[1].paragraphs[0].runs[0].font.size = Pt(10.5)
    format_table(t_meta, [2.5, 4.0], header_bg="FFFFFF", stripe=False)

    doc.add_page_break()

    # 2. 签署栏与修订历史 Sign-off & Revision
    add_custom_heading(doc, "文件签署与会签栏", level=2)
    t_sign = doc.add_table(rows=5, cols=4)
    sign_data = [
        ["签署职责", "签署人", "所属部门 / 职务", "签署意见 / 日期"],
        ["模块设计编制", "PLM 架构团队 / 系统工程师", "研发中心信息化组", "已完成接口、表结构与分包架构设计 2026-09-10"],
        ["研发业务会签", "高压泵主任设计师", "技术研发中心", "符合非标作业号与物料成本归集规范 2026-09-10"],
        ["工艺业务会签", "主管工艺师 / 工艺科长", "制造工艺工程部", "满足 CAPP 路线工序工时与材料消耗定额 2026-09-10"],
        ["总工终审批准", "总工程师 / 技术副总", "总工办", "批准作为 PLM 二期开发与验收基准 2026-09-10"]
    ]
    for r_idx, row in enumerate(sign_data):
        for c_idx, val in enumerate(row):
            t_sign.rows[r_idx].cells[c_idx].text = val
    format_table(t_sign, [1.5, 1.8, 1.8, 1.9], header_bg="1F497D")

    doc.add_paragraph()
    add_custom_heading(doc, "版本修订记录 (Revision History)", level=2)
    t_rev = doc.add_table(rows=5, cols=5)
    rev_data = [
        ["版本号", "修订日期", "修订责任人", "主要修订内容与背景说明", "批准人"],
        ["V1.0", "2026-08-28", "PLM架构组", "初始编制发布，包含物料主数据字典、多级BOM树基础CRUD、图文档管理、基础ECN单据。", "项目负责人"],
        ["V1.1", "2026-09-09", "系统架构组", "1. 全站外键统一为 BigInteger，消除跨表类型风险；\n2. 补齐前端路由 meta.permissions 与 beforeEach 403 鉴权；\n3. 核心视图归位至 views/plm/；\n4. 后端落地 app/plm/ 渐进式分包；\n5. 同步深化功能：CAPP工艺路线、ECN红线比对、超级BOM选配、CAD/3D轻量化圈阅、出厂机台一机一码追溯与维保备件包。", "技术副总"],
        ["V1.2", "2026-09-09", "系统架构组", "图纸三阶段管理与全生命周期协同深化：\n1. 图样阶段模型扩展（定型 STANDARD、临时 TEMPORARY、试制 PROTOTYPE）；\n2. 非标交付封存休眠、同类唤醒再启用与以图改图克隆派生；\n3. 试制试验合格转定型与图物同码闭环挂载。", "技术副总"],
        ["V1.3", "2026-09-10", "系统架构组", "非标作业号与成本核算主物料规范落地：\n1. 临时图纸关联变更为公司核心主数据“非标作业号”（T26xxx/P26xxx）；\n2. 临时图纸一键进主物料核算成本，零部件 T26xxx-零件[M]，成台 T26xxx-成品[-02]；\n3. 落地自动流水推荐与建档接口。", "技术副总"]
    ]
    for r_idx, row in enumerate(rev_data):
        for c_idx, val in enumerate(row):
            t_rev.rows[r_idx].cells[c_idx].text = val
    format_table(t_rev, [0.8, 1.1, 1.1, 3.2, 0.8], header_bg="1F497D")

    doc.add_page_break()

    # 3. 目录与引言
    add_custom_heading(doc, "第一章 系统定位与架构全景", level=1)
    
    p = doc.add_paragraph()
    p.add_run("1.1 子系统定位与业务范围\n").font.bold = True
    p.add_run(
        "PLM（Product Lifecycle Management，产品全生命周期管理）是公司制造管理系统的数字化工程源头与数据基石。"
        "面向公司自主研发的 3DY/3DS 系列超高压泵、电动试压泵机组、大型试压控制台装备，PLM 负责管理从“设计意图 ➔ 物料编码 ➔ 受控图纸 ➔ "
        "多级工程BOM (EBOM) ➔ 制造BOM (MBOM) ➔ CAPP工艺路线与工时 ➔ 工程变更闭环 (ECN/CMII) ➔ 出厂机台与易损件备件档案 (SBOM)”的全生命周期工程资产。"
    )

    p = doc.add_paragraph()
    p.add_run("1.2 架构理念：厚平台、薄业务、渐进式领域分包\n").font.bold = True
    p.add_run(
        "根据 AGENTS.md 统一规则，系统采用“平台底座 + 业务模块”架构。PLM 业务模块全面遵循解耦规范：\n"
        "• 前端视图收敛：统一收拢至 frontend/src/views/plm/ 目录下，包含 MaterialListView.vue、BOMDesignerView.vue、DocumentView.vue、RoutingView.vue、ECNListView.vue、EquipmentAssetView.vue；\n"
        "• 后端业务分包：收敛于 backend/app/plm/ 领域包内，包含 models.py（表模型聚合）、schemas.py（请求响应模型）、services.py（事务与业务逻辑）、router.py（子路由聚合挂载），并在 backend/main.py 统一挂载 plm_router；\n"
        "• 零破坏平滑过渡：底层原有 app/models/、app/schemas/、app/services/ 原样保留并向 app/plm/ 转发，确保 Alembic 数据库迁移与 58 个自动化单测 100% 向下兼容。"
    )

    doc.add_paragraph()

    # 4. 数据库表结构设计
    add_custom_heading(doc, "第二章 数据库物理表结构设计（已全面升级为 BigInteger）", level=1)
    
    p = doc.add_paragraph()
    p.add_run(
        "本子系统在 PostgreSQL 16 数据库中严格采用 mm_plm_ 前缀命名。按照数据库规范，"
        "所有表均包含 id（BIGINT 主键，自增）、created_at、updated_at、created_by、updated_by、is_deleted（软删除）。"
        "近期重大改进：全库所有外键字段统一采用 BigInteger 类型，杜绝了与 BIGINT 主键关联时的类型失配与数据溢出风险。"
    )

    # 表列表定义
    tables_spec = [
        {
            "name": "mm_plm_item (主物料与图号字典表)",
            "desc": "管理全厂物料的一等主档，支持自制件、外购件、标准件分类管理，绑定当前最新生效版本。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "物料全局唯一主键 ID"],
                ["code", "VARCHAR(100)", "UNIQUE, INDEX", "-", "物料系统唯一编码 (如 3DY-1500-01-01)"],
                ["name", "VARCHAR(200)", "NOT NULL, INDEX", "-", "物料中文标准名称 (如 柱塞缸体)"],
                ["norm_code", "VARCHAR(100)", "INDEX", "NULL", "标准化图号/规范码 (如 3dy1500.1，去除特殊分隔符)"],
                ["category", "VARCHAR(30)", "INDEX", "'LJ'", "物料类别: CP(成品整机), BJ(部件装配), LJ(自制零件), WG(外购件), BZ(标准件)"],
                ["unit", "VARCHAR(20)", "NOT NULL", "'件'", "计量单位 (台, 件, 套, kg, m 等)"],
                ["current_revision_id", "BIGINT", "FK, INDEX", "NULL", "当前最新生效的物料版本 ID (关联 mm_plm_item_revision.id)"],
                ["sort_code", "INTEGER", "INDEX", "100", "主数据排序码 (步进10，用于列表排序)"],
                ["status", "INTEGER", "INDEX", "1", "主数据状态: 1有效 0停用"],
                ["is_deleted", "BOOLEAN", "INDEX", "FALSE", "软删除标记: FALSE正常 TRUE已删除"],
                ["created_at", "TIMESTAMP", "NOT NULL", "NOW()", "创建时间"],
                ["updated_at", "TIMESTAMP", "NOT NULL", "NOW()", "最后更新时间"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_item_revision (物料版本明细与工程参数表)",
            "desc": "记录物料的多版本演进链，每个版本承载规格、材质、耐压等级、额定寿命及关联图纸。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "版本明细主键 ID"],
                ["item_id", "BIGINT", "FK, INDEX", "-", "所属物料 ID (关联 mm_plm_item.id)"],
                ["revision", "VARCHAR(20)", "NOT NULL", "'A'", "工程版本号 (如 A, B, C, V1.0, V2.0)"],
                ["is_current", "BOOLEAN", "INDEX", "TRUE", "是否为当前最新版本"],
                ["status", "VARCHAR(30)", "INDEX", "'RELEASED'", "版本状态: DRAFT(草稿), PENDING(审批中), RELEASED(已发布), OBSOLETE(废弃)"],
                ["spec", "VARCHAR(255)", "NULL", "NULL", "工程规格型号快照 (如 DN50-PN100)"],
                ["material_type", "VARCHAR(100)", "NULL", "NULL", "零件材质 (如 316L, 17-4PH, 40Cr, 聚四氟乙烯)"],
                ["pressure_rating", "VARCHAR(50)", "NULL", "NULL", "耐压等级 (如 100MPa, 1500bar, 20000psi)"],
                ["rated_lifespan_hours", "FLOAT", "NULL", "0.0", "额定寿命小时数 (MTBF，用于易损件寿命预警)"],
                ["failure_modes", "VARCHAR(255)", "NULL", "NULL", "常见失效模式快照 (如 磨损破损, 疲劳裂纹, 挤出变形)"],
                ["document_id", "BIGINT", "FK, NULL", "NULL", "绑定的受控图文档 ID (关联 mm_plm_document.id)"],
                ["doc_revision_id", "BIGINT", "FK, NULL", "NULL", "绑定的受控图文档版本 ID (关联 mm_plm_document_revision.id)"],
                ["drawing_no", "VARCHAR(100)", "NULL", "NULL", "工程图号快照"],
                ["supplier_id", "BIGINT", "FK, NULL", "NULL", "优选供应商主档 ID (关联 mm_erp_supplier.id)"],
                ["cost_price", "FLOAT", "NULL", "0.0", "标准成本估算价格 (元)"],
                ["change_order_no", "VARCHAR(100)", "NULL", "NULL", "导致本次升版的 ECN/ECO 单据编号"],
                ["notes", "TEXT", "NULL", "NULL", "版本工程说明与改版原因"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_bom_header (多级 BOM 主档表)",
            "desc": "承载产品的 BOM 主档信息，严格区分 EBOM (设计)、MBOM (制造) 与 TYPICAL (150%超级BOM)。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "BOM 主表主键 ID"],
                ["bom_code", "VARCHAR(100)", "UNIQUE, INDEX", "-", "BOM 唯一编号 (如 BOM-3DY-1500-EBOM-V1.0)"],
                ["bom_name", "VARCHAR(200)", "NOT NULL", "-", "BOM 名称 (如 3DY-1500 超高压泵整机EBOM)"],
                ["material_id", "BIGINT", "FK, INDEX", "-", "母件物料 ID (关联 mm_plm_item.id)"],
                ["item_revision_id", "BIGINT", "FK, NULL", "NULL", "对应母件版本 ID (关联 mm_plm_item_revision.id)"],
                ["bom_type", "VARCHAR(30)", "INDEX", "'EBOM'", "BOM 类型: EBOM(设计), MBOM(制造), TYPICAL(典型超级母版)"],
                ["version", "VARCHAR(20)", "NOT NULL", "'V1.0'", "BOM 版本号 (如 V1.0, V1.1, V2.0)"],
                ["status", "VARCHAR(30)", "INDEX", "'DRAFT'", "BOM 状态: DRAFT(草稿), PENDING(审批中), RELEASED(已发布), OBSOLETE(废止)"],
                ["is_current", "BOOLEAN", "INDEX", "TRUE", "是否为该物料与该类型下的当前唯一生效版本"],
                ["source_bom_id", "BIGINT", "FK, NULL", "NULL", "来源 BOM ID (MBOM 追溯源自哪一版 EBOM，实现谱系溯源)"],
                ["flow_instance_id", "BIGINT", "NULL", "NULL", "关联的工作流引擎审批实例 ID"],
                ["change_order_no", "VARCHAR(100)", "NULL", "NULL", "触发本次 BOM 升版的 ECN 变更单号"],
                ["family_lineage_key", "VARCHAR(100)", "INDEX", "NULL", "家族谱系溯源根键 (同产品族跨版本聚合标识)"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_bom_item (多级 BOM 子项明细表)",
            "desc": "记录装配层级子项关系，支持关键件、易损件标记，维护备用定额与跨层级行对齐追溯。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "BOM 子项行主键 ID"],
                ["bom_id", "BIGINT", "FK, INDEX", "-", "所属 BOM 主表 ID (关联 mm_plm_bom_header.id)"],
                ["child_material_id", "BIGINT", "FK, INDEX", "-", "子项物料 ID (关联 mm_plm_item.id)"],
                ["child_revision_id", "BIGINT", "FK, NULL", "NULL", "子项版本 ID (关联 mm_plm_item_revision.id)"],
                ["quantity", "FLOAT", "NOT NULL", "1.0", "单件母件装配定额数量"],
                ["unit", "VARCHAR(20)", "NULL", "'件'", "装配计量单位"],
                ["position", "VARCHAR(100)", "NULL", "NULL", "装配位号/图纸位号 (如 P-01, V-03)"],
                ["is_key_part", "BOOLEAN", "NOT NULL", "FALSE", "是否核心受控关键件 (装配质检必检)"],
                ["is_wear_part", "BOOLEAN", "NOT NULL", "FALSE", "是否易损易耗备件 (用于后市场配件包推荐)"],
                ["spare_qty", "FLOAT", "NULL", "0.0", "建议安全备件/易损耗备库裕量"],
                ["source_bom_item_id", "BIGINT", "FK, NULL", "NULL", "来源 EBOM 行 ID (用于 EBOM 与 MBOM 跨层级行对齐差异分析)"],
                ["sort_order", "INTEGER", "NOT NULL", "10", "装配顺序号 (步进10递增)"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_super_bom_rule (超级 BOM 规则与选配约束表)",
            "desc": "在 150% 超级母版 BOM 上定义条件包含/排除/替换规则，驱动 CTO 订单自动化选配。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "规则主键 ID"],
                ["bom_item_id", "BIGINT", "FK, INDEX", "-", "绑定的超级 BOM 子项行 ID (关联 mm_plm_bom_item.id)"],
                ["rule_type", "VARCHAR(30)", "NOT NULL", "'INCLUDE'", "规则类型: INCLUDE(满足条件包含), EXCLUDE(排除), SUBSTITUTE(替换)"],
                ["rule_expression", "TEXT", "NOT NULL", "-", "布尔选配规则表达式 (如 POWER=='DIESEL' && PRESSURE>=100)"],
                ["mutex_group", "VARCHAR(50)", "NULL", "NULL", "互斥组标识 (同一互斥组仅能命中选配一项)"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_document (受控图文档主档表)",
            "desc": "工程图样、工艺文件、技术协议等图文档一等对象，严格支持检入检出版本链锁控。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "图文档全局主键 ID"],
                ["doc_code", "VARCHAR(100)", "UNIQUE, INDEX", "-", "图文档编码 (如 DOC-2026-DWG-001)"],
                ["doc_name", "VARCHAR(200)", "NOT NULL", "-", "图文档标准名称 (如 液力端部装总图)"],
                ["doc_type", "VARCHAR(50)", "INDEX", "'DWG'", "文档类型: DWG(图纸), 3D(模型), SPEC(规范), MANUAL(手册)"],
                ["current_revision_id", "BIGINT", "FK, NULL", "NULL", "当前生效的图纸版本 ID"],
                ["status", "INTEGER", "INDEX", "1", "文档状态: 1有效 0废止"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_document_revision (图文档物理版本与三维伴生表)",
            "desc": "承载图纸物理存储路径、SolidWorks CAD 原生文件锁控、三维伴生模型 (GLTF) 挂载。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "版本文件主键 ID"],
                ["document_id", "BIGINT", "FK, INDEX", "-", "所属图文档 ID (关联 mm_plm_document.id)"],
                ["revision", "VARCHAR(20)", "NOT NULL", "'A'", "图纸工程版本号 (如 A, B, C)"],
                ["file_path", "VARCHAR(500)", "NOT NULL", "-", "物理文件服务器存储相对路径 (PDF预览件)"],
                ["cad_type", "VARCHAR(30)", "NULL", "NULL", "CAD 软件类型 (SOLIDWORKS, AUTOCAD)"],
                ["cad_native_path", "VARCHAR(500)", "NULL", "NULL", "CAD 原始受控工程文件路径 (SLDPRT/SLDASM)"],
                ["companion_3d_url", "VARCHAR(500)", "NULL", "NULL", "轻量化三维伴生模型路径 (Three.js/GLTF格式，支持Web免插件查看)"],
                ["checkout_user_id", "BIGINT", "FK, NULL", "NULL", "当前检出锁定的工程师用户 ID"],
                ["checkout_user_name", "VARCHAR(50)", "NULL", "NULL", "检出锁定人姓名"],
                ["checkout_time", "TIMESTAMP", "NULL", "NULL", "检出锁定加锁时间戳"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_document_annotation (图文档圈阅标注与红线批注表)",
            "desc": "支持设计评审、工艺会签在线在二维 PDF 或三维伴生件上标记红线圈阅。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "标注批注主键 ID"],
                ["document_id", "BIGINT", "FK, INDEX", "-", "所属图文档 ID (关联 mm_plm_document.id)"],
                ["doc_revision_id", "BIGINT", "FK, INDEX", "-", "图文档版本 ID (关联 mm_plm_document_revision.id)"],
                ["page_no", "INTEGER", "NOT NULL", "1", "图纸所在页码号 (对于 3D 模型为视角帧)"],
                ["annotation_type", "VARCHAR(30)", "NOT NULL", "'RECT'", "标注类型: RECT(矩形框), CIRCLE(圆形), ARROW(箭头), TEXT(文字批注)"],
                ["content", "TEXT", "NOT NULL", "-", "评审意见/批注修改意见内容"],
                ["position_x", "FLOAT", "NOT NULL", "0.0", "相对视口 X 坐标 (0.0 ~ 1.0 比例量纲)"],
                ["position_y", "FLOAT", "NOT NULL", "0.0", "相对视口 Y 坐标 (0.0 ~ 1.0 比例量纲)"],
                ["author_name", "VARCHAR(50)", "NOT NULL", "-", "圈阅批注评审人姓名"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_ecn (工程变更单 ECN 主表)",
            "desc": "CMII 工程变更闭环单据，支持变更原因、紧急程度、各节点会签及纸质流转表单栏位记录。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "ECN 主表主键 ID"],
                ["ecn_no", "VARCHAR(50)", "UNIQUE, INDEX", "-", "ECN 标准编号 (如 ECN-2026-001)"],
                ["title", "VARCHAR(200)", "NOT NULL", "-", "变更主题 (如 3DY-1500型泵柱塞密封结构改版)"],
                ["change_type", "VARCHAR(30)", "INDEX", "'STRUCTURE'", "变更类别: STRUCTURE(结构变更), MATERIAL(材质变更), PROCESS(工艺变更)"],
                ["reason", "TEXT", "NOT NULL", "-", "变更详细原因说明与现场工况分析"],
                ["priority", "VARCHAR(20)", "INDEX", "'NORMAL'", "变更优先级: EMERGENCY(紧急断料), HIGH(高), NORMAL(普通)"],
                ["status", "VARCHAR(30)", "INDEX", "'DRAFT'", "生命周期状态: DRAFT(草稿), REVIEWING(审核中), SIGNING(会签中), APPROVED(已批准), APPLIED(已执行生效)"],
                ["applicant_name", "VARCHAR(50)", "NOT NULL", "-", "变更申请人姓名"],
                ["proposer_name", "VARCHAR(50)", "NULL", "NULL", "纸质表单：提出人/部门"],
                ["reviewer_name", "VARCHAR(50)", "NULL", "NULL", "纸质表单：审核人"],
                ["approver_name", "VARCHAR(50)", "NULL", "NULL", "纸质表单：总工终审批准人"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_ecn_affected_item (ECN 受影响对象明细表)",
            "desc": "记录被本次变更波及的物料、图纸、BOM 清单，支撑影响面分析与在制品在途料报废处置。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "受影响明细主键 ID"],
                ["ecn_id", "BIGINT", "FK, INDEX", "-", "所属 ECN 主表 ID (关联 mm_plm_ecn.id)"],
                ["object_type", "VARCHAR(30)", "NOT NULL", "'ITEM'", "对象类别: ITEM(物料), BOM(BOM单据), DOCUMENT(图文档)"],
                ["object_id", "BIGINT", "NOT NULL, INDEX", "-", "受影响对象真实业务主键 ID"],
                ["object_code", "VARCHAR(100)", "NOT NULL", "-", "受影响对象编码快照"],
                ["object_name", "VARCHAR(200)", "NOT NULL", "-", "受影响对象名称快照"],
                ["before_revision", "VARCHAR(20)", "NOT NULL", "-", "变更前版本号 (如 A)"],
                ["after_revision", "VARCHAR(20)", "NULL", "NULL", "变更后目标版本号 (如 B)"],
                ["change_action", "VARCHAR(30)", "NOT NULL", "'MODIFY'", "处理动作: MODIFY(升版修改), ADD(新增), DELETE(作废)"],
                ["solution", "VARCHAR(50)", "NULL", "'USE_UP'", "在制品/库存处置策略: USE_UP(自然用尽), SCRAP(立即报废), REWORK(返工)"],
                ["scrap_cost", "FLOAT", "NULL", "0.0", "预计报废或返工工程损失金额 (元)"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_ecn_bom_redline (ECN BOM 红线变更明细表)",
            "desc": "在变更单内直观记录子项的新增(绿色)、修改(黄色)、删除(红色)、替换等红线打补丁明细。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "红线明细主键 ID"],
                ["ecn_id", "BIGINT", "FK, INDEX", "-", "所属 ECN 单据 ID (关联 mm_plm_ecn.id)"],
                ["affected_item_id", "BIGINT", "FK, INDEX", "-", "所属受影响 BOM 项明细 ID"],
                ["bom_id", "BIGINT", "FK, INDEX", "-", "目标 BOM 主表 ID (关联 mm_plm_bom_header.id)"],
                ["bom_item_id", "BIGINT", "FK, NULL", "NULL", "修改/删除的原 BOM 子项行 ID (新增为NULL)"],
                ["action_type", "VARCHAR(20)", "NOT NULL", "'MODIFY'", "红线动作类型: ADD(新增), MODIFY(修改), DELETE(删除), REPLACE(替换)"],
                ["child_material_id", "BIGINT", "FK, INDEX", "-", "子项物料 ID (关联 mm_plm_item.id)"],
                ["replace_material_id", "BIGINT", "FK, NULL", "NULL", "替换为的新物料 ID (仅REPLACE时生效)"],
                ["old_quantity", "FLOAT", "NULL", "NULL", "变更前定额装配数量"],
                ["new_quantity", "FLOAT", "NULL", "NULL", "变更后定额装配数量"],
                ["old_position", "VARCHAR(100)", "NULL", "NULL", "变更前装配位号"],
                ["new_position", "VARCHAR(100)", "NULL", "NULL", "变更后装配位号"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_routing_header (CAPP 工艺路线主表)",
            "desc": "定义物料加工制造的工序路径主档，计算累计标准定额工时与生产节拍。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "工艺路线主键 ID"],
                ["routing_code", "VARCHAR(100)", "UNIQUE, INDEX", "-", "工艺路线唯一编码 (如 RT-3DY-1500-01)"],
                ["routing_name", "VARCHAR(200)", "NOT NULL", "-", "工艺路线名称 (如 柱塞体粗车精磨工艺规程)"],
                ["material_id", "BIGINT", "FK, INDEX", "-", "对应生产物料 ID (关联 mm_plm_item.id)"],
                ["version", "VARCHAR(20)", "NOT NULL", "'V1.0'", "工艺路线版本号"],
                ["status", "VARCHAR(30)", "INDEX", "'DRAFT'", "路线状态: DRAFT(草稿), RELEASED(已发布生效), OBSOLETE(废弃)"],
                ["total_lead_time_days", "FLOAT", "NULL", "1.0", "预计制造总提前期天数"],
                ["total_standard_hours", "FLOAT", "NULL", "0.0", "全工序累计标准工时定额 (小时)"],
                ["is_current", "BOOLEAN", "INDEX", "TRUE", "是否为该物料当前唯一生产工艺路线"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_routing_step (工艺路线工序步骤表)",
            "desc": "工艺路线的有序作业步骤序列，关联车间工作中心，定义准备工时与单件加工工时。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "工序步骤主键 ID"],
                ["routing_id", "BIGINT", "FK, INDEX", "-", "所属工艺路线 ID (关联 mm_plm_routing_header.id)"],
                ["step_no", "INTEGER", "NOT NULL", "10", "工序步骤序号 (推荐 10, 20, 30... 递增)"],
                ["operation_name", "VARCHAR(100)", "NOT NULL", "-", "标准工序名称 (如 粗车外圆, 深孔钻镗, 表面渗氮, 精磨)"],
                ["work_center_code", "VARCHAR(50)", "NOT NULL", "-", "工作中心/机床代号 (如 WC-CNC-01, WC-LATHE-02)"],
                ["setup_time_hours", "FLOAT", "NOT NULL", "0.5", "换产准备/调机工时 (小时)"],
                ["run_time_hours", "FLOAT", "NOT NULL", "1.0", "单件加工/作业工时 (小时)"],
                ["standard_hours", "FLOAT", "NOT NULL", "1.5", "工序综合标准定额工时 (小时)"],
                ["is_milestone", "BOOLEAN", "NOT NULL", "FALSE", "是否关键里程碑工序 (用于排产锁定)"],
                ["inspection_type", "VARCHAR(30)", "NOT NULL", "'NONE'", "工序质检要求: NONE(免检), SELF(自检), QC(专检首检)"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_routing_step_material (工序装配物料消耗定额分配表)",
            "desc": "将 MBOM 子项逐一指派至具体工序，支撑车间按工序领料与未分配物料完整性检查。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "分配记录主键 ID"],
                ["step_id", "BIGINT", "FK, INDEX", "-", "所属工序步骤 ID (关联 mm_plm_routing_step.id)"],
                ["bom_item_id", "BIGINT", "FK, INDEX", "-", "关联的 BOM 子项行 ID (关联 mm_plm_bom_item.id)"],
                ["child_material_id", "BIGINT", "FK, INDEX", "-", "消耗的子项物料 ID (关联 mm_plm_item.id)"],
                ["quota_quantity", "FLOAT", "NOT NULL", "1.0", "该工序装配消耗的定额数量"],
                ["is_key_component", "BOOLEAN", "NOT NULL", "FALSE", "是否本道工序关键装配件"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_equipment_asset (出厂机台台账与一机一码表)",
            "desc": "记录出厂成套装备的一机一码物理档案，支持铭牌二维码免登扫码查询与运行工时累积。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "机台资产主键 ID"],
                ["serial_no", "VARCHAR(100)", "UNIQUE, INDEX", "-", "出厂机台出厂编号 (如 3DY-2026-088)"],
                ["asset_name", "VARCHAR(200)", "NOT NULL", "-", "机台设备名称 (如 100MPa 移动式超高压电动试压泵机组)"],
                ["material_id", "BIGINT", "FK, INDEX", "-", "整机物料主档 ID (关联 mm_plm_item.id)"],
                ["bom_id", "BIGINT", "FK, INDEX", "-", "出厂装配依据的生效 BOM ID (关联 mm_plm_bom_header.id)"],
                ["customer_name", "VARCHAR(200)", "NULL", "NULL", "客户单位名称"],
                ["manufacture_date", "DATE", "NULL", "NULL", "出厂生产日期"],
                ["running_hours", "FLOAT", "NULL", "0.0", "累计运行工时 (由车间PLC或售后定期回传，小时)"],
                ["status", "VARCHAR(30)", "INDEX", "'RUNNING'", "机台状态: RUNNING(正常服役), MAINTENANCE(维保检修), RETIRED(退役)"],
                ["qr_token", "VARCHAR(64)", "UNIQUE, INDEX", "-", "铭牌专属防伪二维码令牌 (用于免登公共快速查档)"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        },
        {
            "name": "mm_plm_service_kit (售后维保备件包定义表)",
            "desc": "针对超高压机组定义的周期性维护保养配件包（如 300小时密封包、800小时阀组包）。",
            "cols": [
                ["字段名", "数据类型", "约束/索引", "默认值", "字段中文说明与业务含义"],
                ["id", "BIGINT", "PK, 自增", "-", "备件包主键 ID"],
                ["kit_code", "VARCHAR(100)", "UNIQUE, INDEX", "-", "备件包标准编码 (如 KIT-3DY-SEAL-300H)"],
                ["kit_name", "VARCHAR(200)", "NOT NULL", "-", "备件包标准名称 (如 液力端密封维保大修包)"],
                ["target_material_id", "BIGINT", "FK, INDEX", "-", "适用的整机或总成物料 ID (关联 mm_plm_item.id)"],
                ["interval_hours", "FLOAT", "NOT NULL", "300.0", "建议维保更换间隔工时 (小时)"],
                ["description", "TEXT", "NULL", "NULL", "备件包更换保养规范与拆装注意事项"]
            ],
            "widths": [1.4, 1.1, 1.0, 0.7, 2.8]
        }
    ]

    for t_spec in tables_spec:
        add_custom_heading(doc, t_spec["name"], level=2)
        p_desc = doc.add_paragraph()
        p_desc.add_run("表功能定位：").font.bold = True
        p_desc.add_run(t_spec["desc"])
        
        t = doc.add_table(rows=len(t_spec["cols"]), cols=5)
        for r_i, r_data in enumerate(t_spec["cols"]):
            for c_i, c_val in enumerate(r_data):
                t.rows[r_i].cells[c_i].text = c_val
        format_table(t, t_spec["widths"], header_bg="1F497D")
        doc.add_paragraph()

    doc.add_page_break()

    # 5. 接口设计
    add_custom_heading(doc, "第三章 RESTful API 接口设计规范与清单", level=1)
    
    p = doc.add_paragraph()
    p.add_run(
        "本子系统所有接口严格遵循 AGENTS.md 接口设计约定：\n"
        "1. 统一前缀：/api/v1/plm/*（由 app/plm/ 统一挂载）或直接平滑挂载 /api/v1/*；\n"
        "2. 统一响应格式：{ 'code': 0, 'msg': 'success', 'data': ... }；\n"
        "3. 错误码分段：PLM 领域专属业务错误码分段为 2xxxx（如 20001 物料编码已存在，20002 BOM存在环形引用）；\n"
        "4. 安全与权限依赖：所有写操作与敏感查询接口强制挂载 Depends(require_permission('...')) 鉴权依赖。"
    )

    api_groups = [
        {
            "group": "3.1 物料主数据字典接口 (/api/v1/materials)",
            "items": [
                ["方法与路径", "接口功能摘要", "参数 / 请求体", "返回数据 (data)", "权限点点位"],
                ["GET /api/v1/materials", "分页查询物料列表", "keyword, category, page, size", "{ items: [], total: n }", "plm:item:view"],
                ["POST /api/v1/materials", "新增主物料及首版", "MaterialCreate (code, name, spec...)", "MaterialOut", "plm:item:create"],
                ["GET /api/v1/materials/{id}", "获取物料完整详情", "Path: material_id", "MaterialOut (含当前生效版本)", "plm:item:view"],
                ["PUT /api/v1/materials/{id}", "更新物料基本属性", "Path: material_id, Body: Update", "MaterialOut", "plm:item:edit"],
                ["DELETE /api/v1/materials/{id}", "软删除物料单据", "Path: material_id", "{ success: true }", "plm:item:delete"],
                ["POST /api/v1/materials/{id}/revise", "派生物料新版本", "Path: material_id, ReviseRequest", "MaterialOut (产生新Revision)", "plm:item:edit"],
                ["POST /api/v1/materials/{id}/revisions/{rev_id}/release", "终审发布版本", "Path: material_id, rev_id", "{ released: true }", "plm:item:edit"],
                ["GET /api/v1/materials/{id}/where-used", "物料反查 BOM 用处", "Path: material_id", "{ usages: [] }", "plm:item:view"],
                ["POST /api/v1/materials/format-standard-code", "智能标准件编码生成", "Body: { standard_type, size, spec }", "{ code, formatted_name }", "plm:item:create"],
                ["GET /api/v1/materials/generate-purchased-code", "外购件流水号生成", "Query: { sub_category }", "{ code }", "plm:item:create"]
            ],
            "widths": [2.3, 1.4, 1.4, 1.2, 0.7]
        },
        {
            "group": "3.2 多级 BOM 与选配派生接口 (/api/v1/boms)",
            "items": [
                ["方法与路径", "接口功能摘要", "参数 / 请求体", "返回数据 (data)", "权限点点位"],
                ["GET /api/v1/boms", "分页查询 BOM 单据", "keyword, bom_type, page, size", "{ items: [], total: n }", "plm:bom:view"],
                ["POST /api/v1/boms", "创建新 BOM 单据", "Body: BomHeaderCreate", "BOMHeaderOut", "plm:bom:create"],
                ["GET /api/v1/boms/{id}/tree", "多级递归装配树", "Path: bom_id", "TreeData (包含所有层级子项)", "plm:bom:view"],
                ["GET /api/v1/boms/{id}/aggregate", "平铺聚合采购清单", "Path: bom_id", "{ aggregated_items: [] }", "plm:bom:view"],
                ["POST /api/v1/boms/{id}/items", "添加 BOM 子项行", "Path: bom_id, Body: AddItem", "BOMItemOut", "plm:bom:edit"],
                ["PUT /api/v1/boms/{id}/items", "修改子项数量/位号", "Path: bom_id, Body: UpdateItem", "BOMItemOut", "plm:bom:edit"],
                ["DELETE /api/v1/boms/{id}/items", "删除 BOM 子项行", "Path: bom_id, Body: { item_id }", "{ success: true }", "plm:bom:edit"],
                ["POST /api/v1/boms/{id}/derive-mbom", "从 EBOM 派生 MBOM", "Path: bom_id", "新派生生成的 MBOM 详情", "plm:bom:edit"],
                ["GET /api/v1/boms/alignment-diff", "EBOM/MBOM 跨层级行对齐比对", "Query: ebom_id, mbom_id", "{ aligned_rows: [], diff_count }", "plm:bom:view"],
                ["POST /api/v1/boms/{id}/revise", "BOM 升版派生新版本", "Path: bom_id, Body: ReviseReq", "克隆生成的新版本草稿 BOM", "plm:bom:edit"],
                ["POST /api/v1/boms/{id}/configure", "150% 超级 BOM 选配", "Path: bom_id, Body: { selections }", "计算并派生生成的 100% 实例 BOM", "plm:bom:edit"],
                ["POST /api/v1/boms/reverse-import/parse", "CAD/Excel 装配清单解析", "Body: Upload/Text/CSV", "{ parsed_items: [], errors: [] }", "plm:bom:edit"]
            ],
            "widths": [2.3, 1.4, 1.4, 1.2, 0.7]
        },
        {
            "group": "3.3 受控图文档与 CAD 集成接口 (/api/v1/documents)",
            "items": [
                ["方法与路径", "接口功能摘要", "参数 / 请求体", "返回数据 (data)", "权限点点位"],
                ["GET /api/v1/documents", "分页检索受控图文档", "keyword, doc_type, drawing_stage, temp_status, page, size", "{ items: [], total: n }", "plm:doc:view"],
                ["POST /api/v1/documents", "创建图文档主档与首版", "Body: DocumentCreate (阶段/项目号/图物同码)", "DocumentOut", "plm:doc:create"],
                ["GET /api/v1/documents/{id}", "获取图文档主档详情", "Path: doc_id", "DocumentOut (含生效版与全版本流)", "plm:doc:view"],
                ["PUT /api/v1/documents/{id}", "修改图文档主档属性", "Path: doc_id, Body: DocumentUpdate", "DocumentOut", "plm:doc:edit"],
                ["DELETE /api/v1/documents/{id}", "软删除图文档单据", "Path: doc_id", "{ success: true }", "plm:doc:delete"],
                ["POST /api/v1/documents/{id}/revise", "图文档升版派生新版本", "Path: doc_id, Body: ReviseReq", "DocumentOut (产生新版次)", "plm:doc:edit"],
                ["POST /api/v1/documents/{id}/revisions/{rev_id}/release", "终审发布图纸版本", "Path: doc_id, rev_id", "{ released: true }", "plm:doc:audit"],
                ["POST /api/v1/documents/{id}/shelve", "临时非标图交付封存休眠", "Path: doc_id, Body: ShelveReq", "DocumentOut (temp_status=SHELVED)", "plm:doc:edit"],
                ["POST /api/v1/documents/{id}/reactivate", "临时非标图唤醒再启用", "Path: doc_id, Body: ReactivateReq", "DocumentOut (temp_status=ACTIVE)", "plm:doc:edit"],
                ["POST /api/v1/documents/{id}/promote", "试制图纸试验合格转定型", "Path: doc_id, Body: PromoteReq", "DocumentOut (转为STANDARD)", "plm:doc:edit"],
                ["POST /api/v1/documents/{id}/clone-project", "以图改图派生新临时图", "Path: doc_id, Body: CloneReq", "DocumentOut (派生新项目临时图)", "plm:doc:create"],
                ["GET /api/v1/documents/next-task-no", "生成推荐非标作业号", "Query: is_part (false=T整机, true=P配件)", "{ task_no: 'T26012' }", "plm:doc:view"],
                ["POST /api/v1/documents/{id}/create-material", "临时图纸一键建主物料", "Path: doc_id, Body: CreateMatReq", "{ success: true, material_id... }", "plm:item:create"],
                ["POST /api/v1/documents/upload", "物理图纸文件上传", "Multipart FormData (PDF/CAD)", "{ file_path, file_size }", "plm:doc:create"],
                ["POST /api/v1/documents/cad/check-out", "CAD 锁定检出 (防并发)", "Body: { document_id }", "{ checkout_status, locked_by }", "plm:doc:edit"],
                ["POST /api/v1/documents/cad/check-in", "CAD 检入更新并解锁", "Body: { document_id, file_path }", "更新后的图纸版本", "plm:doc:edit"],
                ["POST /api/v1/documents/{id}/revisions/{r_id}/companion-3d", "挂载轻量化三维模型", "Path: id, r_id, Body: { url }", "{ companion_3d_url }", "plm:doc:edit"],
                ["GET /api/v1/documents/{id}/annotations", "获取在线圈阅批注列表", "Path: id, Query: rev_id", "{ annotations: [] }", "plm:doc:view"],
                ["POST /api/v1/documents/{id}/annotations", "新增圈阅红线标注", "Path: id, Body: AnnotationCreate", "AnnotationOut", "plm:doc:edit"],
                ["POST /api/v1/documents/cad/bom-extract", "CAD 装配树结构提取", "Body: { native_xml_or_json }", "{ extracted_bom_items: [] }", "plm:doc:view"]
            ],
            "widths": [2.3, 1.4, 1.4, 1.2, 0.7]
        },
        {
            "group": "3.4 工程变更 ECN 闭环引擎接口 (/api/v1/ecn)",
            "items": [
                ["方法与路径", "接口功能摘要", "参数 / 请求体", "返回数据 (data)", "权限点点位"],
                ["GET /api/v1/ecn", "分页查询工程变更单", "keyword, status, priority, page", "{ items: [], total: n }", "plm:ecn:view"],
                ["POST /api/v1/ecn", "申请创建变更单据", "Body: EcnCreate", "ECNHeaderOut", "plm:ecn:create"],
                ["GET /api/v1/ecn/{id}/impact-analysis", "自动扩散影响面分析", "Path: ecn_id", "{ affected_materials, boms, routings }", "plm:ecn:view"],
                ["GET /api/v1/ecn/{id}/redlines", "获取 BOM 红线明细", "Path: ecn_id", "{ redline_items: [] }", "plm:ecn:view"],
                ["POST /api/v1/ecn/{id}/redlines", "批量保存红线比对明细", "Path: ecn_id, Body: BatchSave", "{ saved_count, redlines }", "plm:ecn:edit"],
                ["POST /api/v1/ecn/{id}/affected-items/{item_id}/auto-revise", "一键升版受影响对象", "Path: ecn_id, item_id", "{ new_revision_id, new_version }", "plm:ecn:edit"],
                ["POST /api/v1/ecn/{id}/apply-redline", "执行红线打补丁到新BOM", "Path: ecn_id, Body: { bom_id }", "{ patched_items_count, status }", "plm:ecn:audit"],
                ["POST /api/v1/ecn/{id}/make-effective", "变更终审生效归档", "Path: ecn_id, Body: SignData", "{ is_effective: true }", "plm:ecn:audit"]
            ],
            "widths": [2.3, 1.4, 1.4, 1.2, 0.7]
        },
        {
            "group": "3.5 CAPP 工艺路线与工时定额接口 (/api/v1/routings)",
            "items": [
                ["方法与路径", "接口功能摘要", "参数 / 请求体", "返回数据 (data)", "权限点点位"],
                ["GET /api/v1/routings", "查询工艺路线列表", "material_id, status, page", "{ items: [], total: n }", "plm:routing:view"],
                ["POST /api/v1/routings", "创建工艺路线主档", "Body: RoutingHeaderCreate", "RoutingHeaderOut", "plm:routing:edit"],
                ["GET /api/v1/routings/{id}", "工艺路线与工序全貌", "Path: id", "包含所有工序与物料定额明细", "plm:routing:view"],
                ["POST /api/v1/routings/{id}/steps", "添加标准工序步骤", "Path: id, Body: StepCreate", "RoutingStepOut (重算总工时)", "plm:routing:edit"],
                ["POST /api/v1/routings/{id}/steps/{step_id}/materials", "工序指派物料定额", "Path: id, step_id, Body: Mat", "{ assigned: true }", "plm:routing:edit"],
                ["GET /api/v1/routings/{id}/allocation-check", "BOM 物料分配完整性检查", "Path: id", "{ is_fully_allocated, missing_items }", "plm:routing:view"],
                ["POST /api/v1/routings/{id}/release", "发布生效工艺路线", "Path: id", "{ status: 'RELEASED' }", "plm:routing:approve"]
            ],
            "widths": [2.3, 1.4, 1.4, 1.2, 0.7]
        },
        {
            "group": "3.6 机台档案追溯与售后备件接口 (/api/v1/equipments & /api/v1/service-kits)",
            "items": [
                ["方法与路径", "接口功能摘要", "参数 / 请求体", "返回数据 (data)", "权限点点位"],
                ["GET /api/v1/equipments", "出厂机台台账列表", "keyword, status, page, size", "{ items: [], total: n }", "plm:bom:view"],
                ["POST /api/v1/equipments", "出厂建档与生成二维码", "Body: EquipmentCreate", "EquipmentAssetOut (含qr_token)", "plm:bom:create"],
                ["POST /api/v1/equipments/{id}/running-hours", "同步机台运行工时", "Path: id, Body: { running_hours }", "更新后工时与寿命衰减结果", "plm:bom:edit"],
                ["GET /api/v1/equipments/{id}/health-analysis", "易损件寿命分析与推荐包", "Path: id", "{ wear_parts_health: [], recommended_kits }", "plm:bom:view"],
                ["GET /api/v1/equipments/public/qr/{qr_token}", "外链免登扫码出厂铭牌", "Path: qr_token", "{ serial_no, bom_tree, service_manual }", "免登公开"]
            ],
            "widths": [2.3, 1.4, 1.4, 1.2, 0.7]
        }
    ]

    for ag in api_groups:
        add_custom_heading(doc, ag["group"], level=2)
        t = doc.add_table(rows=len(ag["items"]), cols=5)
        for r_i, r_data in enumerate(ag["items"]):
            for c_i, c_val in enumerate(r_data):
                t.rows[r_i].cells[c_i].text = c_val
        format_table(t, ag["widths"], header_bg="1F497D")
        doc.add_paragraph()

    doc.add_page_break()

    # 6. 核心业务流程与交互机制
    add_custom_heading(doc, "第四章 核心业务逻辑时序与闭环机制", level=1)
    
    p = doc.add_paragraph()
    p.add_run("4.1 物料生命周期与版本派生逻辑\n").font.bold = True
    p.add_run(
        "1. 物料创建：初始创建物料时，系统同步插入首个版本记录（Revision='A'），状态设为 'DRAFT'，生成规范码 norm_code。\n"
        "2. 升版机制：当设计发生重大变动时，调用 revise 接口，系统自动复制当前版本的各项工艺规格与参数，版本号自动递增（A ➔ B ➔ C），状态置为 'DRAFT'。\n"
        "3. 发布生效：调用 release 接口进行审批发布，发布成功后，自动将 mm_plm_item.current_revision_id 指向该新版本，并将旧版本 is_current 标记置为 FALSE。\n"
        "4. 智能编码保护：系统通过 MaterialCodingService 强制执行三段式/四段式规则校验，禁止手工录入不符合规范的生僻编码。"
    )

    p = doc.add_paragraph()
    p.add_run("4.2 EBOM ➔ MBOM 派生与跨层级行对齐机制\n").font.bold = True
    p.add_run(
        "1. 初始派生：研发工程人员完成 EBOM 终审发布后，工艺人员在 BOM 设计器中点击【派生制造MBOM】，系统完整克隆 EBOM 结构生成 MBOM 草稿，并将 source_bom_id 绑定至原 EBOM。\n"
        "2. 行对齐追溯：在克隆子项行时，系统自动将 mm_plm_bom_item.source_bom_item_id 记录为源 EBOM 的子项行 ID。\n"
        "3. 工艺路线调整：工艺人员可根据车间装配习惯调整 MBOM 层级（例如将多个紧固件打包为虚拟部件），或者增删工艺耗材（如润滑脂、密封胶）。\n"
        "4. 跨层级行对齐比对：通过 /api/v1/boms/alignment-diff 接口，系统递归拉平双方树形结构，利用 source_bom_item_id 精确高亮呈现两者的装配差异，防止工艺遗漏零部件。"
    )

    p = doc.add_paragraph()
    p.add_run("4.3 150% 超级 BOM 参数化选配引擎\n").font.bold = True
    p.add_run(
        "1. 建立母版：对于按订单配置（CTO）的高压泵机组，研发工程师建立 BOM_TYPE='TYPICAL' 的 150% 超级母版 BOM。\n"
        "2. 挂接选配规则：针对差异化子项（如防爆电机 vs 柴油机、移动底盘 vs 固定底盘），在 mm_plm_super_bom_rule 中挂接布尔表达式（如 POWER=='DIESEL'）。\n"
        "3. 销售选配：销售或项目人员在前端 BOMConfiguratorDialog 中勾选客户配置参数。\n"
        "4. 实例派生：后端解析表达式并执行选配过滤，自动剔除不满足条件的子项，一键派生生成精准 100% 的订单专用 BOM。"
    )

    p = doc.add_paragraph()
    p.add_run("4.4 ECN 闭环工程变更与红线打补丁流转\n").font.bold = True
    p.add_run(
        "1. 申请与影响分析：发起 ECN 时，系统根据变更对象自动执行反向用处（Where-Used）扩散查询，自动找出所有受波及的下游总成、图纸与工艺路线，生成受影响对象清单。\n"
        "2. 红线比对编制：在变更单内直接编辑受控 BOM 的修改项，新增(ADD)、修改(MODIFY)、删除(DELETE)、替换(REPLACE)均录入 mm_plm_ecn_bom_redline 表。\n"
        "3. 会签审批流转：经过技术负责人、工艺工程师、生产主管会签批准后，单据达到 APPROVED 状态。\n"
        "4. 一键打补丁生效：管理员触发 apply-redline，系统自动克隆目标 BOM 生成新版草稿，并将红线记录作为变更 Patch 自动应用到新版子项行中，杜绝人工修改遗漏风险。"
    )

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.add_run("4.5 图纸三阶段协同、非标作业号与进主物料成本核算全闭环\n").font.bold = True
    p.add_run(
        "1. 定型图纸 (STANDARD)：面向成熟量产标准件与整机，严格走 ECN 工程变更流程；\n"
        "2. 临时非标图纸 (TEMPORARY) 与非标作业号：专为客户定制订单出图，强绑定公司核心主数据“非标作业号”与客户名称。作业号规则统一为 T26012（特殊整机）或 P26012（配件），交付后封存休眠 (SHELVED)，同类订货可唤醒再启用 (ACTIVE) 或以图改图克隆派生 (clone-project)；\n"
        "3. 试制图纸 (PROTOTYPE)：新品样机与试验件专用，车间防呆限定批次，考核合格后一键转定型 (promote)；\n"
        "4. 图物同码双向受控映射：无论新建、改版、派生或转定型，系统自动检索主物料库并受控挂接，实现物料看图、图纸反查物料；\n"
        "5. 进主物料核算成本全闭环：临时非标图纸一键建立主物料主档以精确核算制造成本：\n"
        "   • 零部件编码：{非标作业号}-{原始零件码}[M]（如 T26012-JT75.1-1，坯料为 T26012-JT75.1-1M，配件为 P26012-JT75.1-1）；\n"
        "   • 成台编码：{非标作业号}-{原始成品码}[-{台号序号}]（如基准成台 T26012-3DY400-60，第 2 台产品为 T26012-3DY400-60-02）；\n"
        "   • 前端一键建档，后端自动建立 Material（LS/CP）、首版 ItemRevision 与 ItemDocument 映射。"
    )

    doc.add_paragraph()

    # 7. 架构演进与落地规范
    add_custom_heading(doc, "第五章 架构分包演进与协作规范", level=1)
    
    p = doc.add_paragraph()
    p.add_run("5.1 前端 PLM 核心视图目录归位\n").font.bold = True
    p.add_run(
        "前端业务页面已全面归拢至 frontend/src/views/plm/，彻底解决早期视图散落问题：\n"
        "• MaterialListView.vue：PLM 主物料字典与版本链、收发存库存凭证流水台账；\n"
        "• BOMDesignerView.vue：多级 BOM 树设计器、EBOM/MBOM 对齐差异、选配派生、逆向导入；\n"
        "• DocumentView.vue：受控图文档台账、CAD 检入检出锁控、在线查图与圈阅；\n"
        "• RoutingView.vue：CAPP 工艺路线、工时定额维护与 BOM 分配完整性检查；\n"
        "• ECNListView.vue：CMII 工程变更闭环流转、影响面分析与红线打补丁；\n"
        "• EquipmentAssetView.vue：出厂机台台账、一机一码二维码防伪溯源与备件包推荐。"
    )

    p = doc.add_paragraph()
    p.add_run("5.2 后端 app/plm/ 渐进式领域分包\n").font.bold = True
    p.add_run(
        "后端根据 AGENTS.md 规范建立了 app/plm/ 领域包（与 app/erp/、app/mes/ 对称）：\n"
        "• models.py：聚合导出 PLM 领域所有 SQLAlchemy 数据模型；\n"
        "• schemas.py：聚合导出 PLM 请求与响应 Pydantic 模型；\n"
        "• services.py：聚合导出 PLM 领域核心业务服务，控制数据库事务边界；\n"
        "• router.py：聚合挂载 7 大子路由，由 main.py 单点引入挂载；\n"
        "• 既有 app/models/、app/services/、app/api/v1/ 原样保留并向前兼容，保证 Alembic 迁移脚本与 pytest 测试套件 100% 稳定。"
    )

    p = doc.add_paragraph()
    p.add_run("5.3 细粒度权限控制与导航守卫\n").font.bold = True
    p.add_run(
        "• 路由 Meta 鉴权：前端 router/index.ts 为每个业务路由挂载 permissions 数组与页面 title；\n"
        "• beforeEach 全局守卫：自动检测钉钉免登环境、校验未登录重定向、异步预载权限集合、比对用户角色与权限点，无权访问时拦截并友好导航至 403 页面；\n"
        "• OpenAPI 代码生成闭环：后端接口调整后，执行 npm run api:gen 自动静态提取 openapi.json 并重新编译前端 TypeScript SDK，严禁手工修改 src/api/generated/。"
    )

    doc.add_paragraph()

    # 输出保存 Word
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(os.path.dirname(script_dir))
    output_docx = os.path.join(repo_root, "docs", "02-PLM", "制造管理系统（PLM）子系统模块设计说明书V1.1.docx")
    doc.save(output_docx)
    print(f"Word 文档已成功生成：{output_docx}")

if __name__ == "__main__":
    main()
