import datetime

from app.core.database import Base, SessionLocal, engine
from app.core.security import get_password_hash
from app.models import (
    BOMHeader,
    BOMItem,
    Customer,
    Material,
    Operation,
    Organize,
    Position,
    PressureTestRecord,
    Project,
    Role,
    StorageLocation,
    Supplier,
    User,
    UserRole,
    Warehouse,
    WorkOrder,
    WorkReport,
)


def init_seed_data():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # 1. 初始化组织架构
    if db.query(Organize).count() == 0:
        print("开始初始化 JNPF 风格多级组织架构树...")
        # 顶级公司
        org_root = Organize(
            name="智能流体与特种检测装备事业部",
            code="CORP_HQ",
            category="COMPANY",
            dingtalk_dept_id="1001",
            sort_order=1
        )
        db.add(org_root)
        db.flush()

        # 部门
        org_rd = Organize(
            parent_id=org_root.id,
            name="技术研发中心",
            code="DEPT_RD",
            category="DEPARTMENT",
            dingtalk_dept_id="1002",
            dingtalk_parent_id="1001",
            sort_order=10
        )
        db.add(org_rd)
        db.flush()

        org_plc = Organize(
            parent_id=org_rd.id,
            name="PLC自动化与电气室",
            code="DEPT_PLC",
            category="DEPARTMENT",
            dingtalk_dept_id="1003",
            dingtalk_parent_id="1002",
            sort_order=11
        )
        org_mech = Organize(
            parent_id=org_rd.id,
            name="结构与高压水路设计室",
            code="DEPT_MECH",
            category="DEPARTMENT",
            dingtalk_dept_id="1004",
            dingtalk_parent_id="1002",
            sort_order=12
        )

        org_mfg = Organize(
            parent_id=org_root.id,
            name="智能制造车间",
            code="DEPT_MFG",
            category="WORKSHOP",
            dingtalk_dept_id="1005",
            dingtalk_parent_id="1001",
            sort_order=20
        )
        db.add_all([org_plc, org_mech, org_mfg])
        db.flush()

        org_cnc = Organize(
            parent_id=org_mfg.id,
            name="五轴CNC机加精密组",
            code="TEAM_CNC",
            category="WORKSHOP",
            dingtalk_dept_id="1006",
            dingtalk_parent_id="1005",
            sort_order=21
        )
        org_asm = Organize(
            parent_id=org_mfg.id,
            name="超高压爆破总装调试组",
            code="TEAM_ASM",
            category="WORKSHOP",
            dingtalk_dept_id="1007",
            dingtalk_parent_id="1005",
            sort_order=22
        )

        org_qa = Organize(
            parent_id=org_root.id,
            name="品质与安全保障部",
            code="DEPT_QA",
            category="DEPARTMENT",
            dingtalk_dept_id="1008",
            dingtalk_parent_id="1001",
            sort_order=30
        )

        org_pmc = Organize(
            parent_id=org_root.id,
            name="生产计划与供应链部",
            code="DEPT_PMC",
            category="DEPARTMENT",
            dingtalk_dept_id="1009",
            dingtalk_parent_id="1001",
            sort_order=40
        )

        db.add_all([org_cnc, org_asm, org_qa, org_pmc])
        db.commit()

    # 2. 初始化岗位字典
    if db.query(Position).count() == 0:
        print("开始初始化岗位字典...")
        rd_dept = db.query(Organize).filter(Organize.code == "DEPT_RD").first()
        plc_dept = db.query(Organize).filter(Organize.code == "DEPT_PLC").first()
        mech_dept = db.query(Organize).filter(Organize.code == "DEPT_MECH").first()
        cnc_dept = db.query(Organize).filter(Organize.code == "TEAM_CNC").first()
        asm_dept = db.query(Organize).filter(Organize.code == "TEAM_ASM").first()
        qa_dept = db.query(Organize).filter(Organize.code == "DEPT_QA").first()
        pmc_dept = db.query(Organize).filter(Organize.code == "DEPT_PMC").first()

        positions = [
            Position(code="POS_CTO", name="技术总监/总工程师", organize_id=rd_dept.id if rd_dept else None, category="高管类", sort_order=1),
            Position(code="POS_PLC_ENG", name="PLC电气控制工程师", organize_id=plc_dept.id if plc_dept else None, category="技术类", sort_order=2),
            Position(code="POS_MECH_ENG", name="高压流体机械工程师", organize_id=mech_dept.id if mech_dept else None, category="技术类", sort_order=3),
            Position(code="POS_CNC_LEAD", name="五轴CNC加工中心组长", organize_id=cnc_dept.id if cnc_dept else None, category="生产类", sort_order=4),
            Position(code="POS_ASM_OP", name="打压总装调试技师", organize_id=asm_dept.id if asm_dept else None, category="生产类", sort_order=5),
            Position(code="POS_QC_LEAD", name="高压特检质检主管", organize_id=qa_dept.id if qa_dept else None, category="质检类", sort_order=6),
            Position(code="POS_PMC_MGR", name="生产计划PMC专员", organize_id=pmc_dept.id if pmc_dept else None, category="职能类", sort_order=7),
        ]
        db.add_all(positions)
        db.commit()

        roles = [
            Role(code="ADMIN", name="超级管理员", category="全局角色", data_scope="ALL", description="具备系统管理、全局配置、组织架构与权限管控全部权限", sort_order=1),
            Role(code="ENGINEER", name="研发工程师", category="业务角色", data_scope="ALL", description="具备PLM物料图纸创建、多级BOM设计及工程变更权限", sort_order=2),
            Role(code="OPERATOR", name="车间操作工", category="工位角色", data_scope="SELF", description="具备MES工位扫码报工、图纸查看与设备打压测试执行权限", sort_order=3),
            Role(code="QC", name="质量检验员", category="业务角色", data_scope="DEPT_AND_CHILD", description="具备打压曲线合格判定、质量报检与校验证书出具权限", sort_order=4),
            Role(code="SALES", name="计划与销售", category="业务角色", data_scope="ALL", description="具备ERP项目订单管理、物料需求核算与交付追踪权限", sort_order=5),
            Role(code="PDM_DOC_ADMIN", name="PDM图文档管理员", category="业务角色", data_scope="ALL", description="PDM先行启用：只开图文档管理（除删除）与物料查看，不含BOM/ECN/CAPP等其他PLM菜单", sort_order=6),
            Role(code="PDM_DOC_READER", name="PDM图文档查阅者", category="业务角色", data_scope="ALL", description="PDM先行启用：只开图文档查看与借阅", sort_order=7),
            Role(code="AFTER_SALES", name="售后服务工程师", category="业务角色", data_scope="ALL", description="具备ASM现场终验收审批、售后工单处理定责与远程诊断运维全部权限", sort_order=8),
        ]
        db.add_all(roles)
        db.commit()

    # 3.5 初始化权限资源树与角色授权
    from app.services.permission_service import permission_service
    permission_service.init_system_permissions(db, force_refresh=True)

    # 3.6 初始化数据中心基准数据类型、控件映射、基准字段、默认主数据源与数据集
    from app.services.data_center_service import data_center_service
    data_center_service.init_data_center_defaults(db)

    # 3.7 初始化动态表单设计器 3 大预置制造行业模板
    from app.services.form_design_service import form_design_service
    form_design_service.init_preset_forms(db)

    # 4. 初始化/关联员工
    rd_dept = db.query(Organize).filter(Organize.code == "DEPT_RD").first()
    plc_dept = db.query(Organize).filter(Organize.code == "DEPT_PLC").first()
    cnc_dept = db.query(Organize).filter(Organize.code == "TEAM_CNC").first()
    qa_dept = db.query(Organize).filter(Organize.code == "DEPT_QA").first()

    pos_cto = db.query(Position).filter(Position.code == "POS_CTO").first()
    pos_plc = db.query(Position).filter(Position.code == "POS_PLC_ENG").first()
    pos_cnc = db.query(Position).filter(Position.code == "POS_CNC_LEAD").first()
    pos_qa = db.query(Position).filter(Position.code == "POS_QC_LEAD").first()

    admin_role = db.query(Role).filter(Role.code == "ADMIN").first()
    eng_role = db.query(Role).filter(Role.code == "ENGINEER").first()
    op_role = db.query(Role).filter(Role.code == "OPERATOR").first()
    qc_role = db.query(Role).filter(Role.code == "QC").first()
    pdm_admin_role = db.query(Role).filter(Role.code == "PDM_DOC_ADMIN").first()
    pdm_reader_role = db.query(Role).filter(Role.code == "PDM_DOC_READER").first()

    core_users = [
        {
            "username": "admin",
            "name": "邱富彬",
            "dingtalk_userid": "ding_001",
            "organize_id": rd_dept.id if rd_dept else None,
            "position_id": pos_cto.id if pos_cto else None,
            "department": "技术研发中心",
            "role": "ADMIN",
            "mobile": "13800000001",
            "email": "zhang.tech@manufacturing.com",
            "role_obj": admin_role
        },
        {
            "username": "mechanic",
            "name": "李师傅",
            "dingtalk_userid": "ding_002",
            "organize_id": cnc_dept.id if cnc_dept else None,
            "position_id": pos_cnc.id if pos_cnc else None,
            "department": "机加车间",
            "role": "OPERATOR",
            "mobile": "13800000002",
            "email": "li.cnc@manufacturing.com",
            "role_obj": op_role
        },
        {
            "username": "electrician",
            "name": "王工",
            "dingtalk_userid": "ding_003",
            "organize_id": plc_dept.id if plc_dept else None,
            "position_id": pos_plc.id if pos_plc else None,
            "department": "自动化调试部",
            "role": "ENGINEER",
            "mobile": "13800000003",
            "email": "wang.plc@manufacturing.com",
            "role_obj": eng_role
        },
        {
            "username": "qc",
            "name": "赵主管",
            "dingtalk_userid": "ding_004",
            "organize_id": qa_dept.id if qa_dept else None,
            "position_id": pos_qa.id if pos_qa else None,
            "department": "品质保障部",
            "role": "QC",
            "mobile": "13800000004",
            "email": "zhao.qa@manufacturing.com",
            "role_obj": qc_role
        },
        {
            "username": "pdm_reader",
            "name": "图文档查阅员",
            "dingtalk_userid": "ding_005",
            "organize_id": rd_dept.id if rd_dept else None,
            "position_id": None,
            "department": "技术研发中心",
            "role": "PDM_DOC_READER",
            "mobile": "13800000005",
            "email": "pdm.reader@manufacturing.com",
            "role_obj": pdm_reader_role
        }
    ]

    for u_info in core_users:
        u_exist = db.query(User).filter(User.username == u_info["username"]).first()
        if not u_exist:
            u_exist = User(
                username=u_info["username"],
                name=u_info["name"],
                dingtalk_userid=u_info["dingtalk_userid"],
                organize_id=u_info["organize_id"],
                position_id=u_info["position_id"],
                department=u_info["department"],
                role=u_info["role"],
                mobile=u_info["mobile"],
                email=u_info["email"],
                hashed_password=get_password_hash("123456"),
                is_active=True
            )
            db.add(u_exist)
            db.flush()
        else:
            if not u_exist.hashed_password:
                u_exist.hashed_password = get_password_hash("123456")
            if not u_exist.organize_id and u_info["organize_id"]:
                u_exist.organize_id = u_info["organize_id"]
            if not u_exist.position_id and u_info["position_id"]:
                u_exist.position_id = u_info["position_id"]
            u_exist.is_active = True

        r_obj = u_info.get("role_obj")
        if r_obj:
            has_ur = db.query(UserRole).filter(UserRole.user_id == u_exist.id, UserRole.role_id == r_obj.id).first()
            if not has_ur:
                db.add(UserRole(user_id=u_exist.id, role_id=r_obj.id))

    # 同时确保 admin (邱富彬) 密码与超级管理员权限
    # 注意：勿用硬编码 id=5 —— 新增用户会占用该 id，曾导致 pdm_reader 被误授 ADMIN。
    u5 = db.query(User).filter(User.username == "admin").first()
    if u5:
        if not u5.hashed_password:
            u5.hashed_password = get_password_hash("123456")
        u5.is_active = True
        if admin_role:
            has_ur5 = db.query(UserRole).filter(UserRole.user_id == u5.id, UserRole.role_id == admin_role.id).first()
            if not has_ur5:
                db.add(UserRole(user_id=u5.id, role_id=admin_role.id))

    db.commit()

    # 5. 初始化物料、版本链、图文档、BOM、工单等原有演示数据
    if db.query(Material).count() == 0:
        print('开始写入对标 Teamcenter/SAP 的物料版本链、图文档一等对象与 BOM 家族谱系数据...')
        from app.models.document import Document, DocumentRevision
        from app.models.material import ItemRevision

        # 5.1 初始化受控图文档对象
        doc_pte = Document(doc_code='DOC-DWG-PTE-2026', doc_name='70MPa 气驱智能液压爆破试验台总装工程图', doc_type='2D_CAD', security_level='INTERNAL', notes='非标爆破试验台二维总体装配蓝图')
        doc_vb = Document(doc_code='DOC-DWG-M-VB-01', doc_name='高压不锈钢集成阀块体加工详图', doc_type='2D_CAD', security_level='INTERNAL', notes='五轴精密机加加工图纸，含超高压密封公差')
        db.add_all([doc_pte, doc_vb])
        db.flush()

        doc_rev_pte = DocumentRevision(document_id=doc_pte.id, revision='A', lifecycle_state='RELEASED', file_name='DWG-PTE-2026-A.dwg', file_path='/uploads/documents/DWG-PTE-2026-A.dwg', file_size=3451200, file_ext='.dwg', is_current=True)
        doc_rev_vb = DocumentRevision(document_id=doc_vb.id, revision='A', lifecycle_state='RELEASED', file_name='DWG-M-VB-01-A.dwg', file_path='/uploads/documents/DWG-M-VB-01-A.dwg', file_size=1824000, file_ext='.dwg', is_current=True)
        db.add_all([doc_rev_pte, doc_rev_vb])
        db.flush()

        doc_pte.current_revision_id = doc_rev_pte.id
        doc_vb.current_revision_id = doc_rev_vb.id
        db.commit()

        # 5.2 初始化符合规范的物料主档与版本行 (类别: CP, BJ, LJ, WG, BZ; 编码水力自洽)
        m_product = Material(
            code='JT75-120/35',
            norm_code='JT75-120-35',
            name='JT75型高压往复泵测试机组',
            category='CP',
            unit='台',
            sort_code=10,
            notes='标准往复泵机型，功率75kW，流量120L/min，额定压力35MPa'
        )
        m_valve_assy = Material(
            code='ZF.0',
            norm_code='ZF.0',
            name='总阀集成装配体总成',
            category='BJ',
            unit='套',
            sort_code=20,
            notes='独立部件族总成，五轴加工精密阀体配高压密封'
        )
        m_valve_body = Material(
            code='ZF.1-01',
            norm_code='ZF.1-01',
            name='高压不锈钢精密主阀体',
            category='LJ',
            unit='件',
            sort_code=30,
            notes='316L精密锻造镗孔，耐压100MPa'
        )
        m_plc = Material(
            code='WG-00001',
            norm_code='WG-00001',
            name='西门子 S7-1200 CPU 1214C + 模拟量输入模块',
            category='WG',
            unit='套',
            sort_code=40
        )
        m_sensor = Material(
            code='WG-00002',
            norm_code='WG-00002',
            name='高频高精度数字压力变送器',
            category='WG',
            unit='支',
            sort_code=50
        )
        m_bolt = Material(
            code='GBT70.1-M10X50-8.8',
            norm_code='GBT70.1-M10X50-8.8',
            name='内六角圆柱头螺钉 M10X50 8.8级',
            category='BZ',
            unit='件',
            sort_code=60
        )

        db.add_all([m_product, m_valve_assy, m_valve_body, m_plc, m_sensor, m_bolt])
        db.flush()

        # 为各物料创建初始工程设计版本 (ItemRevision A)，关联受控图文档对象
        r_product = ItemRevision(item_id=m_product.id, revision='A', lifecycle_state='RELEASED', spec='120L/min, 35MPa, 75kW', pressure_rating='35MPa', document_id=doc_pte.id, doc_revision_id=doc_rev_pte.id, stock_qty=2, cost_price=128000.0, is_current=True)
        r_va = ItemRevision(item_id=m_valve_assy.id, revision='A', lifecycle_state='RELEASED', spec='450x300x180mm, 7孔位, 接口G3/8', material_type='316L奥氏体不锈钢', pressure_rating='70MPa', document_id=doc_vb.id, doc_revision_id=doc_rev_vb.id, stock_qty=5, cost_price=8600.0, is_current=True)
        r_vb = ItemRevision(item_id=m_valve_body.id, revision='A', lifecycle_state='RELEASED', spec='阀体毛坯与精镗加工', material_type='316L奥氏体不锈钢', pressure_rating='100MPa', stock_qty=8, cost_price=3600.0, is_current=True)
        r_plc = ItemRevision(item_id=m_plc.id, revision='A', lifecycle_state='RELEASED', spec='DC/DC/DC, 14DI/10DO, 2AI + SM1231 4AI', stock_qty=4, cost_price=4200.0, is_current=True)
        r_sensor = ItemRevision(item_id=m_sensor.id, revision='A', lifecycle_state='RELEASED', spec='量程 0-100MPa, 精度 0.1%FS, 输出 4-20mA', pressure_rating='100MPa', stock_qty=12, cost_price=2400.0, is_current=True)
        r_bolt = ItemRevision(item_id=m_bolt.id, revision='A', lifecycle_state='RELEASED', spec='M10X50', material_type='8.8级合金钢', stock_qty=200, cost_price=4.5, is_current=True)

        db.add_all([r_product, r_va, r_vb, r_plc, r_sensor, r_bolt])
        db.flush()

        m_product.current_revision_id = r_product.id
        m_valve_assy.current_revision_id = r_va.id
        m_valve_body.current_revision_id = r_vb.id
        m_plc.current_revision_id = r_plc.id
        m_sensor.current_revision_id = r_sensor.id
        m_bolt.current_revision_id = r_bolt.id
        db.commit()

        bom_root = BOMHeader(
            bom_family_id='BOM-FAM-JT75-120-35',
            bom_code='BOM-JT75-120-35-V1.0',
            material_id=m_product.id,
            item_revision_id=r_product.id,
            bom_type='MBOM',
            version='V1.0',
            status='RELEASED',
            is_current_effective=True,
            notes='JT75往复泵标准生产BOM，包含阀总成、传感器及PLC控制单元'
        )
        db.add(bom_root)
        db.flush()

        bom_items = [
            BOMItem(bom_id=bom_root.id, child_material_id=m_valve_assy.id, child_revision_id=r_va.id, quantity=1.0, unit='套', position_no='10', process_notes='总阀核心分配单元'),
            BOMItem(bom_id=bom_root.id, child_material_id=m_plc.id, child_revision_id=r_plc.id, quantity=1.0, unit='套', position_no='20', process_notes='安装于强电隔离电控箱，预装组态程序'),
            BOMItem(bom_id=bom_root.id, child_material_id=m_sensor.id, child_revision_id=r_sensor.id, quantity=2.0, unit='支', position_no='30', process_notes='双通道冗余压力采集'),
            BOMItem(bom_id=bom_root.id, child_material_id=m_bolt.id, child_revision_id=r_bolt.id, quantity=12.0, unit='件', position_no='40', process_notes='法兰连接紧固螺栓'),
        ]
        db.add_all(bom_items)

        bom_sub = BOMHeader(
            bom_family_id='BOM-FAM-ZF-0',
            bom_code='BOM-ZF-0-V1.0',
            material_id=m_valve_assy.id,
            item_revision_id=r_va.id,
            bom_type='MBOM',
            version='V1.0',
            status='RELEASED',
            is_current_effective=True,
            notes='总阀集成装配体下级BOM'
        )
        db.add(bom_sub)
        db.flush()
        db.add(BOMItem(bom_id=bom_sub.id, child_material_id=m_valve_body.id, child_revision_id=r_vb.id, quantity=1.0, unit='件', position_no='01', process_notes='精密精镗主阀体'))
        db.commit()

        # 客户主数据
        c_casic = Customer(
            customer_code='CUST-CASIC-01',
            customer_name='中国航天科工某研究所',
            short_name='航天三院',
            industry='航空航天',
            contact_person='刘部长',
            contact_phone='13800138001',
            email='casic_lab@space.cn',
            address='北京市海淀区航天城',
            version='V1.0',
            sort_code=10,
            status=1,
            notes='航天重点高压试验台项目定制'
        )
        c_avic = Customer(
            customer_code='CUST-AVIC-02',
            customer_name='中国航空工业某机载系统研制中心',
            short_name='航空机载',
            industry='航空机载',
            contact_person='赵总师',
            contact_phone='13900139002',
            email='avic_sys@avia.cn',
            address='陕西省西安市阎良区',
            version='V1.0',
            sort_code=20,
            status=1,
            notes='液压管路脉冲疲劳检测台'
        )
        db.add_all([c_casic, c_avic])
        db.flush()

        # 供应商主数据
        s_maxpro = Supplier(
            supplier_code='SUP-MAXPRO-01',
            supplier_name='德国MAXPRO高压流体技术有限公司',
            short_name='MAXPRO',
            supplier_type='STANDARD_PARTS',
            contact_person='Hans Schmidt',
            contact_phone='021-68888888',
            email='sales@maxpro.de',
            address='上海市浦东新区张江高科园区',
            version='V1.0',
            sort_code=10,
            status=1,
            notes='进口气驱液体高压增压泵'
        )
        s_baosteel = Supplier(
            supplier_code='SUP-BAO-02',
            supplier_name='宝武特种合金材料股份有限公司',
            short_name='宝武特材',
            supplier_type='RAW_MATERIAL',
            contact_person='王经理',
            contact_phone='13700137003',
            email='steel_sales@baowu.com',
            address='上海市宝山区',
            version='V1.0',
            sort_code=20,
            status=1,
            notes='316L高压无缝锻件与厚壁管'
        )
        db.add_all([s_maxpro, s_baosteel])
        db.flush()

        # 仓库与库位主数据
        wh_main = Warehouse(
            warehouse_code='WH-MAIN',
            warehouse_name='总厂装配中心主库',
            warehouse_type='RAW_AND_FINISHED',
            is_default=True,
            manager_name='孙仓管',
            location_desc='1号厂房西区',
            version='V1.0',
            sort_code=10,
            status=1,
            notes='非标定制设备总装主仓'
        )
        wh_out = Warehouse(
            warehouse_code='WH-OUTSOURCE',
            warehouse_name='外协外购暂存库',
            warehouse_type='RAW',
            is_default=False,
            manager_name='赵保管',
            location_desc='2号厂房北区',
            version='V1.0',
            sort_code=20,
            status=1,
            notes='外协热处理/镀层暂存'
        )
        db.add_all([wh_main, wh_out])
        db.flush()

        loc1 = StorageLocation(warehouse_id=wh_main.id, location_code='LOC-A01-01', location_name='高压标准件立体仓A区01架', is_default=True, sort_code=10)
        loc2 = StorageLocation(warehouse_id=wh_main.id, location_code='LOC-RAW-01', location_name='不锈钢棒材原材料区', is_default=False, sort_code=20)
        loc3 = StorageLocation(warehouse_id=wh_main.id, location_code='LOC-FIN-01', location_name='试验台成品整机就位区', is_default=False, sort_code=30)
        db.add_all([loc1, loc2, loc3])
        db.flush()

        # 标准工序主数据
        op_cut = Operation(op_code='OP-10-CUT', op_name='下料工步', work_center='下料工段', standard_hours=1.5, sort_order=10)
        op_cnc = Operation(op_code='OP-20-CNC', op_name='CNC精密机加', work_center='机加工段', standard_hours=4.0, sort_order=20)
        op_weld = Operation(op_code='OP-30-WELD', op_name='高压管路焊接', work_center='焊接工段', standard_hours=2.0, sort_order=30)
        op_heat = Operation(op_code='OP-40-HEAT', op_name='表面热处理/镀层', work_center='外协工段', standard_hours=8.0, sort_order=40)
        op_assy = Operation(op_code='OP-50-ASSY', op_name='机械总装配', work_center='装配工段', standard_hours=3.5, sort_order=50)
        op_elec = Operation(op_code='OP-60-ELEC', op_name='电气接线与PLC', work_center='电气工段', standard_hours=3.0, sort_order=60)
        op_test = Operation(op_code='OP-70-TEST', op_name='水压打压与保压测试', work_center='特种测试站', standard_hours=2.0, is_quality_check_point=True, sort_order=70)
        op_debug = Operation(op_code='OP-80-DEBUG', op_name='上位机组态联调', work_center='调试工段', standard_hours=2.5, is_quality_check_point=True, sort_order=80)
        db.add_all([op_cut, op_cnc, op_weld, op_heat, op_assy, op_elec, op_test, op_debug])
        db.flush()

        u_admin = db.query(User).filter(User.username == 'admin').first()
        u_cnc = db.query(User).filter(User.username == 'mechanic').first()
        u_plc = db.query(User).filter(User.username == 'electrician').first()
        u_qc = db.query(User).filter(User.username == 'qc').first()

        proj = Project(
            project_no='PRJ-2026-0801',
            name='某航天科工 70MPa 气瓶爆破水压试验台定制项目',
            customer_id=c_casic.id,
            customer='中国航天科工某研究所',
            delivery_date=datetime.date.today() + datetime.timedelta(days=25),
            status='IN_PRODUCTION',
            total_amount=285000.0,
            target_material_id=m_product.id,
            bom_id=bom_root.id,
            manager_id=u_admin.id,
            manager_name='邱富彬(系统管理/技术总监)',
            notes='客户要求出具完整的保压600秒实测曲线及国家标准检测合格证'
        )
        db.add(proj)
        db.commit()

        wo1 = WorkOrder(
            order_no='WO-2026-0818-01',
            project_id=proj.id,
            material_id=m_valve_body.id,
            plan_qty=1.0,
            completed_qty=0.0,
            operation_id=op_cnc.id,
            current_step='CNC精密机加',
            manager_id=u_admin.id,
            manager_name=u_admin.name,
            dingtalk_manager_id=u_admin.dingtalk_userid,
            status='IN_PROGRESS',
            priority='URGENT'
        )
        wo2 = WorkOrder(
            order_no='WO-2026-0818-02',
            project_id=proj.id,
            material_id=m_product.id,
            plan_qty=1.0,
            completed_qty=0.0,
            operation_id=op_debug.id,
            current_step='上位机组态联调',
            manager_id=u_admin.id,
            manager_name=u_admin.name,
            dingtalk_manager_id=u_admin.dingtalk_userid,
            status='IN_PROGRESS',
            priority='NORMAL'
        )
        db.add_all([wo1, wo2])
        db.commit()

        report1 = WorkReport(
            work_order_id=wo1.id,
            operation_id=op_cut.id,
            step_name='下料工步',
            user_id=u_cnc.id,
            worker_id=u_cnc.username,
            dingtalk_userid=u_cnc.dingtalk_userid,
            worker_name='李师傅(CNC机加组长)',
            report_qty=1.0,
            scrap_qty=0.0,
            hours_spent=2.5,
            notes='316L 棒料带锯下料尺寸公差合格'
        )
        db.add(report1)
        db.commit()

        curve_points = []
        for t in range(0, 61, 5):
            p = round((t / 60.0) * 72.5, 2)
            curve_points.append({'time': t, 'pressure': p})
        for t in range(65, 361, 15):
            p = round(72.5 - (t - 60) * (0.3 / 300.0), 2)
            curve_points.append({'time': t, 'pressure': p})
        curve_points.append({'time': 370, 'pressure': 15.2})
        curve_points.append({'time': 380, 'pressure': 0.0})

        test_rec = PressureTestRecord(
            sn_code='SN-PTE-202608-001',
            project_id=proj.id,
            work_order_id=wo2.id,
            test_type='超高压水压耐压试验 (70MPa标定)',
            target_pressure_mpa=70.0,
            hold_time_seconds=300,
            allow_drop_mpa=0.5,
            actual_max_pressure=72.5,
            actual_drop_mpa=0.3,
            result='PASS',
            curve_data=curve_points,
            operator_id=u_admin.id,
            operator_name='邱富彬(试验操作员/总工)',
            inspector_id=u_admin.id,
            inspector_name='赵主管(总检验收员)',
            dingtalk_userid=u_admin.dingtalk_userid,
            cert_no='CALIB-20260824-0001',
            notes='系统自动判定合格。无渗漏，保压降压值在国家特种设备压力检测合格范围内。'
        )
        db.add(test_rec)
        db.commit()

        # 5.3 初始化 ECN 工程变更示例单据
        from app.models.ecn import ECN, ECNAffectedItem
        ecn_demo = ECN(
            ecn_no='ECN-20260828-001',
            title='高压集成阀块密封槽公差精度升级与主装BOM关联改版',
            change_type='DESIGN',
            change_reason='现场保压测试反馈：在100MPa极限工况下，原密封圈槽位存在微渗漏风险，需将密封槽公差由±0.05mm收紧至±0.02mm，并同步升级总装工程图与制造BOM。',
            urgency_level='URGENT',
            status='EXECUTING',
            applicant_name='邱富彬(技术总监)',
            reviewer_name='总工程师(审批人)',
            review_opinion='同意变更方案。请CNC机加工段按新图纸执行，并做好首件打压测试。',
            apply_time=datetime.datetime.utcnow() - datetime.timedelta(days=2),
            review_time=datetime.datetime.utcnow() - datetime.timedelta(days=1),
            notes='Teamcenter CMII 四步受控变更流程演示单据'
        )
        db.add(ecn_demo)
        db.flush()

        aff1 = ECNAffectedItem(
            ecn_id=ecn_demo.id,
            object_type='MATERIAL',
            object_id=m_valve_body.id,
            object_code=m_valve_body.code,
            object_name=m_valve_body.name,
            before_revision='A',
            before_revision_id=r_vb.id,
            after_revision='B',
            change_action='REVISE_UPGRADE',
            execution_status='IN_PROGRESS',
            change_desc='升级密封槽加工精度与表面粗糙度要求'
        )
        aff2 = ECNAffectedItem(
            ecn_id=ecn_demo.id,
            object_type='DOCUMENT',
            object_id=doc_vb.id,
            object_code=doc_vb.doc_code,
            object_name=doc_vb.doc_name,
            before_revision='A',
            before_revision_id=doc_rev_vb.id,
            after_revision='B',
            change_action='REVISE_UPGRADE',
            execution_status='PENDING',
            change_desc='更新CAD二维详图尺寸标注'
        )
        db.add_all([aff1, aff2])
        db.commit()

    print('组织架构与生产演示数据准备就绪！')
    db.close()

if __name__ == '__main__':
    init_seed_data()
