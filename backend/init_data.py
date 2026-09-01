import datetime

from app.core.database import Base, SessionLocal, engine
from app.models import (
    BOMHeader,
    BOMItem,
    Material,
    Organize,
    Position,
    PressureTestRecord,
    Project,
    Role,
    User,
    UserRole,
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
        ]
        db.add_all(roles)
        db.commit()

    # 3.5 初始化权限资源树与角色授权
    from app.services.permission_service import permission_service
    permission_service.init_system_permissions(db)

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

    if db.query(User).count() == 0:
        print("开始初始化基础员工...")
        users = [
            User(
                username='admin', name='张工', dingtalk_userid='ding_001',
                organize_id=rd_dept.id if rd_dept else None, position_id=pos_cto.id if pos_cto else None,
                department='技术研发中心', role='ADMIN', mobile='13800000001', email='zhang.tech@manufacturing.com'
            ),
            User(
                username='mechanic', name='李师傅', dingtalk_userid='ding_002',
                organize_id=cnc_dept.id if cnc_dept else None, position_id=pos_cnc.id if pos_cnc else None,
                department='机加车间', role='OPERATOR', mobile='13800000002', email='li.cnc@manufacturing.com'
            ),
            User(
                username='electrician', name='王工', dingtalk_userid='ding_003',
                organize_id=plc_dept.id if plc_dept else None, position_id=pos_plc.id if pos_plc else None,
                department='自动化调试部', role='ENGINEER', mobile='13800000003', email='wang.plc@manufacturing.com'
            ),
            User(
                username='qc', name='赵主管', dingtalk_userid='ding_004',
                organize_id=qa_dept.id if qa_dept else None, position_id=pos_qa.id if pos_qa else None,
                department='品质保障部', role='QC', mobile='13800000004', email='zhao.qa@manufacturing.com'
            ),
        ]
        db.add_all(users)
        db.commit()

        # 关联角色
        for u, r in [(users[0], admin_role), (users[1], op_role), (users[2], eng_role), (users[3], qc_role)]:
            if r:
                db.add(UserRole(user_id=u.id, role_id=r.id))
        db.commit()
    else:
        # 如果已有用户但未关联组织，补充关联
        u_admin = db.query(User).filter(User.username == "admin").first()
        if u_admin and not u_admin.organize_id and rd_dept:
            u_admin.organize_id = rd_dept.id
            u_admin.position_id = pos_cto.id if pos_cto else None
        u_mech = db.query(User).filter(User.username == "mechanic").first()
        if u_mech and not u_mech.organize_id and cnc_dept:
            u_mech.organize_id = cnc_dept.id
            u_mech.position_id = pos_cnc.id if pos_cnc else None
        u_elec = db.query(User).filter(User.username == "electrician").first()
        if u_elec and not u_elec.organize_id and plc_dept:
            u_elec.organize_id = plc_dept.id
            u_elec.position_id = pos_plc.id if pos_plc else None
        u_qc = db.query(User).filter(User.username == "qc").first()
        if u_qc and not u_qc.organize_id and qa_dept:
            u_qc.organize_id = qa_dept.id
            u_qc.position_id = pos_qa.id if pos_qa else None
        db.commit()

    # 5. 初始化物料、BOM、工单等原有演示数据
    if db.query(Material).count() == 0:
        print('开始写入压力检测设备物料与BOM数据...')
        m_product = Material(
            code='PRD-PTE-70MPA',
            name='70MPa 气驱智能液压爆破试验台',
            spec='Max 105MPa, 流量 4.2L/min, 计算机组态控制',
            category='PRODUCT',
            unit='台',
            pressure_rating='70MPa',
            drawing_no='DWG-PTE-2026',
            stock_qty=2,
            cost_price=128000.0,
            notes='标准非标定制机型，含防护防爆箱体与高精度压力变送器'
        )

        m_valve_block = Material(
            code='MFG-VB-001',
            name='高压不锈钢集成阀块体',
            spec='450x300x180mm, 7孔位, 接口G3/8',
            category='SELF_MADE',
            unit='件',
            material_type='316L奥氏体不锈钢',
            pressure_rating='100MPa',
            drawing_no='DWG-M-VB-01',
            stock_qty=8,
            cost_price=3600.0,
            notes='五轴加工中心精密镗孔加工，需打压预检测'
        )

        m_pump = Material(
            code='BUY-PUMP-MAXPRO',
            name='气动增压泵',
            spec='增压比 1:120, 进气压力 0.3-0.8MPa',
            category='PURCHASED',
            unit='台',
            material_type='进口/外购标准件',
            pressure_rating='140MPa',
            stock_qty=5,
            cost_price=18500.0
        )

        m_sensor = Material(
            code='BUY-PT-01',
            name='高频高精度压力变送器',
            spec='量程 0-100MPa, 精度 0.1%FS, 输出 4-20mA',
            category='PURCHASED',
            unit='支',
            pressure_rating='100MPa',
            stock_qty=12,
            cost_price=2400.0
        )

        m_plc = Material(
            code='BUY-PLC-S7-1200',
            name='西门子 S7-1200 CPU 1214C + 模拟量输入模块',
            spec='DC/DC/DC, 14DI/10DO, 2AI + SM1231 4AI',
            category='PURCHASED',
            unit='套',
            stock_qty=4,
            cost_price=4200.0
        )

        m_heat_treat = Material(
            code='OUT-HT-01',
            name='阀体高频淬火与外协镀镍',
            spec='硬度 HRC52-55, 表面防腐镍层 20um',
            category='OUTSOURCED',
            unit='件',
            stock_qty=20,
            cost_price=450.0
        )

        db.add_all([m_product, m_valve_block, m_pump, m_sensor, m_plc, m_heat_treat])
        db.commit()

        bom_root = BOMHeader(
            bom_code='BOM-PTE-70MPA-V1.0',
            material_id=m_product.id,
            version='V1.0',
            status='RELEASED',
            notes='标准生产BOM，包含阀体、气驱泵、传感器及PLC控制单元'
        )
        db.add(bom_root)
        db.flush()

        bom_items = [
            BOMItem(bom_id=bom_root.id, child_material_id=m_valve_block.id, quantity=1.0, position_no='10', process_notes='主水路分配核心，需保证内部无毛刺'),
            BOMItem(bom_id=bom_root.id, child_material_id=m_pump.id, quantity=1.0, position_no='20', process_notes='安装于减震底板，气源入口加装油雾过滤器'),
            BOMItem(bom_id=bom_root.id, child_material_id=m_sensor.id, quantity=2.0, position_no='30', process_notes='双通道冗余压力采集，螺纹密封需用厌氧胶'),
            BOMItem(bom_id=bom_root.id, child_material_id=m_plc.id, quantity=1.0, position_no='40', process_notes='安装于强电隔离电控箱，预装Modbus通信组态程序'),
        ]
        db.add_all(bom_items)

        bom_sub = BOMHeader(
            bom_code='BOM-VB-SUB-V1.0',
            material_id=m_valve_block.id,
            version='V1.0',
            status='RELEASED',
            notes='阀块半成品加工至成品所需工序物料'
        )
        db.add(bom_sub)
        db.flush()
        db.add(BOMItem(bom_id=bom_sub.id, child_material_id=m_heat_treat.id, quantity=1.0, position_no='A-01', process_notes='机加完成后送外协镀镍防腐'))
        db.commit()

        proj = Project(
            project_no='PRJ-2026-0801',
            name='某航天科工 70MPa 气瓶爆破水压试验台定制项目',
            customer='中国航天科工某研究所',
            delivery_date=datetime.date.today() + datetime.timedelta(days=25),
            status='IN_PRODUCTION',
            total_amount=285000.0,
            target_material_id=m_product.id,
            bom_id=bom_root.id,
            manager_name='张工(系统管理/技术总监)',
            notes='客户要求出具完整的保压600秒实测曲线及国家标准检测合格证'
        )
        db.add(proj)
        db.commit()

        wo1 = WorkOrder(
            order_no='WO-2026-0818-01',
            project_id=proj.id,
            material_id=m_valve_block.id,
            plan_qty=1.0,
            completed_qty=0.0,
            current_step='CNC机加',
            status='IN_PROGRESS',
            priority='URGENT'
        )
        wo2 = WorkOrder(
            order_no='WO-2026-0818-02',
            project_id=proj.id,
            material_id=m_product.id,
            plan_qty=1.0,
            completed_qty=0.0,
            current_step='组态联调',
            status='IN_PROGRESS',
            priority='NORMAL'
        )
        db.add_all([wo1, wo2])
        db.commit()

        report1 = WorkReport(
            work_order_id=wo1.id,
            step_name='下料',
            worker_id='ding_002',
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
            operator_name='王工(PLC/电气工程师)',
            inspector_name='赵主管(质检部)',
            cert_no='CALIB-20260824-0001',
            notes='系统自动判定合格。无渗漏，保压降压值在国家特种设备压力检测合格范围内。'
        )
        db.add(test_rec)
        db.commit()

    print('组织架构与生产演示数据准备就绪！')
    db.close()

if __name__ == '__main__':
    init_seed_data()
