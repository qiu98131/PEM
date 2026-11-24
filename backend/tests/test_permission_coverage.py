import os
import re

from app.core.database import SessionLocal
from app.models import Permission
from app.services.permission_service import permission_service


def test_api_route_permissions_subset_of_seed_permissions():
    """
    自动化断言：所有 API 路由使用的 require_permission 权限编码必须 100% 属于系统播种权限集合
    数学关系断言：API 路由依赖权限点 ⊆ 数据库种子权限点 (Route Permissions ⊆ Seeded Permissions)
    杜绝任何新接口上线后因未在 permission_service 中播种导致非超管用户 403 的问题。
    """
    # 1. 静态深度扫描 app/api/v1 及 app/asm 目录下所有接口路由声明的权限字符串
    base_app_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app")
    scan_dirs = [
        os.path.join(base_app_dir, "api", "v1"),
        os.path.join(base_app_dir, "asm"),
    ]
    route_permissions = set()
    file_perm_map = {}

    for scan_dir in scan_dirs:
        if not os.path.isdir(scan_dir):
            continue
        for fname in os.listdir(scan_dir):
            if fname.endswith(".py"):
                fpath = os.path.join(scan_dir, fname)
                content = open(fpath, encoding="utf-8").read()
                for call_match in re.finditer(r"require(?:_any)?_permission\(([^)]+)\)", content):
                    args_str = call_match.group(1)
                    for perm in re.findall(r"['\"]([^'\"]+)['\"]", args_str):
                        route_permissions.add(perm)
                        file_perm_map.setdefault(perm, []).append(f"{os.path.basename(scan_dir)}/{fname}")

    assert len(route_permissions) > 0, "未能从 API 路由层扫描到任何 require_permission 权限声明，请检查扫描路径"

    # 2. 从数据库获取全量已播种权限集合
    db = SessionLocal()
    try:
        # 确保播种最新权限
        permission_service.init_system_permissions(db, force_refresh=False)
        db_permissions = db.query(Permission).all()
        seeded_perm_codes = set(p.code for p in db_permissions)
    finally:
        db.close()

    # 3. 执行严格子集校验 (route_permissions ⊆ seeded_perm_codes)
    missing_permissions = route_permissions - seeded_perm_codes

    if missing_permissions:
        details = []
        for p in sorted(missing_permissions):
            source_files = ", ".join(file_perm_map.get(p, ["未知文件"]))
            details.append(f"  ❌ 权限编码 [{p}] (出现在: {source_files}) 未在 permission_service.py 中播种！")
        error_msg = (
            f"\n\n==================== [权限完整性校验失败] ====================\n"
            f"检测到 {len(missing_permissions)} 个 API 路由权限点未在种子权限树中定义：\n"
            + "\n".join(details)
            + "\n\n💡 修复指南: 请在 `app/services/permission_service.py` 中的 `init_system_permissions` 添加上述权限点及角色授权，"
            "\n以保证非管理员用户可以正常访问对应功能，避免生产环境 403 权限异常！\n"
            "===============================================================\n"
        )
        raise AssertionError(error_msg)

    # 4. 断言满足子集条件
    assert route_permissions.issubset(seeded_perm_codes), "路由权限点必须是种子权限点的严格子集"
    print(f"\n✅ 权限子集断言通过：API 依赖的 {len(route_permissions)} 个权限点已全部在种子权限库({len(seeded_perm_codes)}项)中就绪。")
