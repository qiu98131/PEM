from typing import Optional, List, Dict, Any, Set
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.permission import Permission, RolePermission, RoleDept
from app.models.organize import Organize, Role, UserRole
from app.models.user import User
from app.schemas.permission import PermissionCreate, PermissionUpdate

class PermissionService:
    # ================= 权限资源树 =================
    @staticmethod
    def get_permission_tree(db: Session, status: Optional[int] = None) -> List[Dict[str, Any]]:
        """获取权限资源完整嵌套树 (包含目录DIR、菜单MENU、按钮操作点BUTTON)"""
        query = db.query(Permission).filter(Permission.is_deleted == False)
        if status is not None:
            query = query.filter(Permission.status == status)
        permissions = query.order_by(Permission.sort_order.asc(), Permission.id.asc()).all()

        node_map: Dict[int, Dict[str, Any]] = {}
        for p in permissions:
            node_map[p.id] = {
                "id": p.id,
                "name": p.name,
                "code": p.code,
                "parent_id": p.parent_id,
                "type": p.type,
                "path": p.path,
                "component": p.component,
                "icon": p.icon,
                "sort_order": p.sort_order,
                "status": p.status,
                "notes": p.notes,
                "children": []
            }

        tree: List[Dict[str, Any]] = []
        for pid, node in node_map.items():
            parent_id = node["parent_id"]
            if parent_id and parent_id in node_map:
                node_map[parent_id]["children"].append(node)
            else:
                tree.append(node)

        return tree

    # ================= 角色授权管理 =================
    @staticmethod
    def get_role_permission_ids(db: Session, role_id: int) -> List[int]:
        """获取角色已拥有的权限 ID 列表"""
        records = db.query(RolePermission.permission_id).filter(RolePermission.role_id == role_id).all()
        return [r[0] for r in records]

    @staticmethod
    def authorize_role(db: Session, role_id: int, permission_ids: List[int]) -> bool:
        """为角色分配权限（全量覆盖）"""
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("指定的角色不存在")

        # 删除旧权限
        db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()

        # 写入新权限（去重）
        unique_pids = set(permission_ids)
        for pid in unique_pids:
            # 校验权限有效性
            db.add(RolePermission(role_id=role_id, permission_id=pid))

        db.commit()
        return True

    @staticmethod
    def get_role_detail(db: Session, role_id: int) -> Dict[str, Any]:
        """获取角色完整详情（包含成员数、权限ID列表、数据权限范围）"""
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("角色不存在")

        user_count = db.query(UserRole).join(
            User, UserRole.user_id == User.id
        ).filter(
            UserRole.role_id == role_id,
            User.is_deleted == False
        ).count()
        perm_ids = [r[0] for r in db.query(RolePermission.permission_id).filter(RolePermission.role_id == role_id).all()]
        dept_ids = [r[0] for r in db.query(RoleDept.dept_id).filter(RoleDept.role_id == role_id).all()]

        return {
            "id": role.id,
            "name": role.name,
            "code": role.code,
            "category": role.category or "全局角色",
            "data_scope": role.data_scope or "ALL",
            "description": role.description,
            "sort_order": role.sort_order,
            "status": role.status,
            "user_count": user_count,
            "permission_ids": perm_ids,
            "dept_ids": dept_ids,
            "created_at": role.created_at
        }

    @staticmethod
    def update_role_data_scope(db: Session, role_id: int, data_scope: str, dept_ids: List[int] = None) -> bool:
        """更新角色的数据权限范围"""
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("角色不存在")

        role.data_scope = data_scope

        # 更新自定义部门列表
        db.query(RoleDept).filter(RoleDept.role_id == role_id).delete()
        if data_scope == "CUSTOM" and dept_ids:
            for did in set(dept_ids):
                db.add(RoleDept(role_id=role_id, dept_id=did))

        db.commit()
        return True

    # ================= 角色成员管理 =================
    @staticmethod
    def get_role_members(
        db: Session,
        role_id: int,
        page: int = 1,
        size: int = 20,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """分页获取属于该角色的员工列表"""
        query = db.query(User).join(UserRole, User.id == UserRole.user_id).filter(
            UserRole.role_id == role_id,
            User.is_deleted == False
        )

        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter((User.name.ilike(kw)) | (User.username.ilike(kw)) | (User.mobile.ilike(kw)))

        total = query.count()
        users = query.order_by(User.id.asc()).offset((page - 1) * size).limit(size).all()

        items = []
        for u in users:
            items.append({
                "id": u.id,
                "username": u.username,
                "name": u.name,
                "organize_id": u.organize_id,
                "organize_name": u.organize.name if u.organize else (u.department or "未分配"),
                "position_name": u.position.name if u.position else "-",
                "mobile": u.mobile,
                "email": u.email,
                "dingtalk_userid": u.dingtalk_userid,
                "is_active": u.is_active,
                "created_at": u.created_at
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def add_role_members(db: Session, role_id: int, user_ids: List[int]) -> int:
        """为角色批量添加员工成员"""
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("角色不存在")

        added_count = 0
        for uid in set(user_ids):
            user = db.query(User).filter(User.id == uid, User.is_deleted == False).first()
            if not user:
                continue
            exist = db.query(UserRole).filter(UserRole.role_id == role_id, UserRole.user_id == uid).first()
            if not exist:
                db.add(UserRole(role_id=role_id, user_id=uid))
                added_count += 1

        db.commit()
        return added_count

    @staticmethod
    def remove_role_member(db: Session, role_id: int, user_id: int) -> bool:
        """将员工从角色中移除"""
        deleted = db.query(UserRole).filter(UserRole.role_id == role_id, UserRole.user_id == user_id).delete()
        db.commit()
        return bool(deleted)

    # ================= 用户权限点集合 =================
    @staticmethod
    def get_user_permissions(db: Session, user_id: int) -> Dict[str, Any]:
        """获取当前登录用户的全套角色、权限代码集合与菜单树"""
        user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
        if not user:
            raise ValueError("用户不存在")

        # 获取用户的所有角色
        user_roles = db.query(Role).join(UserRole, Role.id == UserRole.role_id).filter(
            UserRole.user_id == user_id,
            Role.is_deleted == False,
            Role.status == 1
        ).all()

        role_codes = [r.code for r in user_roles]
        if not role_codes and user.role:
            role_codes = [user.role]

        # 如果是超级管理员，拥有全局所有权限
        is_admin = "ADMIN" in role_codes or user.role == "ADMIN"
        if is_admin:
            all_perms = db.query(Permission).filter(Permission.is_deleted == False, Permission.status == 1).all()
            perm_codes = [p.code for p in all_perms]
            menus_tree = PermissionService.get_permission_tree(db, status=1)
            # 过滤掉非菜单项，仅保留目录和页面供前端路由使用
            def filter_menu_nodes(nodes):
                res = []
                for n in nodes:
                    if n["type"] in ("DIR", "MENU"):
                        item = dict(n)
                        item["children"] = filter_menu_nodes(n.get("children", []))
                        res.append(item)
                return res

            return {
                "user_id": user.id,
                "username": user.username,
                "name": user.name,
                "roles": role_codes,
                "permissions": perm_codes,
                "menus": filter_menu_nodes(menus_tree)
            }

        # 普通用户：聚合其所有角色的权限点
        role_ids = [r.id for r in user_roles]
        user_perms = db.query(Permission).join(RolePermission, Permission.id == RolePermission.permission_id).filter(
            RolePermission.role_id.in_(role_ids),
            Permission.is_deleted == False,
            Permission.status == 1
        ).all()

        perm_codes = list(set([p.code for p in user_perms]))
        perm_ids = set([p.id for p in user_perms])

        # 生成用户可访问的菜单树
        all_tree = PermissionService.get_permission_tree(db, status=1)
        def filter_user_menu_tree(nodes):
            res = []
            for n in nodes:
                children = filter_user_menu_tree(n.get("children", []))
                # 如果是页面且用户拥有权限，或者有子菜单可用
                if (n["type"] == "MENU" and n["id"] in perm_ids) or (n["type"] == "DIR" and children):
                    item = dict(n)
                    item["children"] = children
                    res.append(item)
            return res

        return {
            "user_id": user.id,
            "username": user.username,
            "name": user.name,
            "roles": role_codes,
            "permissions": perm_codes,
            "menus": filter_user_menu_tree(all_tree)
        }

    # ================= 系统内置标准权限点树初始化 =================
    @staticmethod
    def init_system_permissions(db: Session):
        """初始化制造管理系统标准权限点（包含 PLM, ERP, MES, 系统底座 的页面与按钮）"""
        if db.query(Permission).count() > 0:
            return

        print("开始初始化制造管理系统全套权限资源树 (目录/菜单/按钮)...")

        # 1. 生产控制工作台
        p_board = Permission(name="生产控制工作台", code="dashboard:view", type="MENU", path="/", component="DashboardView", icon="DataBoard", sort_order=10)
        db.add(p_board)
        db.flush()

        # 2. 系统底座管理 (DIR)
        dir_system = Permission(name="系统底座管理", code="system:dir", type="DIR", icon="Management", sort_order=20)
        db.add(dir_system)
        db.flush()

        # 2.1 组织与用户管理
        m_org = Permission(parent_id=dir_system.id, name="组织与用户管理", code="system:organize:menu", type="MENU", path="/organize", component="OrganizeView", icon="OfficeBuilding", sort_order=21)
        db.add(m_org)
        db.flush()
        # 组织与用户按钮点
        b_org_user_add = Permission(parent_id=m_org.id, name="新增员工", code="system:user:add", type="BUTTON", sort_order=1)
        b_org_user_edit = Permission(parent_id=m_org.id, name="编辑员工", code="system:user:edit", type="BUTTON", sort_order=2)
        b_org_user_del = Permission(parent_id=m_org.id, name="删除员工", code="system:user:delete", type="BUTTON", sort_order=3)
        b_org_user_pwd = Permission(parent_id=m_org.id, name="重置密码", code="system:user:reset_pwd", type="BUTTON", sort_order=4)
        b_org_dd_sync = Permission(parent_id=m_org.id, name="从钉钉同步通讯录", code="system:user:sync_dingtalk", type="BUTTON", sort_order=5)
        b_org_dept_add = Permission(parent_id=m_org.id, name="新增部门组织", code="system:dept:add", type="BUTTON", sort_order=6)
        b_org_dept_del = Permission(parent_id=m_org.id, name="删除部门组织", code="system:dept:delete", type="BUTTON", sort_order=7)
        b_org_pos_add = Permission(parent_id=m_org.id, name="新增岗位", code="system:position:add", type="BUTTON", sort_order=8)
        db.add_all([b_org_user_add, b_org_user_edit, b_org_user_del, b_org_user_pwd, b_org_dd_sync, b_org_dept_add, b_org_dept_del, b_org_pos_add])

        # 2.2 角色与权限管理
        m_role = Permission(parent_id=dir_system.id, name="角色与权限管理", code="system:role:menu", type="MENU", path="/role-permission", component="RolePermissionView", icon="Lock", sort_order=22)
        db.add(m_role)
        db.flush()
        b_role_add = Permission(parent_id=m_role.id, name="新增角色", code="system:role:add", type="BUTTON", sort_order=1)
        b_role_edit = Permission(parent_id=m_role.id, name="编辑角色", code="system:role:edit", type="BUTTON", sort_order=2)
        b_role_del = Permission(parent_id=m_role.id, name="删除角色", code="system:role:delete", type="BUTTON", sort_order=3)
        b_role_auth = Permission(parent_id=m_role.id, name="角色权限配置", code="system:role:authorize", type="BUTTON", sort_order=4)
        b_role_member = Permission(parent_id=m_role.id, name="角色成员分配", code="system:role:member", type="BUTTON", sort_order=5)
        b_role_scope = Permission(parent_id=m_role.id, name="数据范围配置", code="system:role:data_scope", type="BUTTON", sort_order=6)
        db.add_all([b_role_add, b_role_edit, b_role_del, b_role_auth, b_role_member, b_role_scope])

        # 2.3 平台与钉钉设置
        m_setting = Permission(parent_id=dir_system.id, name="平台与钉钉设置", code="system:settings:menu", type="MENU", path="/settings", component="SettingsView", icon="Setting", sort_order=23)
        db.add(m_setting)
        db.flush()
        b_setting_save = Permission(parent_id=m_setting.id, name="保存配置", code="system:settings:save", type="BUTTON", sort_order=1)
        b_setting_test = Permission(parent_id=m_setting.id, name="测试连通性", code="system:settings:test", type="BUTTON", sort_order=2)
        db.add_all([b_setting_save, b_setting_test])

        # 3. PLM 研发工程 (DIR)
        dir_plm = Permission(name="PLM 研发工程", code="plm:dir", type="DIR", icon="Box", sort_order=30)
        db.add(dir_plm)
        db.flush()

        # 3.1 主物料与图号字典
        m_mat = Permission(parent_id=dir_plm.id, name="主物料与图号字典", code="plm:material:menu", type="MENU", path="/materials", component="MaterialListView", icon="Document", sort_order=31)
        db.add(m_mat)
        db.flush()
        b_mat_add = Permission(parent_id=m_mat.id, name="创建物料", code="plm:material:add", type="BUTTON", sort_order=1)
        b_mat_edit = Permission(parent_id=m_mat.id, name="编辑物料", code="plm:material:edit", type="BUTTON", sort_order=2)
        b_mat_del = Permission(parent_id=m_mat.id, name="删除物料", code="plm:material:delete", type="BUTTON", sort_order=3)
        b_mat_import = Permission(parent_id=m_mat.id, name="导入物料", code="plm:material:import", type="BUTTON", sort_order=4)
        db.add_all([b_mat_add, b_mat_edit, b_mat_del, b_mat_import])

        # 3.2 多级 BOM 树设计器
        m_bom = Permission(parent_id=dir_plm.id, name="多级 BOM 树设计器", code="plm:bom:menu", type="MENU", path="/bom-designer", component="BOMDesignerView", icon="Share", sort_order=32)
        db.add(m_bom)
        db.flush()
        b_bom_create = Permission(parent_id=m_bom.id, name="新建BOM版本", code="plm:bom:create", type="BUTTON", sort_order=1)
        b_bom_edit = Permission(parent_id=m_bom.id, name="编辑BOM节点", code="plm:bom:edit", type="BUTTON", sort_order=2)
        b_bom_release = Permission(parent_id=m_bom.id, name="发布BOM", code="plm:bom:release", type="BUTTON", sort_order=3)
        db.add_all([b_bom_create, b_bom_edit, b_bom_release])

        # 4. ERP 计划与工单 (DIR)
        dir_erp = Permission(name="ERP 计划与工单", code="erp:dir", type="DIR", icon="Tickets", sort_order=40)
        db.add(dir_erp)
        db.flush()

        m_wo = Permission(parent_id=dir_erp.id, name="生产工单管理", code="erp:work_order:menu", type="MENU", path="/work-orders", component="WorkOrderView", icon="List", sort_order=41)
        db.add(m_wo)
        db.flush()
        b_wo_add = Permission(parent_id=m_wo.id, name="创建工单", code="erp:work_order:create", type="BUTTON", sort_order=1)
        b_wo_dispatch = Permission(parent_id=m_wo.id, name="下发派工", code="erp:work_order:dispatch", type="BUTTON", sort_order=2)
        b_wo_close = Permission(parent_id=m_wo.id, name="关闭工单", code="erp:work_order:close", type="BUTTON", sort_order=3)
        db.add_all([b_wo_add, b_wo_dispatch, b_wo_close])

        # 5. MES 车间与质检 (DIR)
        dir_mes = Permission(name="MES 车间与质检", code="mes:dir", type="DIR", icon="TrendCharts", sort_order=50)
        db.add(dir_mes)
        db.flush()

        # 5.1 移动扫码报工
        m_scan = Permission(parent_id=dir_mes.id, name="工位移动扫码报工", code="mes:mobile_report:menu", type="MENU", path="/mobile-report", component="MobileReportView", icon="Cellphone", sort_order=51)
        db.add(m_scan)
        db.flush()
        b_report_submit = Permission(parent_id=m_scan.id, name="工位报工提交", code="mes:report:submit", type="BUTTON", sort_order=1)
        db.add(b_report_submit)

        # 5.2 PLC 打压曲线与测试
        m_test = Permission(parent_id=dir_mes.id, name="PLC 打压曲线与测试", code="mes:pressure_test:menu", type="MENU", path="/pressure-test", component="PressureTestView", icon="Compass", sort_order=52)
        db.add(m_test)
        db.flush()
        b_test_run = Permission(parent_id=m_test.id, name="启动打压测试", code="mes:pressure:run", type="BUTTON", sort_order=1)
        b_test_judge = Permission(parent_id=m_test.id, name="合格判定与出具证书", code="mes:pressure:judge", type="BUTTON", sort_order=2)
        b_test_export = Permission(parent_id=m_test.id, name="导出检测报告", code="mes:pressure:export", type="BUTTON", sort_order=3)
        db.add_all([b_test_run, b_test_judge, b_test_export])

        db.commit()

        # 6. 为系统内置角色分配标准权限
        admin_role = db.query(Role).filter(Role.code == "ADMIN").first()
        eng_role = db.query(Role).filter(Role.code == "ENGINEER").first()
        op_role = db.query(Role).filter(Role.code == "OPERATOR").first()
        qc_role = db.query(Role).filter(Role.code == "QC").first()
        sales_role = db.query(Role).filter(Role.code == "SALES").first()

        all_perms = db.query(Permission).all()
        # 超管拥有全部权限
        if admin_role:
            for p in all_perms:
                db.add(RolePermission(role_id=admin_role.id, permission_id=p.id))

        # 研发工程师: 工作台 + PLM全部 + ERP查看 + MES打压查看
        if eng_role:
            for p in all_perms:
                if p.code.startswith("plm:") or p.code == "dashboard:view" or p.code == "erp:work_order:menu" or p.code == "mes:pressure_test:menu":
                    db.add(RolePermission(role_id=eng_role.id, permission_id=p.id))

        # 操作工: 工作台 + MES扫码报工 + MES启动打压
        if op_role:
            for p in all_perms:
                if p.code in ("dashboard:view", "mes:mobile_report:menu", "mes:report:submit", "mes:pressure_test:menu", "mes:pressure:run"):
                    db.add(RolePermission(role_id=op_role.id, permission_id=p.id))

        # 质检员: 工作台 + MES打压测试全部 (含判定与证书出具) + 物料字典查看
        if qc_role:
            for p in all_perms:
                if p.code.startswith("mes:pressure") or p.code in ("dashboard:view", "plm:material:menu"):
                    db.add(RolePermission(role_id=qc_role.id, permission_id=p.id))

        # 计划与销售: 工作台 + ERP工单全部 + PLM物料查看 + 报表
        if sales_role:
            for p in all_perms:
                if p.code.startswith("erp:") or p.code in ("dashboard:view", "plm:material:menu", "plm:bom:menu"):
                    db.add(RolePermission(role_id=sales_role.id, permission_id=p.id))

        db.commit()
        print("系统标准权限资源树与角色默认权限授权完成！")

permission_service = PermissionService()
