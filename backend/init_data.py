import datetime
from app.core.database import SessionLocal, engine, Base
from app.models import User, Material, BOMHeader, BOMItem, Project, WorkOrder, WorkReport, PressureTestRecord

def init_seed_data():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(User).count() > 0:
        print('数据已存在，跳过初始化。')
        db.close()
        return

    print('开始写入压力检测设备行业演示数据...')

    users = [
        User(username='admin', name='张工(系统管理/技术总监)', dingtalk_userid='ding_001', department='技术研发部', role='ADMIN'),
        User(username='mechanic', name='李师傅(CNC机加组长)', dingtalk_userid='ding_002', department='机加车间', role='OPERATOR'),
        User(username='electrician', name='王工(PLC/电气工程师)', dingtalk_userid='ding_003', department='自动化调试部', role='ENGINEER'),
        User(username='qc', name='赵主管(质检部)', dingtalk_userid='ding_004', department='品质保障部', role='QC'),
    ]
    db.add_all(users)
    db.commit()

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

    print('示例数据初始化成功！')
    db.close()

if __name__ == '__main__':
    init_seed_data()
