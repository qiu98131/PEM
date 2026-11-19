import datetime
import sys

sys.path.insert(0, r"c:\Users\Bincoo\Desktop\PLM\backend")

from app.core.database import SessionLocal
from app.models import (
    ECN,
    AndonEvent,
    AsBuiltGenealogy,
    BOMHeader,
    BOMItem,
    CommissioningRecord,
    Customer,
    DocDistribution,
    ECNAffectedItem,
    EquipmentAsset,
    Material,
    OperationExecution,
    PressureTestRecord,
    Project,
    ProposalReview,
    QualityInspection,
    Quotation,
    SalesOrder,
    ServiceKit,
    ServiceKitItem,
    ShippingOrder,
    SolutionProposal,
    SuperBOMRule,
    Supplier,
    TechnicalAgreement,
    TechNotice,
    TechNoticeItem,
    Traveler,
    User,
    WorkCenter,
    WorkOrder,
)


def seed_all():
    db = SessionLocal()
    try:
        print(">>> [1/10] 获取系统核心基线主数据...")
        admin = db.query(User).filter(User.username == "admin").first() or db.query(User).first()
        cust = db.query(Customer).first()
        supp = db.query(Supplier).first()
        proj = db.query(Project).first()
        so = db.query(SalesOrder).first()
        wo = db.query(WorkOrder).first()
        mat_prod = db.query(Material).filter(Material.category == "成品").first() or db.query(Material).first()
        mat_part = db.query(Material).filter(Material.category.in_(["自制件", "部件", "零件"])).first() or db.query(Material).first()
        bom = db.query(BOMHeader).first()
        bom_item = db.query(BOMItem).first()

        print(f"基线对象: Admin={admin.username}(ID:{admin.id}), 客户={cust.customer_name}, 项目={proj.name}, 工单={wo.order_no}")

        # -----------------------------------------------------------------
        # 1. MES 工作中心 (Work Centers)
        # -----------------------------------------------------------------
        print("\n>>> [2/10] 检查并补齐 MES 车间工作中心...")
        if db.query(WorkCenter).count() == 0:
            centers = [
                WorkCenter(
                    center_code="WC-CUT-01",
                    center_name="智能下料与激光切割中心",
                    workshop="机加一车间",
                    work_center_type="MACHINING",
                    capacity_hours_per_day=16.0,
                    default_operator_id=admin.id,
                    default_operator_name=admin.name,
                    location_desc="1号厂房A区101",
                    sort_code=10,
                    status=1,
                    notes="负责特种承压合金管料、316L不锈钢板材与棒料精准下料",
                ),
                WorkCenter(
                    center_code="WC-MACH-01",
                    center_name="五轴联动精密卧加单元",
                    workshop="机加一车间",
                    work_center_type="MACHINING",
                    capacity_hours_per_day=16.0,
                    default_operator_id=admin.id,
                    default_operator_name=admin.name,
                    location_desc="1号厂房B区201",
                    sort_code=20,
                    status=1,
                    notes="负责高压柱塞集成阀块、液压缸套等超高压受压件一次装夹精铣",
                ),
                WorkCenter(
                    center_code="WC-WELD-01",
                    center_name="承压高压管路组焊工作站",
                    workshop="结构焊接车间",
                    work_center_type="WELDING",
                    capacity_hours_per_day=16.0,
                    default_operator_id=admin.id,
                    default_operator_name=admin.name,
                    location_desc="2号厂房C区301",
                    sort_code=30,
                    status=1,
                    notes="负责高压硬管全位置氩弧焊与超声波探伤前预组焊",
                ),
                WorkCenter(
                    center_code="WC-ASSY-01",
                    center_name="液压试验台综合总装单元",
                    workshop="总装车间",
                    work_center_type="ASSEMBLY",
                    capacity_hours_per_day=16.0,
                    default_operator_id=admin.id,
                    default_operator_name=admin.name,
                    location_desc="3号厂房总装A跨",
                    sort_code=40,
                    status=1,
                    notes="负责试验机框架、高压动力源、气控管路及液压泵阀总成机械装配",
                ),
                WorkCenter(
                    center_code="WC-ELEC-01",
                    center_name="PLC电气控制与上位机组态工位",
                    workshop="电气装配车间",
                    work_center_type="ELECTRICAL",
                    capacity_hours_per_day=16.0,
                    default_operator_id=admin.id,
                    default_operator_name=admin.name,
                    location_desc="电气洁净装配区E01",
                    sort_code=50,
                    status=1,
                    notes="负责西门子PLC控制柜配线、变频器调试与上位机监控组态软件联调",
                ),
                WorkCenter(
                    center_code="WC-TEST-01",
                    center_name="超高压水压与爆破防爆试验站",
                    workshop="特种试验中心",
                    work_center_type="TESTING",
                    capacity_hours_per_day=16.0,
                    default_operator_id=admin.id,
                    default_operator_name=admin.name,
                    location_desc="特种防爆试验间T01",
                    sort_code=60,
                    status=1,
                    notes="出厂前水压耐压试验、70MPa-140MPa保压曲线自动采集及出厂合格证生成",
                ),
            ]
            db.add_all(centers)
            db.commit()
            print(f"   已成功生成 {len(centers)} 个 MES 工作中心！")
        else:
            print(f"   MES 工作中心已存在 {db.query(WorkCenter).count()} 条，跳过。")

        wc_mach = db.query(WorkCenter).filter(WorkCenter.center_code == "WC-MACH-01").first()
        wc_assy = db.query(WorkCenter).filter(WorkCenter.center_code == "WC-ASSY-01").first()
        wc_test = db.query(WorkCenter).filter(WorkCenter.center_code == "WC-TEST-01").first()

        # -----------------------------------------------------------------
        # 2. MES 电子流转卡 (Traveler) & 工序执行记录 (OperationExecution)
        # -----------------------------------------------------------------
        print("\n>>> [3/10] 检查并补齐 MES 电子流转卡与工序执行记录...")
        if db.query(Traveler).count() == 0:
            trv = Traveler(
                traveler_no="TRV-202609-001",
                work_order_id=wo.id,
                job_no="T26012",
                material_id=mat_prod.id,
                serial_no="T26012-3DY400-60-01",
                planned_qty=1.0,
                completed_qty=0.0,
                scrap_qty=0.0,
                current_operation_seq=20,
                current_work_center_id=wc_mach.id,
                kitting_status="READY",
                status="IN_PROGRESS",
                notes="T26012项目第1台产品电子流转卡，工艺路线快照已冻结下发车间",
            )
            db.add(trv)
            db.flush()

            op1 = OperationExecution(
                traveler_id=trv.id,
                sequence=10,
                operation_no="OP-10-CUT",
                operation_name="高压管路及原材料精密切割下料",
                work_center_id=db.query(WorkCenter).filter(WorkCenter.center_code == "WC-CUT-01").first().id,
                operator_id=admin.id,
                operator_name=admin.name,
                setup_time_mins=30.0,
                runtime_mins=90.0,
                standard_labor_hours=2.0,
                planned_qty=1.0,
                good_qty=1.0,
                defect_qty=0.0,
                ewi_viewed=True,
                is_quality_gate=False,
                quality_inspected=True,
                status="COMPLETED",
                notes="带锯下料完成，端面已倒角，下料长度符合DWG图纸要求",
            )
            op2 = OperationExecution(
                traveler_id=trv.id,
                sequence=20,
                operation_no="OP-20-CNC",
                operation_name="五轴CNC高压阀体型腔与密封槽精密机加",
                work_center_id=wc_mach.id,
                operator_id=admin.id,
                operator_name=admin.name,
                setup_time_mins=45.0,
                runtime_mins=180.0,
                standard_labor_hours=4.0,
                planned_qty=1.0,
                good_qty=1.0,
                defect_qty=0.0,
                ewi_viewed=True,
                is_quality_gate=True,
                quality_inspected=True,
                status="IN_PROGRESS",
                notes="五轴加工中，主密封槽Ra 0.4粗糙度已到位，待三坐标首件质检放行",
            )
            op3 = OperationExecution(
                traveler_id=trv.id,
                sequence=30,
                operation_no="OP-50-ASSY",
                operation_name="高压管阀与液压泵站整机机械总装",
                work_center_id=wc_assy.id,
                operator_id=admin.id,
                operator_name=admin.name,
                standard_labor_hours=6.0,
                planned_qty=1.0,
                good_qty=0.0,
                defect_qty=0.0,
                ewi_viewed=False,
                is_quality_gate=False,
                quality_inspected=False,
                status="PENDING",
                notes="待CNC工步下料完成流转总装",
            )
            op4 = OperationExecution(
                traveler_id=trv.id,
                sequence=40,
                operation_no="OP-70-TEST",
                operation_name="超高压水压保压检测与爆破试验",
                work_center_id=wc_test.id,
                operator_id=admin.id,
                operator_name=admin.name,
                standard_labor_hours=2.5,
                planned_qty=1.0,
                good_qty=0.0,
                defect_qty=0.0,
                ewi_viewed=False,
                is_quality_gate=True,
                quality_inspected=False,
                status="PENDING",
                notes="70MPa保压600秒，允许压降≤0.5MPa",
            )
            db.add_all([op1, op2, op3, op4])
            db.commit()
            print("   已成功生成 MES 电子流转卡与 4 道工序过站报工记录！")
        else:
            print("   MES 电子流转卡已存在，跳过。")

        trv_record = db.query(Traveler).first()
        op_cnc = db.query(OperationExecution).filter(OperationExecution.sequence == 20).first()

        # -----------------------------------------------------------------
        # 3. MES 质量门禁首检/完工检记录 (QualityInspection)
        # -----------------------------------------------------------------
        print("\n>>> [4/10] 检查并补齐 MES 质量门禁与首检记录...")
        if db.query(QualityInspection).count() == 0:
            qc = QualityInspection(
                inspection_no="QC-20260918-0001",
                traveler_id=trv_record.id,
                operation_execution_id=op_cnc.id,
                work_center_id=wc_mach.id,
                inspection_type="FIRST_PIECE",
                check_result="PASS",
                measured_data={
                    "seal_groove_depth_mm": 12.015,
                    "tolerance_spec": "12.000±0.020",
                    "surface_roughness_ra": 0.28,
                    "concentricity_mm": 0.008,
                },
                sample_qty=1.0,
                good_qty=1.0,
                defect_qty=0.0,
                disposition="首件关键受压尺寸合格，三坐标检测符合图纸，准予批量加工",
                inspector_id=admin.id,
                inspector_name=admin.name,
                inspection_time=datetime.datetime.now(),
                notes="高压密封面公差控制良好",
            )
            db.add(qc)
            db.commit()
            print("   已成功生成 MES 质量首检检验放行记录！")
        else:
            print("   MES 质量记录已存在，跳过。")

        # -----------------------------------------------------------------
        # 4. MES 安灯异常呼叫 (AndonEvent)
        # -----------------------------------------------------------------
        print("\n>>> [5/10] 检查并补齐 MES 安灯异常呼叫看板数据...")
        if db.query(AndonEvent).count() == 0:
            andon1 = AndonEvent(
                event_no="AND-20260918-0001",
                work_center_id=wc_mach.id,
                traveler_id=trv_record.id,
                operation_execution_id=op_cnc.id,
                event_type="EQUIPMENT",
                severity="NORMAL",
                title="五轴机加单元12号精铣刀具寿命预警呼叫",
                description="加工316L高压阀体第3件时，刀具负载达88%，请对刀仪复核并备好新刀片",
                status="RESOLVED",
                reporter_id=admin.id,
                reporter_name=admin.name,
                responder_id=admin.id,
                responder_name=admin.name,
                response_time=datetime.datetime.now() - datetime.timedelta(minutes=30),
                resolved_by_id=admin.id,
                resolved_by_name=admin.name,
                resolve_time=datetime.datetime.now() - datetime.timedelta(minutes=10),
                solution="工具室已更换全新瓦尔特硬质合金涂层铣刀，对刀参数已补偿恢复加工",
                downtime_minutes=15.0,
                escalation_level=1,
            )
            andon2 = AndonEvent(
                event_no="AND-20260918-0002",
                work_center_id=wc_assy.id,
                traveler_id=trv_record.id,
                operation_execution_id=None,
                event_type="MATERIAL",
                severity="URGENT",
                title="装配工段高压卡套三通缺料预警呼叫",
                description="总装配套库316L Φ12×2超高压三通库存不足，请物保部紧急调拨",
                status="TRIGGERED",
                reporter_id=admin.id,
                reporter_name=admin.name,
                escalation_level=1,
            )
            db.add_all([andon1, andon2])
            db.commit()
            print("   已成功生成 2 条车间安灯呼叫与处置闭环记录！")
        else:
            print("   MES 安灯数据已存在，跳过。")

        # -----------------------------------------------------------------
        # 5. MES 整机装配谱系追溯 (AsBuiltGenealogy)
        # -----------------------------------------------------------------
        print("\n>>> [6/10] 检查并补齐 MES As-Built 关键件装配追溯谱系...")
        if db.query(AsBuiltGenealogy).count() == 0:
            genealogy1 = AsBuiltGenealogy(
                traveler_id=trv_record.id,
                operation_execution_id=op_cnc.id,
                parent_serial_no="T26012-3DY400-60-01",
                component_material_id=mat_part.id,
                component_code="T26012-JT75.1-1",
                component_name="105MPa超高压锻造阀体",
                component_spec="316L奥氏体不锈钢/锻后固溶",
                lot_no="LOT-202608-316L-08",
                component_serial_no="SN-VB-202609-0012",
                assembled_qty=1.0,
                operator_id=admin.id,
                operator_name=admin.name,
                assembly_time=datetime.datetime.now(),
                notes="预紧力矩 350 N·m，密封面经荧光渗透探伤无裂纹",
            )
            db.add(genealogy1)
            db.commit()
            print("   已成功生成 As-Built 整机关键件制造追溯谱系！")
        else:
            print("   MES As-Built 谱系已存在，跳过。")

        # -----------------------------------------------------------------
        # 6. MES 压力检测与保压曲线 (PressureTestRecord)
        # -----------------------------------------------------------------
        print("\n>>> [7/10] 检查并补齐 PLC 压力检测与保压曲线采样数据 (JSONB)...")
        if db.query(PressureTestRecord).count() == 0:
            curve_points = []
            # 升压段 0-60秒
            for t in range(0, 61, 5):
                p = round((t / 60.0) * 72.5, 2)
                curve_points.append({"time": t, "pressure": p, "phase": "升压段"})
            # 保压段 60-360秒 (300秒微压降0.2MPa)
            for t in range(75, 361, 15):
                p = round(72.5 - (t - 60) * (0.2 / 300.0), 2)
                curve_points.append({"time": t, "pressure": p, "phase": "保压段"})
            # 泄压段 360-380秒
            curve_points.append({"time": 370, "pressure": 12.8, "phase": "快速泄压"})
            curve_points.append({"time": 380, "pressure": 0.0, "phase": "泄压归零"})

            pt = PressureTestRecord(
                sn_code="T26012-3DY400-60-01",
                job_no="T26012",
                project_id=proj.id,
                work_order_id=wo.id,
                stage="FINAL_ACCEPTANCE",
                test_type="超高压水压耐压/爆破试验 (70MPa标定)",
                target_pressure_mpa=70.0,
                hold_time_seconds=300,
                allow_drop_mpa=0.5,
                actual_max_pressure=72.5,
                actual_drop_mpa=0.2,
                result="PASS",
                curve_data=curve_points,
                operator_id=admin.id,
                operator_name=admin.name,
                inspector_id=admin.id,
                inspector_name="赵主管(质保部)",
                dingtalk_userid=admin.dingtalk_userid or "dingtalk_admin",
                cert_no="CALIB-20260918-0001",
                notes="70MPa标定保压300秒降压0.2MPa，优于国家允许限值0.5MPa，试验合格！",
            )
            db.add(pt)
            db.commit()
            print("   已成功生成高保真 PLC 打压时序采样曲线 (JSONB 存储)！")
        else:
            print("   压力测试记录已存在，跳过。")

        # -----------------------------------------------------------------
        # 7. MES 现场联机调试单 (CommissioningRecord)
        # -----------------------------------------------------------------
        print("\n>>> [8/10] 检查并补齐机械与自动化现场联机调试单...")
        if db.query(CommissioningRecord).count() == 0:
            comm = CommissioningRecord(
                comm_no="COMM-T26012-01",
                job_no="T26012",
                project_id=proj.id,
                work_order_id=wo.id,
                title="T26012 航天70MPa试验台机械与自动化现场联调试车单",
                test_items=[
                    {"item_name": "主电机绝缘电阻及正反转旋向测试", "category": "电气动力", "standard": "绝缘>500MΩ，转向顺时针", "actual": "实测850MΩ，转向正确", "result": "PASS"},
                    {"item_name": "PLC/HMI通讯及极限工况急停连锁响应", "category": "自动化控制", "standard": "急停延时<50ms", "actual": "延时18ms即刻停机关阀", "result": "PASS"},
                    {"item_name": "充水排气阀与低压大流量预充试验", "category": "机械液压", "standard": "管路排气充分无气蚀", "actual": "排气充分，充液正常", "result": "PASS"},
                    {"item_name": "70MPa超高压变频增压与平稳性", "category": "高压流体", "standard": "压力波动率<1.5%", "actual": "压力平稳，波动率0.8%", "result": "PASS"},
                ],
                mech_engineer_id=admin.id,
                mech_engineer_name="陈建(机械技术部)",
                mech_status="PASS",
                mech_notes="机械管路无泄漏、结构紧固无异常振动，满足设计规范要求",
                mech_sign_time=datetime.datetime.now(),
                elec_engineer_id=admin.id,
                elec_engineer_name="邱富彬(自动化技术中心)",
                elec_status="PASS",
                elec_notes="PLC程序逻辑闭环，曲线采样频率达50Hz，数据储存正常",
                elec_sign_time=datetime.datetime.now(),
                overall_result="PASS",
                status="PASSED",
                notes="机械与自动化双方会签一致通过，准予进入出厂水压终检与包装发货",
            )
            db.add(comm)
            db.commit()
            print("   已成功生成现场双签联调试车单！")
        else:
            print("   联调单据已存在，跳过。")

        # -----------------------------------------------------------------
        # 8. ERP 包装出库发货单 (ShippingOrder)
        # -----------------------------------------------------------------
        print("\n>>> [9/10] 检查并补齐 ERP 包装发运与装箱单...")
        if db.query(ShippingOrder).count() == 0:
            ship = ShippingOrder(
                shipping_no="SHIP-T26012-01",
                job_no="T26012",
                order_id=so.id if so else None,
                project_id=proj.id,
                customer_name=cust.customer_name,
                contact_person="张所长",
                contact_phone="13801234567",
                shipping_address="北京市海淀区航天试验基地1号实验大楼",
                packing_items=[
                    {
                        "item_name": "70MPa气瓶全自动水压试验机主机成台",
                        "item_code": "T26012-3DY400-60",
                        "unit": "台",
                        "qty": 1,
                        "box_no": "1号木箱",
                        "package_size": "2600*1800*2100mm",
                        "gross_weight": "2150kg",
                    },
                    {
                        "item_name": "随机专用高压连接软管与过渡接头包",
                        "item_code": "KIT-PTE-70M-01",
                        "unit": "套",
                        "qty": 1,
                        "box_no": "2号配件箱",
                        "package_size": "800*600*500mm",
                        "gross_weight": "45kg",
                    },
                    {
                        "item_name": "设备使用说明书、合格证与出厂检测报告原件",
                        "item_code": "DOC-MANUAL-T26012",
                        "unit": "份",
                        "qty": 2,
                        "box_no": "主机电控柜内",
                        "package_size": "A4文件袋",
                        "gross_weight": "1.2kg",
                    },
                ],
                carrier_name="德邦特快专物流专车 (京A·88921)",
                tracking_no="DB202609180018",
                driver_phone="13911223344",
                ship_date=datetime.date.today(),
                estimated_arrival_date=datetime.date.today() + datetime.timedelta(days=2),
                packager_id=admin.id,
                packager_name=admin.name,
                inspector_id=admin.id,
                inspector_name="赵主管(出厂质检验讫)",
                status="PACKED",
                dingtalk_notice_sent=True,
                notes="防潮铝箔抽真空包装，精密压力仪表已加装减震固定支座",
            )
            db.add(ship)
            db.commit()
            print("   已成功生成 ERP 包装发运出库单！")
        else:
            print("   发货单据已存在，跳过。")

        # -----------------------------------------------------------------
        # 9. PLM 工程变更(ECN)、技术通知单、图纸发放、维保包与出厂资产
        # -----------------------------------------------------------------
        print("\n>>> [10/10] 检查并补齐 PLM 工程变更、技术通知单、出厂数字资产与销售方案全流程...")
        # ECN
        if db.query(ECN).count() == 0:
            ecn = ECN(
                ecn_no="ECN-20260918-0001",
                title="高压密封槽加工粗糙度提升与装配BOM关联升版",
                change_type="DESIGN",
                change_reason="现场保压测试反馈：为进一步确保105MPa超高压工况下零微渗，阀座密封槽粗糙度由Ra 0.4提升至Ra 0.1，并同步升级BOM子项及CAD二维详图标注。",
                urgency_level="URGENT",
                status="EXECUTING",
                applicant_id=admin.id,
                applicant_name=admin.name,
                reviewer_id=admin.id,
                reviewer_name="总工程师",
                review_opinion="同意按特种承压设备标准执行，升级密封公差并更新加工指导书。",
                apply_time=datetime.datetime.now() - datetime.timedelta(days=2),
                review_time=datetime.datetime.now() - datetime.timedelta(days=1),
                notes="CMII受控变更流程演示单据",
            )
            db.add(ecn)
            db.flush()

            ecn_item = ECNAffectedItem(
                ecn_id=ecn.id,
                object_type="MATERIAL",
                object_id=mat_part.id,
                object_code=mat_part.code,
                object_name=mat_part.name,
                before_revision="A",
                after_revision="B",
                change_action="REVISE_UPGRADE",
                execution_status="IN_PROGRESS",
                change_desc="提升主受压密封面精加工公差至±0.015mm",
            )
            db.add(ecn_item)
            db.commit()
            print("   已生成 PLM ECN 工程变更受控单据与受影响物料行！")

        # TechNotice
        if db.query(TechNotice).count() == 0:
            tn = TechNotice(
                notice_no="T26012J-01",
                job_no="T26012",
                order_id=so.id if so else None,
                project_id=proj.id,
                dept_type="MECH",
                dept_name="技术部机械设计组",
                designer_id=admin.id,
                designer_name=admin.name,
                title="关于T26012项目主高压阀块锻件毛坯及进口传感器长周期提前采购技术交底通知",
                notice_type="LONG_LEAD",
                seq_no=1,
                status="APPROVED",
                urgency_level="URGENT",
                description="针对T26012项目，主高压阀块锻件毛坯订货周期45天，需提前提报物保部采购。",
                approver_id=admin.id,
                approver_name="邱富彬(总工)",
                approval_time=datetime.datetime.now(),
                approval_comment="核准下发，请物保部即刻寻源锁定锻件交期。",
            )
            db.add(tn)
            db.flush()

            tn_item1 = TechNoticeItem(
                notice_id=tn.id,
                item_no=1,
                item_code="T26012-JT75.1-1M",
                item_name="105MPa超高压阀体锻件毛坯",
                spec="316L锻件/固溶处理/晶粒度≥6级",
                qty=2.0,
                unit="件",
                is_long_lead=True,
                lead_time_days=45,
                required_date=datetime.date.today() + datetime.timedelta(days=45),
                suggested_supplier="江阴特种重工锻造有限公司",
                technical_requirement="需出具探伤质保书与化学成分化验报告",
                status="IN_PURCHASE",
            )
            tn_item2 = TechNoticeItem(
                notice_id=tn.id,
                item_no=2,
                item_code="T26012-E-PT01",
                item_name="超高压数字压力变送器 (0-150MPa)",
                spec="0.1%FS综合精度 / 4-20mA / 防爆型",
                qty=2.0,
                unit="支",
                is_long_lead=True,
                lead_time_days=30,
                required_date=datetime.date.today() + datetime.timedelta(days=30),
                suggested_supplier="Keller / 瑞士凯勒",
                technical_requirement="高频动态响应，耐水压冲击",
                status="PENDING",
            )
            db.add_all([tn_item1, tn_item2])
            db.commit()
            print("   已生成 PLM 技术通知单(提前采购与技术交底)！")

        # DocDistribution
        if db.query(DocDistribution).count() == 0:
            dd = DocDistribution(
                dist_no="DIST-T26012-01",
                job_no="T26012",
                project_id=proj.id,
                title="T26012航天试验台成套机械与电气工程图纸受控首次下发",
                distribute_type="COMPLETE",
                target_depts=["机加一车间", "总装车间", "电气装配车间", "生产调度部", "质检部"],
                doc_revisions=[
                    {"doc_code": "DWG-T26012-001", "doc_name": "70MPa试验台主机结构总图", "rev": "A", "stage": "TEMPORARY"},
                    {"doc_code": "DWG-T26012-002", "doc_name": "高压柱塞阀块CNC机械加工详图", "rev": "A", "stage": "TEMPORARY"},
                    {"doc_code": "SCH-T26012-001", "doc_name": "PLC电气控制原理图与接线图", "rev": "A", "stage": "TEMPORARY"},
                ],
                doc_count=3,
                distributor_id=admin.id,
                distributor_name=admin.name,
                distribute_time=datetime.datetime.now(),
                notes="请各车间遵照图纸公差与装配扭矩要求严格执行",
                status="DISTRIBUTED",
                work_orders_generated=True,
            )
            db.add(dd)
            db.commit()
            print("   已生成 PLM 成套图纸受控定向发放单！")

        # ServiceKit & Item
        if db.query(ServiceKit).count() == 0:
            sk = ServiceKit(
                kit_code="KIT-JT75-300H",
                kit_name="70MPa高压泵动力端与液力端年度定检密封包",
                target_material_id=mat_prod.id,
                maintenance_level="MINOR",
                interval_hours=300.0,
                suggested_price=4800.0,
                status="RELEASED",
                description="含高压格来圈、PTFE支撑环、高弹性O型氟胶圈及单向阀弹簧",
            )
            db.add(sk)
            db.flush()

            sk_item = ServiceKitItem(
                kit_id=sk.id,
                material_id=mat_part.id,
                quantity=3.0,
                unit="套",
                is_critical=True,
                notes="高压端关键易损件，建议每次大保养必换",
            )
            db.add(sk_item)
            db.commit()
            print("   已生成 PLM 标准化维保备品备件包！")

        # EquipmentAsset
        if db.query(EquipmentAsset).count() == 0:
            ea = EquipmentAsset(
                serial_no="SN-202609-JT75-001",
                asset_name="70MPa气瓶全自动高压水压试验台 (01号机)",
                material_id=mat_prod.id,
                bom_id=bom.id,
                customer_name=cust.customer_name,
                manufacture_date=datetime.date.today(),
                commissioning_date=datetime.date.today() + datetime.timedelta(days=5),
                running_hours=68.5,
                qr_token="QR_TOKEN_JT75_202609_001_8F91A",
                status="RUNNING",
                contact_person="张所长",
                contact_phone="13801234567",
                notes="航天科研试验核心设备，全天候在线监测",
            )
            db.add(ea)
            db.commit()
            print("   已生成出厂数字孪生设备资产档案 (一机一码)！")

        # SuperBOMRule
        if db.query(SuperBOMRule).count() == 0 and bom_item:
            rule = SuperBOMRule(
                bom_item_id=bom_item.id,
                rule_type="INCLUDE",
                rule_expression="PRESSURE == '70MPA' and POWER == 'ELECTRIC'",
                mutex_group="P_TIER",
                description="高压70MPa电动配置下自动挂载特种高压阀体",
            )
            db.add(rule)
            db.commit()
            print("   已生成 PLM 超级 BOM 条件选配规则！")

        # -----------------------------------------------------------------
        # 10. 销售管理全闭环 (方案制作 -> 联合评审 -> 精准报价 -> 技术协议)
        # -----------------------------------------------------------------
        if db.query(SolutionProposal).count() == 0:
            sol = SolutionProposal(
                proposal_no="SOL-2026-001",
                title="某航天院 70MPa 复合气瓶全自动高压水压爆破试验台方案",
                customer_id=cust.id,
                customer_name=cust.customer_name,
                version="V1.0",
                status="QUOTED",
                author_id=admin.id,
                author_name=admin.name,
                lead_time_days=60,
                budget_amount=300000.0,
                target_device_type="超高压气瓶水压试验台",
                pressure_rating="70.0MPa (最高爆破105MPa)",
                medium="去离子水 / 防锈水",
                flow_rate="15-30 L/min",
                temperature_range="常温~85℃",
                drive_mode="电动伺服柱塞泵增压",
                control_system="西门子PLC + 研华工控机自动闭环保压",
                explosion_proof=True,
                technical_summary="采用双级柱塞增压，配置防爆装甲测试箱，支持上位机曲线实时采样与超压自动泄压保护。",
                configurations=[
                    {"item_name": "70MPa高压试验机主机成台", "spec_model": "3DY400-60", "qty": 1, "unit": "台", "estimated_cost": 120000.0},
                    {"item_name": "防爆试验装甲箱及气动安全门", "spec_model": "PT-BOX-1200", "qty": 1, "unit": "套", "estimated_cost": 35000.0},
                ],
                notes="面向航天复合气瓶全寿命高频水压疲劳与爆破检验定制",
            )
            db.add(sol)
            db.flush()

            # 4部门评审打分
            r1 = ProposalReview(
                proposal_id=sol.id,
                reviewer_id=admin.id,
                reviewer_name="陈建(总师/技术部)",
                dept_name="技术部",
                review_result="APPROVED",
                feasibility_score=96,
                delivery_assessment="FEASIBLE",
                tech_risks="超高压密封公差精度高，需五轴精密加工保障",
                cost_risks="长周期阀体毛坯需提前采购",
                comment="技术方案指标合理，采用双级柱塞增压，完全覆盖70MPa~105MPa爆破需求。",
                reviewed_at=datetime.datetime.now(),
            )
            r2 = ProposalReview(
                proposal_id=sol.id,
                reviewer_id=admin.id,
                reviewer_name="李师傅(工艺组长)",
                dept_name="生产部",
                review_result="APPROVED",
                feasibility_score=92,
                delivery_assessment="FEASIBLE",
                tech_risks="高压装配前需清洗脱脂",
                cost_risks="刀具磨损需监控",
                comment="五轴联动卧加单元具备加工能力，专用防爆测试间具备70MPa安全试验条件。",
                reviewed_at=datetime.datetime.now(),
            )
            r3 = ProposalReview(
                proposal_id=sol.id,
                reviewer_id=admin.id,
                reviewer_name="赵调度(生计部)",
                dept_name="生计部",
                review_result="APPROVED",
                feasibility_score=90,
                delivery_assessment="FEASIBLE",
                tech_risks="无",
                cost_risks="交期60天在控制线内",
                comment="车间60天装配负荷可控，长周期锻件45天需提前提报技术通知单采购。",
                reviewed_at=datetime.datetime.now(),
            )
            r4 = ProposalReview(
                proposal_id=sol.id,
                reviewer_id=admin.id,
                reviewer_name="张财务(成本会计)",
                dept_name="财务部",
                review_result="APPROVED",
                feasibility_score=94,
                delivery_assessment="FEASIBLE",
                tech_risks="无",
                cost_risks="毛利空间充足",
                comment="成本测算准确，测算毛利率达35.2%，满足公司经营效益指标。",
                reviewed_at=datetime.datetime.now(),
            )
            db.add_all([r1, r2, r3, r4])
            db.flush()

            # 精准报价
            quote = Quotation(
                quotation_no="QT-2026-001",
                proposal_id=sol.id,
                proposal_no=sol.proposal_no,
                title="70MPa气瓶试验台商务技术报价单",
                customer_id=cust.id,
                customer_name=cust.customer_name,
                version="V1.0",
                status="CUSTOMER_ACCEPTED",
                salesperson_id=admin.id,
                salesperson_name=admin.name,
                validity_days=30,
                delivery_cycle_days=60,
                material_cost=125000.0,
                manufacturing_cost=36000.0,
                outsource_cost=18000.0,
                assembly_test_cost=26000.0,
                dev_design_cost=15000.0,
                shipping_cost=10000.0,
                total_cost=230000.0,
                profit_rate=0.35,
                tax_rate=0.13,
                discount_amount=0.0,
                total_quote_price=285000.0,
                payment_terms="预付30%, 发货前30%, 初验合格30%, 质保金10%",
                customer_feedback="客户对方案与报价完全认可满意，同意直接转入签订技术协议",
                accepted_at=datetime.datetime.now(),
                items=[
                    {"line_no": 1, "item_name": "70MPa高压试验机主机成套", "spec": "3DY400-60", "qty": 1, "unit": "台", "unit_cost": 150000.0, "unit_price": 200000.0, "total_price": 200000.0},
                    {"line_no": 2, "item_name": "防爆装甲测试间与安全门", "spec": "PT-BOX-1200", "qty": 1, "unit": "套", "unit_cost": 45000.0, "unit_price": 55000.0, "total_price": 55000.0},
                    {"line_no": 3, "item_name": "工控计算机测控系统及软件", "spec": "IPC-610L", "qty": 1, "unit": "套", "unit_cost": 25000.0, "unit_price": 30000.0, "total_price": 30000.0},
                ],
                notes="含税自提或专车送达",
            )
            db.add(quote)
            db.flush()

            # 转化为技术协议
            ta = TechnicalAgreement(
                agreement_no="TA-2026-001",
                title="70MPa 复合气瓶全自动高压水压爆破试验台采购技术协议书",
                customer_id=cust.id,
                customer_name=cust.customer_name,
                proposal_id=sol.id,
                proposal_no=sol.proposal_no,
                quotation_id=quote.id,
                quotation_no=quote.quotation_no,
                sales_order_id=so.id if so else None,
                sales_order_no=so.order_no if so else None,
                version="V1.0",
                status="SIGNED_EFFECTIVE",
                technical_params={
                    "target_pressure_mpa": 70.0,
                    "burst_pressure_mpa": 105.0,
                    "medium": "去离子水 / 防锈水",
                    "flow_rate_lpm": "15-30 L/min",
                    "control_method": "PLC+工控机自动闭环保压控制",
                    "safety_protection": "防爆装甲试验箱 + 急停泄压连锁",
                },
                acceptance_criteria="符合 GB/T 13927-2008《工业阀门 压力试验》及特种设备水压检测规程，保压300秒压降≤0.5MPa",
                scope_of_supply=[
                    {"item_name": "70MPa高压试验台主机成套", "spec": "3DY400-60", "qty": 1, "unit": "台", "category": "成套主机", "is_wear_part": False},
                    {"item_name": "防爆试验装甲箱及气动安全门", "spec": "PT-BOX-1200", "qty": 1, "unit": "套", "category": "安全辅助", "is_wear_part": False},
                    {"item_name": "工业计算机及测控数据分析软件", "spec": "IPC-610L", "qty": 1, "unit": "套", "category": "测控电气", "is_wear_part": False},
                    {"item_name": "年度易损定检高压密封包", "spec": "KIT-JT75-300H", "qty": 1, "unit": "套", "category": "备品备件", "is_wear_part": True},
                ],
                doc_deliverables="使用说明书(电子版+纸质盖章版)、出厂检验合格证、压力容器监检证书、保压测试曲线原件",
                warranty_period_months=24,
                service_commitment="整机质保 24 个月，接到报修2小时内响应，24小时内到场处理",
                sign_date=datetime.date.today(),
                effective_date=datetime.date.today(),
                our_signatory="邱富彬(事业部总工)",
                customer_signatory="张总工(客户代表)",
                notes="本协议作为销售合同附件，具有同等法律效力",
            )
            db.add(ta)
            db.commit()
            print("   已成功生成销售方案全生命周期数据 (方案制作 -> 4部联合评审 -> 精准报价 -> 转化为技术协议签署生效)！")

        print("\n==================================================================")
        print(" 全系统测试数据补齐执行完毕，全部业务表已就绪！")
        print("==================================================================")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] 补齐测试数据失败: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
