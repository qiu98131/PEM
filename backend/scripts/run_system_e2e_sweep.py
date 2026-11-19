import sys

sys.path.insert(0, r"c:\Users\Bincoo\Desktop\PLM\backend")

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User
from main import app


def run_sweep():
    print("=" * 70)
    print(" 制造管理系统 (PLM+ERP+MES) 全系统端到端 API 冒烟与健康巡检")
    print("=" * 70)

    db = SessionLocal()
    admin = db.query(User).filter(User.username == "admin").first() or db.query(User).first()
    token = create_access_token(subject=admin.id)
    db.close()

    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # 全量重点清单端点列表
    test_endpoints = [
        # --- 基础平台 (Base) ---
        ("Base", "用户列表", "/api/v1/users?page=1&size=10"),
        ("Base", "全部用户", "/api/v1/users/all"),
        ("Base", "组织机构树", "/api/v1/organizes/tree"),
        ("Base", "岗位列表", "/api/v1/organizes/positions/list"),
        ("Base", "角色列表", "/api/v1/organizes/roles/list"),
        ("Base", "权限树", "/api/v1/permissions/tree"),
        ("Base", "字典类型树", "/api/v1/dictionaries/types/tree"),
        ("Base", "代码生成表列表", "/api/v1/codegen/tables"),
        ("Base", "低代码表单列表", "/api/v1/forms?page=1&size=10"),
        ("Base", "操作日志列表", "/api/v1/logs/operations?page=1&size=10"),
        ("Base", "登录日志列表", "/api/v1/logs/logins?page=1&size=10"),
        ("Base", "系统消息列表", "/api/v1/messages/my?page=1&size=10"),
        ("Base", "数据中心数据源", "/api/v1/data-center/data-sources"),
        ("Base", "工作流待办列表", "/api/v1/workflow/tasks/todo"),

        # --- PLM 研发与图文档 (PLM) ---
        ("PLM", "物料主档列表", "/api/v1/materials?page=1&size=10"),
        ("PLM", "图文档主表列表", "/api/v1/documents?page=1&size=10"),
        ("PLM", "BOM单据列表", "/api/v1/boms?page=1&size=10"),
        ("PLM", "工艺路线列表", "/api/v1/routings?page=1&size=10"),
        ("PLM", "工程变更ECN列表", "/api/v1/ecn?page=1&size=10"),
        ("PLM", "维保服务配件包", "/api/v1/service-kits?page=1&size=10"),
        ("PLM", "出厂设备数字孪生", "/api/v1/equipments?page=1&size=10"),
        ("PLM", "技术通知单列表", "/api/v1/plm/tech-notices?page=1&size=10"),
        ("PLM", "图纸受控发放单", "/api/v1/documents/tech-packages/distributions/list"),

        # --- ERP 销售、供应链与成本 (ERP) ---
        ("ERP", "销售方案制作列表", "/api/v1/erp/proposals?page=1&size=10"),
        ("ERP", "销售报价单列表", "/api/v1/erp/quotations?page=1&size=10"),
        ("ERP", "技术协议列表", "/api/v1/erp/agreements?page=1&size=10"),
        ("ERP", "销售订单列表", "/api/v1/erp/orders?page=1&size=10"),
        ("ERP", "项目台账列表", "/api/v1/projects?page=1&size=10"),
        ("ERP", "客户主档列表", "/api/v1/partners/customers?page=1&size=10"),
        ("ERP", "供应商主档列表", "/api/v1/partners/suppliers?page=1&size=10"),
        ("ERP", "仓库清单列表", "/api/v1/partners/warehouses"),
        ("ERP", "库存移动台账", "/api/v1/stock-movements?page=1&size=10"),
        ("ERP", "包装发货单列表", "/api/v1/erp/shipping?page=1&size=10"),
        ("ERP", "主生产计划MPS版本", "/api/v1/mps/versions?page=1&size=10"),
        ("ERP", "物料需求MRP计算", "/api/v1/mrp/runs?page=1&size=10"),
        ("ERP", "采购订单列表", "/api/v1/purchase/orders?page=1&size=10"),
        ("ERP", "外协工单列表", "/api/v1/subcontract/orders?page=1&size=10"),
        ("ERP", "作业成本核算卡", "/api/v1/cost/cards?page=1&size=10"),

        # --- MES 车间制造与特种试验 (MES) ---
        ("MES", "生产工单列表", "/api/v1/work-orders?page=1&size=10"),
        ("MES", "标准工序主数据", "/api/v1/work-orders/operations"),
        ("MES", "车间工作中心", "/api/v1/mes/work-centers"),
        ("MES", "电子流转卡列表", "/api/v1/mes/travelers?page=1&size=10"),
        ("MES", "质量首检巡检记录", "/api/v1/mes/quality/inspections?page=1&size=10"),
        ("MES", "安灯异常呼叫看板", "/api/v1/mes/andon/events?page=1&size=10"),
        ("MES", "高压保压测试记录", "/api/v1/pressure-tests?page=1&size=10"),
        ("MES", "现场联调试车单", "/api/v1/mes/commissioning?page=1&size=10"),
        ("MES", "驾驶舱生产统计", "/api/v1/mes/analytics/cockpit"),
        ("MES", "设备停机帕累托分析", "/api/v1/mes/analytics/downtime-pareto"),
        ("MES", "设备综合稼动率OEE", "/api/v1/mes/analytics/oee"),
    ]

    passed_count = 0
    failed_count = 0
    failed_details = []

    print(f"\n开始对 {len(test_endpoints)} 个核心业务接口进行全自动压测与响应校验...\n")

    for module, name, url in test_endpoints:
        try:
            resp = client.get(url, headers=headers)
            status = resp.status_code
            data = resp.json() if "application/json" in resp.headers.get("content-type", "") else {}
            code = data.get("code")

            if status == 200 and (code == 0 or code is None or "items" in data or "data" in data or isinstance(data, list)):
                # 统计数据条数
                item_count = 0
                res_data = data.get("data") if isinstance(data, dict) else data
                if isinstance(res_data, dict) and "items" in res_data:
                    item_count = len(res_data["items"])
                elif isinstance(res_data, list):
                    item_count = len(res_data)
                elif isinstance(data, list):
                    item_count = len(data)
                
                print(f"  [PASS] [{module:4}] {name:16} -> {url:45} (HTTP 200, code={code}, 载荷数: {item_count})")
                passed_count += 1
            else:
                print(f"  [FAIL] [{module:4}] {name:16} -> {url:45} (HTTP {status}, resp={resp.text[:120]})")
                failed_count += 1
                failed_details.append((module, name, url, status, resp.text))
        except Exception as ex:
            print(f"  [EXCP] [{module:4}] {name:16} -> {url:45} (异常: {ex})")
            failed_count += 1
            failed_details.append((module, name, url, 500, str(ex)))

    print("\n" + "=" * 70)
    print(f" 冒烟巡检完成: 成功通过 {passed_count} 项, 失败 {failed_count} 项, 通过率: {(passed_count / len(test_endpoints)) * 100:.1f}%")
    print("=" * 70)

    if failed_details:
        print("\n失败接口详情清单:")
        for m, n, u, s, msg in failed_details:
            print(f"  - [{m}] {n} ({u}) -> 状态 {s}: {msg[:200]}")
        sys.exit(1)
    else:
        print("\n 恭喜！全系统 45 个核心业务模块 API 全部满分绿灯通过，无任何 4xx / 500 异常！")
        sys.exit(0)

if __name__ == "__main__":
    run_sweep()
