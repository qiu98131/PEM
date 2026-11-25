import os
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.organize import Role, UserRole
from app.models.permission import Permission, RoleDept, RolePermission
from app.models.user import User


class PermissionService:
    @staticmethod
    def get_permission_tree(db: Session) -> List[Dict[str, Any]]:
        """获取全系统树形权限点列表 (DIR, MENU, BUTTON)"""
        all_perms = db.query(Permission).order_by(Permission.sort_order.asc(), Permission.id.asc()).all()
        
        node_map = {}
        for p in all_perms:
            node_map[p.id] = {
                "id": p.id,
                "parent_id": p.parent_id,
                "name": p.name,
                "code": p.code,
                "type": p.type,
                "path": p.path,
                "component": p.component,
                "icon": p.icon,
                "sort_order": p.sort_order,
                "children": []
            }

        tree: List[Dict[str, Any]] = []
        for _pid, node in node_map.items():
            parent_id = node["parent_id"]
            if parent_id and parent_id in node_map:
                node_map[parent_id]["children"].append(node)
            else:
                tree.append(node)
        return tree

    @staticmethod
    def authorize_role(db: Session, role_id: int, permission_ids: List[int]) -> bool:
        """为角色全量分配权限点"""
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("角色不存在或已被删除")

        # 删除旧权限
        db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()

        # 写入新权限（去重）
        unique_pids = set(permission_ids)
        for pid in unique_pids:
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
        db.query(RoleDept).filter(RoleDept.role_id == role_id).delete()
        if data_scope == "CUSTOM" and dept_ids:
            for did in set(dept_ids):
                db.add(RoleDept(role_id=role_id, dept_id=did))

        db.commit()
        return True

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
            exists = db.query(UserRole).filter(UserRole.role_id == role_id, UserRole.user_id == uid).first()
            if not exists:
                user = db.query(User).filter(User.id == uid, User.is_deleted == False).first()
                if user:
                    db.add(UserRole(role_id=role_id, user_id=uid))
                    added_count += 1
        db.commit()
        return added_count

    @staticmethod
    def remove_role_member(db: Session, role_id: int, user_id: int) -> bool:
        """从角色中移除指定员工成员"""
        db.query(UserRole).filter(UserRole.role_id == role_id, UserRole.user_id == user_id).delete()
        db.commit()
        return True

    @staticmethod
    def get_user_permissions(db: Session, user_id: int) -> Dict[str, Any]:
        """获取指定用户的全套角色代码、操作权限点集合与菜单树"""
        user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
        if not user:
            raise ValueError("用户不存在或已被停用")

        # 1. 开发阶段全开模式（非单元测试时所有人全开权限）或超级管理员拥有全站最高权限
        if (settings.DEV_OPEN_ALL_PERMISSIONS and not os.getenv("PYTEST_CURRENT_TEST")) or (user.role and user.role.upper() in ("ADMIN", "SUPERADMIN")):
            all_perms = db.query(Permission).order_by(Permission.sort_order.asc(), Permission.id.asc()).all()
            perm_codes = [p.code for p in all_perms]
            perm_codes.append("*:*:*")
            menu_tree = PermissionService.get_permission_tree(db)
            
            def filter_menus(nodes):
                res = []
                for n in nodes:
                    if n["type"] in ("DIR", "MENU"):
                        item = dict(n)
                        item["children"] = filter_menus(n.get("children", []))
                        res.append(item)
                return res

            return {
                "user_id": user.id,
                "username": user.username,
                "name": user.name,
                "roles": ["ADMIN"],
                "permissions": list(set(perm_codes)),
                "menus": filter_menus(menu_tree)
            }

        # 2. 普通员工：通过用户关联的角色查询绑定的所有有效权限
        user_roles = db.query(Role).join(UserRole, Role.id == UserRole.role_id).filter(
            UserRole.user_id == user.id,
            Role.status == 1,
            Role.is_deleted == False
        ).all()

        role_codes = [r.code for r in user_roles]
        if user.role and user.role not in role_codes:
            role_codes.append(user.role)

        role_ids = [r.id for r in user_roles]
        
        user_perms = db.query(Permission).join(
            RolePermission, Permission.id == RolePermission.permission_id
        ).filter(
            RolePermission.role_id.in_(role_ids)
        ).all() if role_ids else []

        perm_codes = list(set(p.code for p in user_perms))
        perm_ids = set(p.id for p in user_perms)

        # 生成用户可访问的菜单树
        all_tree = PermissionService.get_permission_tree(db)

        def filter_user_menu_tree(nodes):
            res = []
            for node in nodes:
                if node["type"] == "BUTTON":
                    continue
                # 如果是菜单节点且用户拥有对应权限（或者拥有菜单下的任意子按钮权限）
                has_perm = node["id"] in perm_ids or node["code"] in perm_codes
                # 检查子节点是否有权限
                child_menus = filter_user_menu_tree(node.get("children", []))
                
                if node["type"] == "MENU" and (has_perm or child_menus):
                    menu_node = dict(node)
                    menu_node["children"] = child_menus
                    res.append(menu_node)
                elif node["type"] == "DIR" and child_menus:
                    dir_node = dict(node)
                    dir_node["children"] = child_menus
                    res.append(dir_node)
            return res

        return {
            "user_id": user.id,
            "username": user.username,
            "name": user.name,
            "roles": role_codes,
            "permissions": perm_codes,
            "menus": filter_user_menu_tree(all_tree)
        }

    # ================= 系统内置标准权限点树初始化 (以路由 require_permission 编码为准) =================
    @staticmethod
    def _ensure_incremental_permissions(db: Session):
        """增量补全新增权限点与管理员授权，避免非破坏性环境下权限缺失"""
        new_perms = [
            ("mes:work_center:menu", "工作中心与工位建模", "MENU", "/mes/work-centers", "WorkCenterView", "mes:dir"),
            ("mes:work_center:view", "查看工作中心/工位", "BUTTON", None, None, "mes:work_center:menu"),
            ("mes:work_center:create", "新建工作中心/工位", "BUTTON", None, None, "mes:work_center:menu"),
            ("mes:work_center:edit", "修改工作中心/工位", "BUTTON", None, None, "mes:work_center:menu"),
            ("mes:work_center:delete", "删除工作中心/工位", "BUTTON", None, None, "mes:work_center:menu"),
            ("mes:dispatch:menu", "派工中心与流转卡", "MENU", "/mes/dispatch", "DispatchCenterView", "mes:dir"),
            ("mes:dispatch:view", "查看派工池与流转卡", "BUTTON", None, None, "mes:dispatch:menu"),
            ("mes:dispatch:operate", "齐套派工下达与工序报工", "BUTTON", None, None, "mes:dispatch:menu"),
            ("mes:station:menu", "工位触屏操作终端", "MENU", "/mes/station", "TouchStationView", "mes:dir"),
            ("mes:station:view", "查看工位机与EWI作业指导", "BUTTON", None, None, "mes:station:menu"),
            ("mes:station:operate", "工位机扫码与过站打卡", "BUTTON", None, None, "mes:station:menu"),
            ("mes:andon:menu", "现场安灯监控与处置", "MENU", "/mes/andon", "AndonBoardView", "mes:dir"),
            ("mes:andon:view", "查看安灯看板与事件台账", "BUTTON", None, None, "mes:andon:menu"),
            ("mes:andon:create", "现场安灯异常呼叫", "BUTTON", None, None, "mes:andon:menu"),
            ("mes:andon:handle", "安灯响应/排除消警/闭环", "BUTTON", None, None, "mes:andon:menu"),
            ("mes:genealogy:menu", "装配谱系与质量追溯", "MENU", "/mes/genealogy", "AsBuiltGenealogyView", "mes:dir"),
            ("mes:genealogy:view", "查看装配谱系与全息履历", "BUTTON", None, None, "mes:genealogy:menu"),
            ("mes:genealogy:assemble", "整机装配扫码上件", "BUTTON", None, None, "mes:genealogy:menu"),
            ("mes:quality:view", "查看工序质检台账", "BUTTON", None, None, "mes:genealogy:menu"),
            ("mes:quality:inspect", "质量门禁签署与判定", "BUTTON", None, None, "mes:genealogy:menu"),
            ("mes:cockpit:menu", "车间数字化驾驶舱", "MENU", "/mes/cockpit", "MesCockpitView", "mes:dir"),
            ("mes:cockpit:view", "查看车间运营驾驶舱", "BUTTON", None, None, "mes:cockpit:menu"),
            ("mes:analytics:view", "查看OEE与机台停机帕累托", "BUTTON", None, None, "mes:cockpit:menu"),
            ("erp:vehicle:menu", "车辆与派车管理", "MENU", "/erp/vehicles", "VehicleManagementView", "erp:scm:dir"),
            ("erp:vehicle:view", "查看车辆与用车台账", "BUTTON", None, None, "erp:vehicle:menu"),
            ("erp:vehicle:apply", "发起与编辑用车申请", "BUTTON", None, None, "erp:vehicle:menu"),
            ("erp:vehicle:approve", "审批用车与调度派车", "BUTTON", None, None, "erp:vehicle:menu"),
            ("erp:vehicle:guard", "门卫室出厂回厂核签", "BUTTON", None, None, "erp:vehicle:menu"),
            ("erp:vehicle:manage", "维护车辆档案与导入台账", "BUTTON", None, None, "erp:vehicle:menu"),
            ("plm:doc:distribute", "受控发放图纸", "BUTTON", None, None, "plm:doc:menu"),
            ("plm:doc:borrow", "借阅图文档", "BUTTON", None, None, "plm:doc:menu"),
            ("plm:doc:approve", "送审发起图文档审批", "BUTTON", None, None, "plm:doc:menu"),
            ("plm:doc:release", "跳过审批直接发布", "BUTTON", None, None, "plm:doc:menu"),
            ("plm:doc:revise", "图文档改版派生新版", "BUTTON", None, None, "plm:doc:menu"),
            ("asm:dir", "售后与远程运维", "DIR", None, None, None),
            ("asm:dashboard:menu", "售后与运维驾驶舱", "MENU", "/asm/dashboard", "AsmDashboardView", "asm:dir"),
            ("asm:dashboard:view", "查看售后与运维驾驶舱", "BUTTON", None, None, "asm:dashboard:menu"),
            ("asm:install:menu", "现场安调与终验收", "MENU", "/asm/installations", "InstallationSatView", "asm:dir"),
            ("asm:install:view", "查看现场安调验收单", "BUTTON", None, None, "asm:install:menu"),
            ("asm:install:create", "建档与编制终验收单", "BUTTON", None, None, "asm:install:menu"),
            ("asm:install:approve", "核准终验收与锁定质保", "BUTTON", None, None, "asm:install:menu"),
            ("asm:ticket:menu", "售后报修工单", "MENU", "/asm/tickets", "ServiceTicketView", "asm:dir"),
            ("asm:ticket:view", "查看售后工单与出生证明", "BUTTON", None, None, "asm:ticket:menu"),
            ("asm:ticket:create", "受理与新建售后工单", "BUTTON", None, None, "asm:ticket:menu"),
            ("asm:ticket:dispatch", "指派售后人员与定责", "BUTTON", None, None, "asm:ticket:menu"),
            ("asm:ticket:handle", "登记轨迹/复测/派车联动", "BUTTON", None, None, "asm:ticket:menu"),
            ("asm:ticket:close", "关闭售后工单", "BUTTON", None, None, "asm:ticket:menu"),
            ("asm:remote:menu", "设备远程监控台", "MENU", "/asm/remote", "RemoteOpsConsoleView", "asm:dir"),
            ("asm:remote:view", "查看设备远程态势与报警", "BUTTON", None, None, "asm:remote:menu"),
            ("asm:remote:diagnose", "指令安全校验与离线包导入", "BUTTON", None, None, "asm:remote:menu"),
            ("asm:remote:secret_manage", "签发/吊销设备接入密钥", "BUTTON", None, None, "asm:remote:menu"),
            ("system:feedback:menu", "问题反馈与建议", "MENU", "/feedbacks", "FeedbackView", "system:dir"),
            ("system:feedback:view", "查看公开问题反馈池", "BUTTON", None, None, "system:feedback:menu"),
            ("system:feedback:submit", "提报反馈与点赞评论", "BUTTON", None, None, "system:feedback:menu"),
            ("system:feedback:handle", "处置/指派/置顶/删除反馈", "BUTTON", None, None, "system:feedback:menu"),
        ]
        admin_roles = db.query(Role).filter((Role.code == "ADMIN") | (Role.code == "SuperADMIN")).all()
        eng_role = db.query(Role).filter(Role.code == "ENGINEER").first()
        qc_role = db.query(Role).filter(Role.code == "QC").first()
        sales_role = db.query(Role).filter(Role.code == "SALES").first()
        op_role = db.query(Role).filter(Role.code == "OPERATOR").first()
        pdm_admin_role = db.query(Role).filter(Role.code == "PDM_DOC_ADMIN").first()
        pdm_reader_role = db.query(Role).filter(Role.code == "PDM_DOC_READER").first()
        after_sales_role = db.query(Role).filter(Role.code == "AFTER_SALES", Role.is_deleted == False).first()

        added = False
        if not after_sales_role:
            after_sales_role = Role(
                code="AFTER_SALES",
                name="售后服务工程师",
                category="业务角色",
                data_scope="ALL",
                description="具备ASM现场终验收审批、售后工单处理定责与远程诊断运维全部权限",
                sort_order=8,
            )
            db.add(after_sales_role)
            db.flush()
            added = True

        code_perm_map = {p.code: p for p in db.query(Permission).all()}
        asm_icon_map = {
            "asm:dir": ("Service", 65),
            "asm:dashboard:menu": ("DataAnalysis", 66),
            "asm:install:menu": ("Checked", 67),
            "asm:ticket:menu": ("Headset", 68),
            "asm:remote:menu": ("Monitor", 69),
            "system:feedback:menu": ("ChatDotSquare", 32),
        }

        for code, name, ptype, path, comp, parent_code in new_perms:
            if code not in code_perm_map:
                parent_id = code_perm_map[parent_code].id if parent_code in code_perm_map else None
                icon_val, sort_val = asm_icon_map.get(
                    code, ("Van" if code == "erp:vehicle:menu" else None, 5 if code == "erp:vehicle:menu" else 0)
                )
                p = Permission(
                    name=name,
                    code=code,
                    type=ptype,
                    path=path,
                    component=comp,
                    icon=icon_val,
                    sort_order=sort_val,
                    parent_id=parent_id,
                )
                db.add(p)
                db.flush()
                code_perm_map[code] = p
                added = True
                for a_role in admin_roles:
                    db.add(RolePermission(role_id=a_role.id, permission_id=p.id))

                # 额外授权给业务角色
                if code in ("mes:cockpit:menu", "mes:cockpit:view", "mes:analytics:view"):
                    if eng_role:
                        db.add(RolePermission(role_id=eng_role.id, permission_id=p.id))
                    if qc_role:
                        db.add(RolePermission(role_id=qc_role.id, permission_id=p.id))
                    if sales_role:
                        db.add(RolePermission(role_id=sales_role.id, permission_id=p.id))
                if code in ("mes:cockpit:menu", "mes:cockpit:view"):
                    if op_role:
                        db.add(RolePermission(role_id=op_role.id, permission_id=p.id))
                if code.startswith("erp:vehicle:"):
                    if sales_role:
                        db.add(RolePermission(role_id=sales_role.id, permission_id=p.id))
                    if code in ("erp:vehicle:menu", "erp:vehicle:view", "erp:vehicle:apply"):
                        for r in (eng_role, qc_role, op_role, after_sales_role):
                            if r:
                                db.add(RolePermission(role_id=r.id, permission_id=p.id))
                if code == "plm:doc:distribute":
                    if eng_role:
                        db.add(RolePermission(role_id=eng_role.id, permission_id=p.id))
                    if pdm_admin_role:
                        db.add(RolePermission(role_id=pdm_admin_role.id, permission_id=p.id))
                if code == "plm:doc:borrow":
                    for r in (eng_role, qc_role, sales_role, op_role, pdm_admin_role, pdm_reader_role):
                        if r:
                            db.add(RolePermission(role_id=r.id, permission_id=p.id))
                if code in ("plm:doc:approve", "plm:doc:revise"):
                    if eng_role:
                        db.add(RolePermission(role_id=eng_role.id, permission_id=p.id))
                    if pdm_admin_role:
                        db.add(RolePermission(role_id=pdm_admin_role.id, permission_id=p.id))
                if code == "plm:doc:release":
                    if pdm_admin_role:
                        db.add(RolePermission(role_id=pdm_admin_role.id, permission_id=p.id))
                if code.startswith("asm:"):
                    if after_sales_role:
                        db.add(RolePermission(role_id=after_sales_role.id, permission_id=p.id))
                    if sales_role and code in (
                        "asm:dashboard:menu", "asm:dashboard:view",
                        "asm:install:menu", "asm:install:view",
                        "asm:ticket:menu", "asm:ticket:view", "asm:ticket:create",
                    ):
                        db.add(RolePermission(role_id=sales_role.id, permission_id=p.id))
                    if eng_role and code in (
                        "asm:dashboard:menu", "asm:dashboard:view",
                        "asm:ticket:menu", "asm:ticket:view",
                        "asm:remote:menu", "asm:remote:view", "asm:remote:diagnose",
                    ):
                        db.add(RolePermission(role_id=eng_role.id, permission_id=p.id))
                    if qc_role and code in ("asm:install:menu", "asm:install:view", "asm:ticket:menu", "asm:ticket:view"):
                        db.add(RolePermission(role_id=qc_role.id, permission_id=p.id))
                if code in ("system:feedback:menu", "system:feedback:view", "system:feedback:submit"):
                    for r in (eng_role, qc_role, sales_role, op_role, pdm_admin_role, pdm_reader_role, after_sales_role):
                        if r:
                            db.add(RolePermission(role_id=r.id, permission_id=p.id))

        # 确保全体内置角色具备系统问题反馈提报与公开池查阅权限
        for staff_role in (eng_role, qc_role, sales_role, op_role, pdm_admin_role, pdm_reader_role, after_sales_role):
            if not staff_role:
                continue
            existing_pids = {
                r[0]
                for r in db.query(RolePermission.permission_id)
                .filter(RolePermission.role_id == staff_role.id)
                .all()
            }
            for fb_code in ("system:feedback:menu", "system:feedback:view", "system:feedback:submit"):
                p_obj = code_perm_map.get(fb_code)
                if p_obj and p_obj.id not in existing_pids:
                    db.add(RolePermission(role_id=staff_role.id, permission_id=p_obj.id))
                    added = True

        # 确保 AFTER_SALES 角色已绑定基础看图/看BOM/派车权限
        if after_sales_role:
            existing_as_pids = {
                r[0]
                for r in db.query(RolePermission.permission_id)
                .filter(RolePermission.role_id == after_sales_role.id)
                .all()
            }
            for base_code in (
                "dashboard:view",
                "plm:equip:menu",
                "plm:bom:view",
                "plm:item:view",
                "plm:doc:view",
                "mes:pressure:view",
                "erp:vehicle:menu",
                "erp:vehicle:view",
                "erp:vehicle:apply",
            ):
                p_obj = code_perm_map.get(base_code)
                if p_obj and p_obj.id not in existing_as_pids:
                    db.add(RolePermission(role_id=after_sales_role.id, permission_id=p_obj.id))
                    added = True

        if added:
            db.commit()


    @staticmethod
    def init_system_permissions(db: Session, force_refresh: bool = False):
        """初始化制造管理系统标准权限点与默认角色授权（规范 资源:动作 命名）"""
        if db.query(Permission).count() > 0 and not force_refresh:
            PermissionService._ensure_incremental_permissions(db)
            return

        if force_refresh:
            print("正在重构并刷新全系统标准权限资源树与角色授权...")
            db.query(RolePermission).delete()
            db.query(Permission).delete()
            db.commit()

        print("开始播种制造管理系统标准权限资源树 (目录/菜单/按钮)...")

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
        
        # 用户与组织按钮权限点 (与路由 require_permission 100% 对齐)
        b_user_view = Permission(parent_id=m_org.id, name="查看员工列表", code="system:user:view", type="BUTTON", sort_order=1)
        b_user_add = Permission(parent_id=m_org.id, name="新增员工", code="system:user:create", type="BUTTON", sort_order=2)
        b_user_edit = Permission(parent_id=m_org.id, name="编辑员工", code="system:user:edit", type="BUTTON", sort_order=3)
        b_user_del = Permission(parent_id=m_org.id, name="删除员工", code="system:user:delete", type="BUTTON", sort_order=4)
        b_user_pwd = Permission(parent_id=m_org.id, name="重置密码", code="system:user:reset_pwd", type="BUTTON", sort_order=5)
        
        b_org_view = Permission(parent_id=m_org.id, name="查看组织架构", code="system:organize:view", type="BUTTON", sort_order=6)
        b_org_add = Permission(parent_id=m_org.id, name="新增组织部门", code="system:organize:create", type="BUTTON", sort_order=7)
        b_org_edit = Permission(parent_id=m_org.id, name="修改组织部门", code="system:organize:edit", type="BUTTON", sort_order=8)
        b_org_del = Permission(parent_id=m_org.id, name="删除组织部门", code="system:organize:delete", type="BUTTON", sort_order=9)
        
        b_pos_view = Permission(parent_id=m_org.id, name="查看岗位列表", code="system:position:view", type="BUTTON", sort_order=10)
        b_pos_add = Permission(parent_id=m_org.id, name="新增岗位", code="system:position:create", type="BUTTON", sort_order=11)
        b_pos_edit = Permission(parent_id=m_org.id, name="修改岗位", code="system:position:edit", type="BUTTON", sort_order=12)
        b_pos_del = Permission(parent_id=m_org.id, name="删除岗位", code="system:position:delete", type="BUTTON", sort_order=13)
        
        b_org_dd_sync = Permission(parent_id=m_org.id, name="从钉钉同步通讯录", code="system:dingtalk:sync", type="BUTTON", sort_order=14)

        db.add_all([
            b_user_view, b_user_add, b_user_edit, b_user_del, b_user_pwd,
            b_org_view, b_org_add, b_org_edit, b_org_del,
            b_pos_view, b_pos_add, b_pos_edit, b_pos_del,
            b_org_dd_sync
        ])

        # 2.2 角色与权限管理
        m_role = Permission(parent_id=dir_system.id, name="角色与权限管理", code="system:role:menu", type="MENU", path="/role-permission", component="RolePermissionView", icon="Lock", sort_order=22)
        db.add(m_role)
        db.flush()
        
        b_role_view = Permission(parent_id=m_role.id, name="查看角色列表", code="system:role:view", type="BUTTON", sort_order=1)
        b_role_add = Permission(parent_id=m_role.id, name="新增角色", code="system:role:create", type="BUTTON", sort_order=2)
        b_role_edit = Permission(parent_id=m_role.id, name="编辑角色", code="system:role:edit", type="BUTTON", sort_order=3)
        b_role_del = Permission(parent_id=m_role.id, name="删除角色", code="system:role:delete", type="BUTTON", sort_order=4)
        
        b_perm_view = Permission(parent_id=m_role.id, name="查看权限树", code="system:permission:view", type="BUTTON", sort_order=5)
        b_perm_auth = Permission(parent_id=m_role.id, name="角色功能授权与数据范围", code="system:permission:authorize", type="BUTTON", sort_order=6)
        b_role_assign = Permission(parent_id=m_role.id, name="角色成员分配与移除", code="system:role:assign", type="BUTTON", sort_order=7)

        db.add_all([b_role_view, b_role_add, b_role_edit, b_role_del, b_perm_view, b_perm_auth, b_role_assign])

        # 2.3 数据字典管理
        m_dict = Permission(parent_id=dir_system.id, name="数据字典管理", code="system:dictionary:menu", type="MENU", path="/dictionaries", component="DictionaryView", icon="Notebook", sort_order=23)
        db.add(m_dict)
        db.flush()
        b_dict_view = Permission(parent_id=m_dict.id, name="查看字典分类与字典项", code="system:dictionary:view", type="BUTTON", sort_order=1)
        b_dict_add = Permission(parent_id=m_dict.id, name="新增字典分类/字典项", code="system:dictionary:create", type="BUTTON", sort_order=2)
        b_dict_edit = Permission(parent_id=m_dict.id, name="编辑字典分类/字典项", code="system:dictionary:edit", type="BUTTON", sort_order=3)
        b_dict_del = Permission(parent_id=m_dict.id, name="删除字典分类/字典项", code="system:dictionary:delete", type="BUTTON", sort_order=4)
        db.add_all([b_dict_view, b_dict_add, b_dict_edit, b_dict_del])

        # 2.4 代码生成器 (JNPF核心生产力工具)
        m_codegen = Permission(parent_id=dir_system.id, name="代码生成器", code="system:codegen:menu", type="MENU", path="/codegen", component="GeneratorView", icon="Cpu", sort_order=24)
        db.add(m_codegen)
        db.flush()
        b_codegen_view = Permission(parent_id=m_codegen.id, name="查看物理表与代码预览", code="system:codegen:view", type="BUTTON", sort_order=1)
        b_codegen_gen = Permission(parent_id=m_codegen.id, name="生成下载ZIP与应用代码", code="system:codegen:generate", type="BUTTON", sort_order=2)
        db.add_all([b_codegen_view, b_codegen_gen])

        # 2.5 动态表单设计器 (JNPF核心低代码动态表单引擎)
        m_form = Permission(parent_id=dir_system.id, name="动态表单设计器", code="system:form:menu", type="MENU", path="/form-designer", component="FormDesignerView", icon="DocumentChecked", sort_order=25)
        db.add(m_form)
        db.flush()
        b_form_view = Permission(parent_id=m_form.id, name="查看表单设计列表与Schema", code="system:form:view", type="BUTTON", sort_order=1)
        b_form_create = Permission(parent_id=m_form.id, name="创建与复制表单设计", code="system:form:create", type="BUTTON", sort_order=2)
        b_form_edit = Permission(parent_id=m_form.id, name="编辑与保存表单设计", code="system:form:edit", type="BUTTON", sort_order=3)
        b_form_del = Permission(parent_id=m_form.id, name="删除表单设计", code="system:form:delete", type="BUTTON", sort_order=4)
        b_form_pub = Permission(parent_id=m_form.id, name="发布与下线表单设计", code="system:form:publish", type="BUTTON", sort_order=5)
        b_form_data = Permission(parent_id=m_form.id, name="填报提交与查看表单数据", code="system:form:data", type="BUTTON", sort_order=6)
        db.add_all([b_form_view, b_form_create, b_form_edit, b_form_del, b_form_pub, b_form_data])

        # 2.6 系统操作日志 (审计与安全溯源)
        m_log = Permission(parent_id=dir_system.id, name="系统操作日志", code="system:log:menu", type="MENU", path="/logs", component="LogView", icon="DocumentCopy", sort_order=26)
        db.add(m_log)
        db.flush()
        b_log_view = Permission(parent_id=m_log.id, name="查看操作与登录日志", code="system:log:view", type="BUTTON", sort_order=1)
        b_log_del = Permission(parent_id=m_log.id, name="删除与清空日志", code="system:log:delete", type="BUTTON", sort_order=2)
        db.add_all([b_log_view, b_log_del])

        # 2.7 消息通知中心 (多端协同与全员触达)
        m_msg = Permission(parent_id=dir_system.id, name="消息通知中心", code="system:message:menu", type="MENU", path="/messages", component="MessageView", icon="Bell", sort_order=27)
        db.add(m_msg)
        db.flush()
        b_msg_view = Permission(parent_id=m_msg.id, name="查看消息与收件箱", code="system:message:view", type="BUTTON", sort_order=1)
        b_msg_add = Permission(parent_id=m_msg.id, name="发布消息与钉钉工作通知", code="system:message:create", type="BUTTON", sort_order=2)
        b_msg_del = Permission(parent_id=m_msg.id, name="删除与撤回消息", code="system:message:delete", type="BUTTON", sort_order=3)
        db.add_all([b_msg_view, b_msg_add, b_msg_del])

        # 2.8 数据中心管理
        m_datacenter = Permission(parent_id=dir_system.id, name="数据中心管理", code="system:datacenter:menu", type="MENU", path="/datacenter", component="DataCenterView", icon="Coin", sort_order=28)
        db.add(m_datacenter)
        db.flush()
        b_dt_view = Permission(parent_id=m_datacenter.id, name="查看数据建模与表结构", code="system:datacenter:view", type="BUTTON", sort_order=1)
        b_dt_manage = Permission(parent_id=m_datacenter.id, name="在线建模/建表DDL/SQL调试/数据服务", code="system:datacenter:manage", type="BUTTON", sort_order=2)
        db.add_all([b_dt_view, b_dt_manage])

        # 2.9 流程设计管理 (工作流引擎)
        m_flow_proc = Permission(parent_id=dir_system.id, name="流程设计管理", code="workflow:process:menu", type="MENU", path="/workflow", component="WorkflowProcessView", icon="Operation", sort_order=29)
        db.add(m_flow_proc)
        db.flush()
        b_fp_view = Permission(parent_id=m_flow_proc.id, name="查看流程设计", code="workflow:process:view", type="BUTTON", sort_order=1)
        b_fp_add = Permission(parent_id=m_flow_proc.id, name="新建流程", code="workflow:process:create", type="BUTTON", sort_order=2)
        b_fp_edit = Permission(parent_id=m_flow_proc.id, name="编辑流程设计", code="workflow:process:edit", type="BUTTON", sort_order=3)
        b_fp_del = Permission(parent_id=m_flow_proc.id, name="删除流程", code="workflow:process:delete", type="BUTTON", sort_order=4)
        b_fp_pub = Permission(parent_id=m_flow_proc.id, name="发布与停用流程", code="workflow:process:publish", type="BUTTON", sort_order=5)
        db.add_all([b_fp_view, b_fp_add, b_fp_edit, b_fp_del, b_fp_pub])

        # 2.10 流程审批工作台
        m_flow_task = Permission(parent_id=dir_system.id, name="流程审批工作台", code="workflow:task:menu", type="MENU", path="/workflow/tasks", component="WorkflowTaskView", icon="List", sort_order=30)
        db.add(m_flow_task)
        db.flush()
        b_ft_view = Permission(parent_id=m_flow_task.id, name="查看待办与已办任务", code="workflow:task:view", type="BUTTON", sort_order=1)
        b_ft_app = Permission(parent_id=m_flow_task.id, name="处理审批与流转", code="workflow:task:approve", type="BUTTON", sort_order=2)
        db.add_all([b_ft_view, b_ft_app])

        # 2.11 平台与钉钉设置
        m_setting = Permission(parent_id=dir_system.id, name="平台与钉钉设置", code="system:settings:menu", type="MENU", path="/settings", component="SettingsView", icon="Setting", sort_order=31)
        db.add(m_setting)
        db.flush()
        b_setting_manage = Permission(parent_id=m_setting.id, name="保存钉钉参数与测试连通性", code="system:dingtalk:manage", type="BUTTON", sort_order=1)
        db.add(b_setting_manage)

        # 2.12 问题反馈与建议 (公开反馈池与全员提报入口)
        m_feedback = Permission(parent_id=dir_system.id, name="问题反馈与建议", code="system:feedback:menu", type="MENU", path="/feedbacks", component="FeedbackView", icon="ChatDotSquare", sort_order=32)
        db.add(m_feedback)
        db.flush()
        b_fb_view = Permission(parent_id=m_feedback.id, name="查看公开问题反馈池", code="system:feedback:view", type="BUTTON", sort_order=1)
        b_fb_submit = Permission(parent_id=m_feedback.id, name="提报反馈与点赞评论", code="system:feedback:submit", type="BUTTON", sort_order=2)
        b_fb_handle = Permission(parent_id=m_feedback.id, name="处置/指派/置顶/删除反馈", code="system:feedback:handle", type="BUTTON", sort_order=3)
        db.add_all([b_fb_view, b_fb_submit, b_fb_handle])

        # 3. PLM 研发工程 (DIR)
        dir_plm = Permission(name="PLM 研发工程", code="plm:dir", type="DIR", icon="Box", sort_order=40)
        db.add(dir_plm)
        db.flush()

        # 3.1 主物料与图号字典
        m_mat = Permission(parent_id=dir_plm.id, name="主物料与图号字典", code="plm:item:menu", type="MENU", path="/materials", component="MaterialListView", icon="Document", sort_order=31)
        db.add(m_mat)
        db.flush()
        b_mat_view = Permission(parent_id=m_mat.id, name="查看物料档案与版本链", code="plm:item:view", type="BUTTON", sort_order=1)
        b_mat_add = Permission(parent_id=m_mat.id, name="创建物料", code="plm:item:create", type="BUTTON", sort_order=2)
        b_mat_edit = Permission(parent_id=m_mat.id, name="编辑与升版物料", code="plm:item:edit", type="BUTTON", sort_order=3)
        b_mat_del = Permission(parent_id=m_mat.id, name="删除物料", code="plm:item:delete", type="BUTTON", sort_order=4)
        db.add_all([b_mat_view, b_mat_add, b_mat_edit, b_mat_del])

        # 3.2 图文档一等对象管理
        m_doc = Permission(parent_id=dir_plm.id, name="图文档一等对象管理", code="plm:doc:menu", type="MENU", path="/documents", component="DocumentView", icon="Files", sort_order=32)
        db.add(m_doc)
        db.flush()
        b_doc_view = Permission(parent_id=m_doc.id, name="查看受控图文档与版本", code="plm:doc:view", type="BUTTON", sort_order=1)
        b_doc_add = Permission(parent_id=m_doc.id, name="上传与创建新文档", code="plm:doc:create", type="BUTTON", sort_order=2)
        b_doc_edit = Permission(parent_id=m_doc.id, name="编辑/升版/发布文档", code="plm:doc:edit", type="BUTTON", sort_order=3)
        b_doc_del = Permission(parent_id=m_doc.id, name="删除受控文档", code="plm:doc:delete", type="BUTTON", sort_order=4)
        b_doc_dist = Permission(parent_id=m_doc.id, name="受控发放图纸", code="plm:doc:distribute", type="BUTTON", sort_order=5)
        b_doc_borrow = Permission(parent_id=m_doc.id, name="借阅图文档", code="plm:doc:borrow", type="BUTTON", sort_order=6)
        b_doc_approve = Permission(parent_id=m_doc.id, name="送审发起图文档审批", code="plm:doc:approve", type="BUTTON", sort_order=7)
        b_doc_release = Permission(parent_id=m_doc.id, name="跳过审批直接发布", code="plm:doc:release", type="BUTTON", sort_order=8)
        b_doc_revise = Permission(parent_id=m_doc.id, name="图文档改版派生新版", code="plm:doc:revise", type="BUTTON", sort_order=9)
        db.add_all([b_doc_view, b_doc_add, b_doc_edit, b_doc_del, b_doc_dist, b_doc_borrow, b_doc_approve, b_doc_release, b_doc_revise])

        # 3.3 多级 BOM 树与家族谱系
        m_bom = Permission(parent_id=dir_plm.id, name="多级 BOM 树与谱系", code="plm:bom:menu", type="MENU", path="/bom-designer", component="BOMDesignerView", icon="Share", sort_order=33)
        db.add(m_bom)
        db.flush()
        b_bom_view = Permission(parent_id=m_bom.id, name="查看多级BOM树与谱系", code="plm:bom:view", type="BUTTON", sort_order=1)
        b_bom_create = Permission(parent_id=m_bom.id, name="创建BOM单据", code="plm:bom:create", type="BUTTON", sort_order=2)
        b_bom_edit = Permission(parent_id=m_bom.id, name="编辑/升版/发布BOM", code="plm:bom:edit", type="BUTTON", sort_order=3)
        b_bom_del = Permission(parent_id=m_bom.id, name="删除BOM单据", code="plm:bom:delete", type="BUTTON", sort_order=4)
        db.add_all([b_bom_view, b_bom_create, b_bom_edit, b_bom_del])

        # 3.4 工程变更管理 (ECN/CMII)
        m_ecn = Permission(parent_id=dir_plm.id, name="工程变更管理 (ECN)", code="plm:ecn:menu", type="MENU", path="/ecn", component="ECNListView", icon="Tickets", sort_order=34)
        db.add(m_ecn)
        db.flush()
        b_ecn_view = Permission(parent_id=m_ecn.id, name="查看ECN变更单列表", code="plm:ecn:view", type="BUTTON", sort_order=1)
        b_ecn_add = Permission(parent_id=m_ecn.id, name="申请创建工程变更单", code="plm:ecn:create", type="BUTTON", sort_order=2)
        b_ecn_edit = Permission(parent_id=m_ecn.id, name="编辑变更单与影响对象", code="plm:ecn:edit", type="BUTTON", sort_order=3)
        b_ecn_audit = Permission(parent_id=m_ecn.id, name="审核/审批/执行生效ECN", code="plm:ecn:audit", type="BUTTON", sort_order=4)
        b_ecn_del = Permission(parent_id=m_ecn.id, name="删除工程变更单", code="plm:ecn:delete", type="BUTTON", sort_order=5)
        db.add_all([b_ecn_view, b_ecn_add, b_ecn_edit, b_ecn_audit, b_ecn_del])

        # 3.5 CAPP 工艺路线与工时定额
        m_routing = Permission(parent_id=dir_plm.id, name="CAPP 工艺路线与工时", code="plm:routing:menu", type="MENU", path="/routings", component="RoutingView", icon="Connection", sort_order=35)
        db.add(m_routing)
        db.flush()
        b_routing_view = Permission(parent_id=m_routing.id, name="查看工艺路线与定额工时", code="plm:routing:view", type="BUTTON", sort_order=1)
        b_routing_edit = Permission(parent_id=m_routing.id, name="编制/修改/改版工艺路线", code="plm:routing:edit", type="BUTTON", sort_order=2)
        b_routing_appr = Permission(parent_id=m_routing.id, name="发布生效工艺路线", code="plm:routing:approve", type="BUTTON", sort_order=3)
        db.add_all([b_routing_view, b_routing_edit, b_routing_appr])

        # 3.6 技术通知单与长周期采购提报
        m_tn = Permission(parent_id=dir_plm.id, name="技术通知单与长周期采购", code="plm:tech_notice:menu", type="MENU", path="/plm/tech-notices", component="TechNoticeView", icon="Bell", sort_order=36)
        db.add(m_tn)
        db.flush()
        b_tn_view = Permission(parent_id=m_tn.id, name="查看技术通知单", code="plm:tech_notice:view", type="BUTTON", sort_order=1)
        b_tn_create = Permission(parent_id=m_tn.id, name="编制技术通知单", code="plm:tech_notice:create", type="BUTTON", sort_order=2)
        b_tn_edit = Permission(parent_id=m_tn.id, name="编辑技术通知单", code="plm:tech_notice:edit", type="BUTTON", sort_order=3)
        b_tn_del = Permission(parent_id=m_tn.id, name="删除技术通知单", code="plm:tech_notice:delete", type="BUTTON", sort_order=4)
        b_tn_appr = Permission(parent_id=m_tn.id, name="审批技术通知单", code="plm:tech_notice:approve", type="BUTTON", sort_order=5)
        db.add_all([b_tn_view, b_tn_create, b_tn_edit, b_tn_del, b_tn_appr])

        # 4. ERP 计划与销售 (DIR)
        dir_erp = Permission(name="ERP 计划与销售", code="erp:dir", type="DIR", icon="Tickets", sort_order=40)
        db.add(dir_erp)
        db.flush()

        # 4.1 销售管理 (二级目录)
        dir_sales = Permission(parent_id=dir_erp.id, name="销售管理", code="erp:sales:dir", type="DIR", icon="TrendCharts", sort_order=41)
        db.add(dir_sales)
        db.flush()

        # 4.1.1 销售管理工作台
        m_sales_hub = Permission(parent_id=dir_sales.id, name="销售管理工作台", code="erp:sales:menu", type="MENU", path="/erp/sales", component="SalesManagementView", icon="DataBoard", sort_order=1)
        db.add(m_sales_hub)
        db.flush()
        b_sales_view = Permission(parent_id=m_sales_hub.id, name="查看销售管理工作台", code="erp:sales:view", type="BUTTON", sort_order=1)
        db.add(b_sales_view)

        # 4.1.2 非标销售订单 (挂在销售管理下)
        m_order = Permission(parent_id=dir_sales.id, name="非标销售订单", code="erp:order:menu", type="MENU", path="/erp/order", component="OrderView", icon="Document", sort_order=2)
        db.add(m_order)
        db.flush()
        b_ord_view = Permission(parent_id=m_order.id, name="查看订单列表与明细", code="erp:order:view", type="BUTTON", sort_order=1)
        b_ord_create = Permission(parent_id=m_order.id, name="创建销售订单草稿", code="erp:order:create", type="BUTTON", sort_order=2)
        b_ord_edit = Permission(parent_id=m_order.id, name="编辑修改订单", code="erp:order:edit", type="BUTTON", sort_order=3)
        b_ord_submit = Permission(parent_id=m_order.id, name="发起合同会签审批", code="erp:order:submit", type="BUTTON", sort_order=4)
        b_ord_appr = Permission(parent_id=m_order.id, name="确认订单并签发T号", code="erp:order:approve", type="BUTTON", sort_order=5)
        b_ord_del = Permission(parent_id=m_order.id, name="删除/作废订单", code="erp:order:delete", type="BUTTON", sort_order=6)
        db.add_all([b_ord_view, b_ord_create, b_ord_edit, b_ord_submit, b_ord_appr, b_ord_del])

        # 4.1.3 项目立项台账 (挂在销售管理下)
        m_prj = Permission(parent_id=dir_sales.id, name="项目立项台账", code="erp:project:menu", type="MENU", path="/projects", component="ProjectListView", icon="Folder", sort_order=3)
        db.add(m_prj)
        db.flush()
        b_prj_view = Permission(parent_id=m_prj.id, name="查看项目列表与订单", code="erp:project:view", type="BUTTON", sort_order=1)
        b_prj_create = Permission(parent_id=m_prj.id, name="新建项目立项", code="erp:project:create", type="BUTTON", sort_order=2)
        b_prj_edit = Permission(parent_id=m_prj.id, name="编辑与更新项目", code="erp:project:edit", type="BUTTON", sort_order=3)
        b_prj_del = Permission(parent_id=m_prj.id, name="删除项目", code="erp:project:delete", type="BUTTON", sort_order=4)
        db.add_all([b_prj_view, b_prj_create, b_prj_edit, b_prj_del])

        # 4.1.4 作业号全链视图 (挂在销售管理下)
        m_job_chain = Permission(parent_id=dir_sales.id, name="作业号全链视图", code="erp:job:menu", type="MENU", path="/erp/job-chain", component="JobChainView", icon="Share", sort_order=4)
        db.add(m_job_chain)
        db.flush()
        b_job_view = Permission(parent_id=m_job_chain.id, name="查看作业号全链时间线", code="erp:job:view", type="BUTTON", sort_order=1)
        db.add(b_job_view)

        # 4.1.5 业务伙伴与客户主档 (挂在销售管理下)
        m_partner = Permission(parent_id=dir_sales.id, name="业务伙伴与客户主档", code="erp:partner:menu", type="MENU", path="/partners", component="PartnerView", icon="OfficeBuilding", sort_order=5)
        db.add(m_partner)
        db.flush()
        b_partner_view = Permission(parent_id=m_partner.id, name="查看客户/供应商/仓库库位", code="erp:partner:view", type="BUTTON", sort_order=1)
        b_partner_edit = Permission(parent_id=m_partner.id, name="维护客户/供应商/仓库库位", code="erp:partner:edit", type="BUTTON", sort_order=2)
        db.add_all([b_partner_view, b_partner_edit])

        # 4.2 生产计划与调度 (二级目录)
        dir_plan = Permission(parent_id=dir_erp.id, name="计划与制造调度", code="erp:plan:dir", type="DIR", icon="Calendar", sort_order=42)
        db.add(dir_plan)
        db.flush()

        # 4.2.1 主生产计划 MPS (挂在计划与调度下)
        m_mps = Permission(parent_id=dir_plan.id, name="主生产计划 (MPS)", code="erp:mps:menu", type="MENU", path="/erp/mps", component="MpsBoardView", icon="Calendar", sort_order=1)
        db.add(m_mps)
        db.flush()
        b_mps_view = Permission(parent_id=m_mps.id, name="查看周桶排产看板", code="erp:mps:view", type="BUTTON", sort_order=1)
        b_mps_create = Permission(parent_id=m_mps.id, name="创建计划版本", code="erp:mps:create", type="BUTTON", sort_order=2)
        b_mps_edit = Permission(parent_id=m_mps.id, name="编辑调整周桶计划", code="erp:mps:edit", type="BUTTON", sort_order=3)
        b_mps_calc = Permission(parent_id=m_mps.id, name="试算需求与负荷", code="erp:mps:calc", type="BUTTON", sort_order=4)
        b_mps_appr = Permission(parent_id=m_mps.id, name="会签与审批计划", code="erp:mps:approve", type="BUTTON", sort_order=5)
        b_mps_pub = Permission(parent_id=m_mps.id, name="发布计划版本生成PIR", code="erp:mps:publish", type="BUTTON", sort_order=6)
        db.add_all([b_mps_view, b_mps_create, b_mps_edit, b_mps_calc, b_mps_appr, b_mps_pub])

        # 4.2.2 物料需求计划 MRP (挂在计划与调度下)
        m_mrp = Permission(parent_id=dir_plan.id, name="物料需求计划 (MRP)", code="erp:mrp:menu", type="MENU", path="/erp/mrp", component="MrpRunView", icon="Cpu", sort_order=2)
        db.add(m_mrp)
        db.flush()
        b_mrp_view = Permission(parent_id=m_mrp.id, name="查看建议清单与pegging追溯", code="erp:mrp:view", type="BUTTON", sort_order=1)
        b_mrp_run = Permission(parent_id=m_mrp.id, name="执行MRP运算", code="erp:mrp:run", type="BUTTON", sort_order=2)
        b_mrp_conv = Permission(parent_id=m_mrp.id, name="批量转PR与工单草案", code="erp:mrp:convert", type="BUTTON", sort_order=3)
        b_mrp_firm = Permission(parent_id=m_mrp.id, name="人工锁定建议", code="erp:mrp:edit", type="BUTTON", sort_order=4)
        db.add_all([b_mrp_view, b_mrp_run, b_mrp_conv, b_mrp_firm])

        # 4.3 采购与仓储供应链 (二级目录)
        dir_scm = Permission(parent_id=dir_erp.id, name="采购与仓储供应链", code="erp:scm:dir", type="DIR", icon="Goods", sort_order=43)
        db.add(dir_scm)
        db.flush()

        # 4.3.1 采购管理与价格库 (挂在采购与供应链下)
        m_pur = Permission(parent_id=dir_scm.id, name="采购管理与价格库", code="erp:purchase:menu", type="MENU", path="/erp/purchase", component="PurchaseView", icon="Goods", sort_order=1)
        db.add(m_pur)
        db.flush()
        b_pr_view = Permission(parent_id=m_pur.id, name="查看请购单", code="erp:pr:view", type="BUTTON", sort_order=1)
        b_pr_create = Permission(parent_id=m_pur.id, name="创建请购单", code="erp:pr:create", type="BUTTON", sort_order=2)
        b_pr_submit = Permission(parent_id=m_pur.id, name="提交请购审批", code="erp:pr:submit", type="BUTTON", sort_order=3)
        b_po_view = Permission(parent_id=m_pur.id, name="查看采购订单", code="erp:po:view", type="BUTTON", sort_order=4)
        b_po_create = Permission(parent_id=m_pur.id, name="转采购订单与编辑", code="erp:po:create", type="BUTTON", sort_order=5)
        b_po_appr = Permission(parent_id=m_pur.id, name="审批采购订单与价格超限会签", code="erp:po:approve", type="BUTTON", sort_order=6)
        b_price_view = Permission(parent_id=m_pur.id, name="查看供应商报价库", code="erp:price:view", type="BUTTON", sort_order=7)
        b_price_edit = Permission(parent_id=m_pur.id, name="维护供应商报价", code="erp:price:edit", type="BUTTON", sort_order=8)
        b_pur_view = Permission(parent_id=m_pur.id, name="查看采购台账与单据", code="erp:purchase:view", type="BUTTON", sort_order=9)
        b_pur_edit = Permission(parent_id=m_pur.id, name="编辑采购单据与发票", code="erp:purchase:edit", type="BUTTON", sort_order=10)
        b_pur_appr = Permission(parent_id=m_pur.id, name="审批采购请购与采购订单", code="erp:purchase:approve", type="BUTTON", sort_order=11)
        b_pur_qc = Permission(parent_id=m_pur.id, name="采购IQC质检与凭证入库", code="erp:purchase:qc", type="BUTTON", sort_order=12)
        db.add_all([
            b_pr_view, b_pr_create, b_pr_submit, b_po_view, b_po_create, b_po_appr,
            b_price_view, b_price_edit, b_pur_view, b_pur_edit, b_pur_appr, b_pur_qc,
        ])


        # 4.3.2 采购收货与质检处置 (挂在采购与供应链下)
        m_rcpt = Permission(parent_id=dir_scm.id, name="收货质检与处置", code="erp:receipt:menu", type="MENU", path="/erp/receipt", component="ReceiptView", icon="Checked", sort_order=2)
        db.add(m_rcpt)
        db.flush()
        b_rcpt_view = Permission(parent_id=m_rcpt.id, name="查看收货质检单", code="erp:receipt:view", type="BUTTON", sort_order=1)
        b_rcpt_create = Permission(parent_id=m_rcpt.id, name="登记到货通知", code="erp:receipt:create", type="BUTTON", sort_order=2)
        b_rcpt_qc = Permission(parent_id=m_rcpt.id, name="IQC质检与不合格处置", code="erp:receipt:qc", type="BUTTON", sort_order=3)
        db.add_all([b_rcpt_view, b_rcpt_create, b_rcpt_qc])

        # 4.3.3 仓库与库存管理 (挂在采购与供应链下)
        m_stock = Permission(parent_id=dir_scm.id, name="仓库与库存管理", code="erp:stock:menu", type="MENU", path="/erp/stock", component="StockBalanceView", icon="Box", sort_order=3)
        db.add(m_stock)
        db.flush()
        b_stock_view = Permission(parent_id=m_stock.id, name="查看三级库存视图与日快照", code="erp:stock:view", type="BUTTON", sort_order=1)
        b_stock_op = Permission(parent_id=m_stock.id, name="出入库凭证登记与红冲", code="erp:stock:operate", type="BUTTON", sort_order=2)
        b_stock_post = Permission(parent_id=m_stock.id, name="凭证过账与冲销", code="erp:stock:post", type="BUTTON", sort_order=3)
        b_take_view = Permission(parent_id=m_stock.id, name="查看盘点单", code="erp:stocktake:view", type="BUTTON", sort_order=4)
        b_take_create = Permission(parent_id=m_stock.id, name="创建盘点任务", code="erp:stocktake:create", type="BUTTON", sort_order=5)
        b_take_appr = Permission(parent_id=m_stock.id, name="审批盘盈盘亏差异", code="erp:stocktake:approve", type="BUTTON", sort_order=6)
        b_alert_view = Permission(parent_id=m_stock.id, name="查看安全库存预警台账", code="erp:alert:view", type="BUTTON", sort_order=7)
        b_alert_ack = Permission(parent_id=m_stock.id, name="确认与关闭预警", code="erp:alert:ack", type="BUTTON", sort_order=8)
        db.add_all([b_stock_view, b_stock_op, b_stock_post, b_take_view, b_take_create, b_take_appr, b_alert_view, b_alert_ack])

        # 4.3.4 仓库与储位主档 (直达入口)
        m_wh = Permission(parent_id=dir_scm.id, name="仓库与储位主档", code="erp:warehouse:menu", type="MENU", path="/partners?tab=warehouse", component="PartnerView", icon="OfficeBuilding", sort_order=4)
        db.add(m_wh)
        db.flush()

        # 4.3.4 工序外协与机加委外 (挂在采购与供应链下)
        m_sub = Permission(parent_id=dir_scm.id, name="工序外协与委外", code="erp:subcontract:menu", type="MENU", path="/erp/subcontract", component="SubcontractView", icon="Share", sort_order=4)
        db.add(m_sub)
        db.flush()
        b_sub_view = Permission(parent_id=m_sub.id, name="查看委外订单与对账台账", code="erp:subcontract:view", type="BUTTON", sort_order=1)
        b_sub_edit = Permission(parent_id=m_sub.id, name="编辑委外订单与MRP转单", code="erp:subcontract:edit", type="BUTTON", sort_order=2)
        b_sub_appr = Permission(parent_id=m_sub.id, name="审批外协委外订单", code="erp:subcontract:approve", type="BUTTON", sort_order=3)
        b_sub_issue = Permission(parent_id=m_sub.id, name="委外毛坯发出调拨出库", code="erp:subcontract:issue", type="BUTTON", sort_order=4)
        b_sub_insp = Permission(parent_id=m_sub.id, name="外协回厂质检与凭证入库", code="erp:subcontract:inspect", type="BUTTON", sort_order=5)
        db.add_all([b_sub_view, b_sub_edit, b_sub_appr, b_sub_issue, b_sub_insp])

        # 4.3.4 包装发运与交付 (挂在采购与供应链下)
        m_shipping = Permission(parent_id=dir_scm.id, name="包装发运与交付", code="erp:shipping:menu", type="MENU", path="/erp/shipping", component="ShippingView", icon="Van", sort_order=4)
        db.add(m_shipping)
        db.flush()
        b_ship_view = Permission(parent_id=m_shipping.id, name="查看发货单", code="erp:shipping:view", type="BUTTON", sort_order=1)
        b_ship_create = Permission(parent_id=m_shipping.id, name="编制发货单", code="erp:shipping:create", type="BUTTON", sort_order=2)
        b_ship_edit = Permission(parent_id=m_shipping.id, name="编辑发货单", code="erp:shipping:edit", type="BUTTON", sort_order=3)
        b_ship_confirm = Permission(parent_id=m_shipping.id, name="确认发运出库", code="erp:shipping:confirm", type="BUTTON", sort_order=4)
        db.add_all([b_ship_view, b_ship_create, b_ship_edit, b_ship_confirm])

        # 4.3.5 车辆与派车管理 (挂在采购与供应链下)
        m_vehicle = Permission(parent_id=dir_scm.id, name="车辆与派车管理", code="erp:vehicle:menu", type="MENU", path="/erp/vehicles", component="VehicleManagementView", icon="Van", sort_order=5)
        db.add(m_vehicle)
        db.flush()
        b_veh_view = Permission(parent_id=m_vehicle.id, name="查看车辆与用车台账", code="erp:vehicle:view", type="BUTTON", sort_order=1)
        b_veh_apply = Permission(parent_id=m_vehicle.id, name="发起与编辑用车申请", code="erp:vehicle:apply", type="BUTTON", sort_order=2)
        b_veh_approve = Permission(parent_id=m_vehicle.id, name="审批用车与调度派车", code="erp:vehicle:approve", type="BUTTON", sort_order=3)
        b_veh_guard = Permission(parent_id=m_vehicle.id, name="门卫室出厂回厂核签", code="erp:vehicle:guard", type="BUTTON", sort_order=4)
        b_veh_manage = Permission(parent_id=m_vehicle.id, name="维护车辆档案与导入台账", code="erp:vehicle:manage", type="BUTTON", sort_order=5)
        db.add_all([b_veh_view, b_veh_apply, b_veh_approve, b_veh_guard, b_veh_manage])

        # 4.4 成本核算与财务 (二级目录)
        dir_cost = Permission(parent_id=dir_erp.id, name="成本核算与财务", code="erp:cost:dir", type="DIR", icon="Money", sort_order=44)
        db.add(dir_cost)
        db.flush()

        # 4.4.1 制造成本与作业损益 (挂在成本与财务下)
        m_cost = Permission(parent_id=dir_cost.id, name="制造成本与作业损益", code="erp:cost:menu", type="MENU", path="/erp/cost", component="CostView", icon="Money", sort_order=1)
        db.add(m_cost)
        db.flush()
        b_cost_view = Permission(parent_id=m_cost.id, name="查看标准成本/工单归集/差异分析", code="erp:cost:view", type="BUTTON", sort_order=1)
        b_cost_rollup = Permission(parent_id=m_cost.id, name="执行标准成本多级卷积", code="erp:cost:rollup", type="BUTTON", sort_order=2)
        b_cost_close = Permission(parent_id=m_cost.id, name="工单结算与月结流水线", code="erp:cost:close", type="BUTTON", sort_order=3)
        b_pnl_view = Permission(parent_id=m_cost.id, name="查看作业号毛利损益(受控)", code="erp:cost:pnl:view", type="BUTTON", sort_order=4)
        db.add_all([b_cost_view, b_cost_rollup, b_cost_close, b_pnl_view])

        # 5. MES 车间制造与质检 (DIR)
        dir_mes = Permission(name="MES 车间制造与质检", code="mes:dir", type="DIR", icon="TrendCharts", sort_order=50)
        db.add(dir_mes)
        db.flush()

        # 5.1 生产排产工单
        m_wo = Permission(parent_id=dir_mes.id, name="生产排产工单", code="mes:order:menu", type="MENU", path="/work-orders", component="WorkOrderView", icon="List", sort_order=51)
        db.add(m_wo)
        db.flush()
        b_wo_view = Permission(parent_id=m_wo.id, name="查看生产工单", code="mes:order:view", type="BUTTON", sort_order=1)
        b_wo_create = Permission(parent_id=m_wo.id, name="新建生产工单", code="mes:order:create", type="BUTTON", sort_order=2)
        b_wo_del = Permission(parent_id=m_wo.id, name="删除生产工单", code="mes:order:delete", type="BUTTON", sort_order=3)
        db.add_all([b_wo_view, b_wo_create, b_wo_del])

        # 5.2 移动扫码报工
        m_scan = Permission(parent_id=dir_mes.id, name="工位移动扫码报工", code="mes:report:menu", type="MENU", path="/mobile-report", component="MobileReportView", icon="Cellphone", sort_order=52)
        db.add(m_scan)
        db.flush()
        b_report_create = Permission(parent_id=m_scan.id, name="工序报工与工时提交", code="mes:report:create", type="BUTTON", sort_order=1)
        db.add(b_report_create)

        # 5.3 PLC 压力检测与保压测试
        m_test = Permission(parent_id=dir_mes.id, name="PLC 打压曲线与测试", code="mes:pressure:menu", type="MENU", path="/pressure-test", component="PressureTestView", icon="Compass", sort_order=53)
        db.add(m_test)
        db.flush()
        b_test_view = Permission(parent_id=m_test.id, name="查看打压记录与合格证", code="mes:pressure:view", type="BUTTON", sort_order=1)
        b_test_create = Permission(parent_id=m_test.id, name="录入打压数据与采样曲线", code="mes:pressure:create", type="BUTTON", sort_order=2)
        b_test_del = Permission(parent_id=m_test.id, name="删除打压记录", code="mes:pressure:delete", type="BUTTON", sort_order=3)
        db.add_all([b_test_view, b_test_create, b_test_del])

        # 5.4 机械与自动化协同联机调试
        m_comm = Permission(parent_id=dir_mes.id, name="机电协同联机调试", code="mes:commissioning:menu", type="MENU", path="/commissioning", component="CommissioningView", icon="Tools", sort_order=54)
        db.add(m_comm)
        db.flush()
        b_comm_view = Permission(parent_id=m_comm.id, name="查看联机调试单", code="mes:commissioning:view", type="BUTTON", sort_order=1)
        b_comm_create = Permission(parent_id=m_comm.id, name="发起联机调试", code="mes:commissioning:create", type="BUTTON", sort_order=2)
        b_comm_edit = Permission(parent_id=m_comm.id, name="编辑调试参数", code="mes:commissioning:edit", type="BUTTON", sort_order=3)
        b_comm_sign = Permission(parent_id=m_comm.id, name="机电工程师双签", code="mes:commissioning:sign", type="BUTTON", sort_order=4)
        db.add_all([b_comm_view, b_comm_create, b_comm_edit, b_comm_sign])

        # 5.5 车间工作中心与工位建模 (M1)
        m_wc = Permission(parent_id=dir_mes.id, name="工作中心与工位建模", code="mes:work_center:menu", type="MENU", path="/mes/work-centers", component="WorkCenterView", icon="OfficeBuilding", sort_order=55)
        db.add(m_wc)
        db.flush()
        b_wc_view = Permission(parent_id=m_wc.id, name="查看工作中心/工位", code="mes:work_center:view", type="BUTTON", sort_order=1)
        b_wc_create = Permission(parent_id=m_wc.id, name="新建工作中心/工位", code="mes:work_center:create", type="BUTTON", sort_order=2)
        b_wc_edit = Permission(parent_id=m_wc.id, name="修改工作中心/工位", code="mes:work_center:edit", type="BUTTON", sort_order=3)
        b_wc_del = Permission(parent_id=m_wc.id, name="删除工作中心/工位", code="mes:work_center:delete", type="BUTTON", sort_order=4)
        db.add_all([b_wc_view, b_wc_create, b_wc_edit, b_wc_del])

        # 5.6 派工中心与电子流转卡 (M1)
        m_dispatch = Permission(parent_id=dir_mes.id, name="派工中心与流转卡", code="mes:dispatch:menu", type="MENU", path="/mes/dispatch", component="DispatchCenterView", icon="Tickets", sort_order=56)
        db.add(m_dispatch)
        db.flush()
        b_disp_view = Permission(parent_id=m_dispatch.id, name="查看派工池与流转卡", code="mes:dispatch:view", type="BUTTON", sort_order=1)
        b_disp_op = Permission(parent_id=m_dispatch.id, name="齐套派工下达与工序报工", code="mes:dispatch:operate", type="BUTTON", sort_order=2)
        db.add_all([b_disp_view, b_disp_op])

        # 5.7 工位触屏操作终端 (M2)
        m_station = Permission(parent_id=dir_mes.id, name="工位触屏操作终端", code="mes:station:menu", type="MENU", path="/mes/station", component="TouchStationView", icon="Monitor", sort_order=57)
        db.add(m_station)
        db.flush()
        b_station_view = Permission(parent_id=m_station.id, name="查看工位机与EWI作业指导", code="mes:station:view", type="BUTTON", sort_order=1)
        b_station_op = Permission(parent_id=m_station.id, name="工位机扫码与过站打卡", code="mes:station:operate", type="BUTTON", sort_order=2)
        db.add_all([b_station_view, b_station_op])

        # 5.8 现场安灯监控与处置 (M2)
        m_andon = Permission(parent_id=dir_mes.id, name="现场安灯监控与处置", code="mes:andon:menu", type="MENU", path="/mes/andon", component="AndonBoardView", icon="Warning", sort_order=58)
        db.add(m_andon)
        db.flush()
        b_andon_view = Permission(parent_id=m_andon.id, name="查看安灯看板与事件台账", code="mes:andon:view", type="BUTTON", sort_order=1)
        b_andon_add = Permission(parent_id=m_andon.id, name="现场安灯异常呼叫", code="mes:andon:create", type="BUTTON", sort_order=2)
        b_andon_handle = Permission(parent_id=m_andon.id, name="安灯响应/排除消警/闭环", code="mes:andon:handle", type="BUTTON", sort_order=3)
        db.add_all([b_andon_view, b_andon_add, b_andon_handle])

        # 5.8 装配谱系与质量追溯
        m_genealogy = Permission(parent_id=dir_mes.id, name="装配谱系与质量追溯", code="mes:genealogy:menu", type="MENU", path="/mes/genealogy", component="AsBuiltGenealogyView", icon="Share", sort_order=59)
        db.add(m_genealogy)
        db.flush()
        b_gen_view = Permission(parent_id=m_genealogy.id, name="查看装配谱系与全息履历", code="mes:genealogy:view", type="BUTTON", sort_order=1)
        b_gen_assemble = Permission(parent_id=m_genealogy.id, name="整机装配扫码上件", code="mes:genealogy:assemble", type="BUTTON", sort_order=2)
        b_qc_view = Permission(parent_id=m_genealogy.id, name="查看工序质检台账", code="mes:quality:view", type="BUTTON", sort_order=3)
        b_qc_inspect = Permission(parent_id=m_genealogy.id, name="质量门禁签署与判定", code="mes:quality:inspect", type="BUTTON", sort_order=4)
        db.add_all([b_gen_view, b_gen_assemble, b_qc_view, b_qc_inspect])

        # 5.10 车间数字化运营驾驶舱与 OEE 分析 (M4)
        m_cockpit = Permission(parent_id=dir_mes.id, name="车间数字化驾驶舱", code="mes:cockpit:menu", type="MENU", path="/mes/cockpit", component="MesCockpitView", icon="DataAnalysis", sort_order=60)
        db.add(m_cockpit)
        db.flush()
        b_cockpit_view = Permission(parent_id=m_cockpit.id, name="查看车间运营驾驶舱", code="mes:cockpit:view", type="BUTTON", sort_order=1)
        b_analytics_view = Permission(parent_id=m_cockpit.id, name="查看OEE与机台停机帕累托", code="mes:analytics:view", type="BUTTON", sort_order=2)
        db.add_all([b_cockpit_view, b_analytics_view])

        # 5.11 五期 ASM 售后与远程运维 (DIR)
        dir_asm = Permission(name="售后与远程运维", code="asm:dir", type="DIR", icon="Service", sort_order=65)
        db.add(dir_asm)
        db.flush()

        m_asm_dash = Permission(parent_id=dir_asm.id, name="售后与运维驾驶舱", code="asm:dashboard:menu", type="MENU", path="/asm/dashboard", component="AsmDashboardView", icon="DataAnalysis", sort_order=66)
        db.add(m_asm_dash)
        db.flush()
        db.add(Permission(parent_id=m_asm_dash.id, name="查看售后与运维驾驶舱", code="asm:dashboard:view", type="BUTTON", sort_order=1))

        m_asm_sat = Permission(parent_id=dir_asm.id, name="现场安调与终验收", code="asm:install:menu", type="MENU", path="/asm/installations", component="InstallationSatView", icon="Checked", sort_order=67)
        db.add(m_asm_sat)
        db.flush()
        db.add_all([
            Permission(parent_id=m_asm_sat.id, name="查看现场安调验收单", code="asm:install:view", type="BUTTON", sort_order=1),
            Permission(parent_id=m_asm_sat.id, name="建档与编制终验收单", code="asm:install:create", type="BUTTON", sort_order=2),
            Permission(parent_id=m_asm_sat.id, name="核准终验收与锁定质保", code="asm:install:approve", type="BUTTON", sort_order=3),
        ])

        m_asm_ticket = Permission(parent_id=dir_asm.id, name="售后报修工单", code="asm:ticket:menu", type="MENU", path="/asm/tickets", component="ServiceTicketView", icon="Headset", sort_order=68)
        db.add(m_asm_ticket)
        db.flush()
        db.add_all([
            Permission(parent_id=m_asm_ticket.id, name="查看售后工单与出生证明", code="asm:ticket:view", type="BUTTON", sort_order=1),
            Permission(parent_id=m_asm_ticket.id, name="受理与新建售后工单", code="asm:ticket:create", type="BUTTON", sort_order=2),
            Permission(parent_id=m_asm_ticket.id, name="指派售后人员与定责", code="asm:ticket:dispatch", type="BUTTON", sort_order=3),
            Permission(parent_id=m_asm_ticket.id, name="登记轨迹/复测/派车联动", code="asm:ticket:handle", type="BUTTON", sort_order=4),
            Permission(parent_id=m_asm_ticket.id, name="关闭售后工单", code="asm:ticket:close", type="BUTTON", sort_order=5),
        ])

        m_asm_remote = Permission(parent_id=dir_asm.id, name="设备远程监控台", code="asm:remote:menu", type="MENU", path="/asm/remote", component="RemoteOpsConsoleView", icon="Monitor", sort_order=69)
        db.add(m_asm_remote)
        db.flush()
        db.add_all([
            Permission(parent_id=m_asm_remote.id, name="查看设备远程态势与报警", code="asm:remote:view", type="BUTTON", sort_order=1),
            Permission(parent_id=m_asm_remote.id, name="指令安全校验与离线包导入", code="asm:remote:diagnose", type="BUTTON", sort_order=2),
            Permission(parent_id=m_asm_remote.id, name="签发/吊销设备接入密钥", code="asm:remote:secret_manage", type="BUTTON", sort_order=3),
        ])

        db.commit()

        # 6. 为系统各内置业务角色精准授权 (100% 覆盖全部路由权限点)
        admin_roles = db.query(Role).filter((Role.code == "ADMIN") | (Role.code == "SuperADMIN")).all()
        eng_role = db.query(Role).filter(Role.code == "ENGINEER").first()
        op_role = db.query(Role).filter(Role.code == "OPERATOR").first()
        qc_role = db.query(Role).filter(Role.code == "QC").first()
        sales_role = db.query(Role).filter(Role.code == "SALES").first()
        after_sales_role = db.query(Role).filter(Role.code == "AFTER_SALES", Role.is_deleted == False).first()
        if not after_sales_role:
            after_sales_role = Role(
                code="AFTER_SALES",
                name="售后服务工程师",
                category="业务角色",
                data_scope="ALL",
                description="具备ASM现场终验收审批、售后工单处理定责与远程诊断运维全部权限",
                sort_order=8,
            )
            db.add(after_sales_role)
            db.flush()

        all_perms = db.query(Permission).all()

        # 1) 超级管理员：全部权限
        for a_role in admin_roles:
            for p in all_perms:
                db.add(RolePermission(role_id=a_role.id, permission_id=p.id))

        # 2) 研发工程师 (ENGINEER)：工作台 + 全部 PLM + ERP项目/客商/库存查看 + MES联机调试与打压查看 + MES工作中心/流转卡/工位查图/谱系追溯 + 驾驶舱与OEE
        if eng_role:
            for p in all_perms:
                if (
                    (p.code.startswith("plm:") and p.code not in ("plm:doc:delete", "plm:doc:release")) or
                    p.code.startswith("system:form:") or
                    p.code.startswith("workflow:") or
                    p.code.startswith("mes:commissioning:") or
                    p.code in (
                        "dashboard:view",
                        "erp:project:view", "erp:project:menu",
                        "erp:partner:view", "erp:partner:menu",
                        "erp:stock:view",
                        "erp:vehicle:menu", "erp:vehicle:view", "erp:vehicle:apply",
                        "mes:pressure:view", "mes:pressure:menu",
                        "mes:work_center:view", "mes:work_center:menu",
                        "mes:dispatch:view", "mes:dispatch:menu",
                        "mes:station:view", "mes:station:menu",
                        "mes:andon:view", "mes:andon:menu",
                        "mes:genealogy:view", "mes:genealogy:menu",
                        "mes:quality:view",
                        "mes:cockpit:view", "mes:cockpit:menu",
                        "mes:analytics:view",
                        "asm:dashboard:menu", "asm:dashboard:view",
                        "asm:ticket:menu", "asm:ticket:view",
                        "asm:remote:menu", "asm:remote:view", "asm:remote:diagnose",
                        "system:feedback:menu", "system:feedback:view", "system:feedback:submit",
                    )
                ):
                    db.add(RolePermission(role_id=eng_role.id, permission_id=p.id))

        # 3) 车间操作工 (OPERATOR)：工作台 + MES工单/扫码报工/打压录入 + 图文档查看 + 库存查看 + 联调查看 + 派工中心操作 + 工位机与现场安灯 + 谱系装配扫码 + 车间驾驶舱
        if op_role:
            for p in all_perms:
                if p.code in (
                    "dashboard:view",
                    "mes:order:view",
                    "mes:order:menu",
                    "mes:report:create",
                    "mes:report:menu",
                    "mes:pressure:view",
                    "mes:pressure:create",
                    "mes:pressure:menu",
                    "mes:commissioning:view",
                    "mes:commissioning:menu",
                    "mes:work_center:view",
                    "mes:work_center:menu",
                    "mes:dispatch:view",
                    "mes:dispatch:menu",
                    "mes:dispatch:operate",
                    "mes:station:view",
                    "mes:station:operate",
                    "mes:station:menu",
                    "mes:andon:view",
                    "mes:andon:create",
                    "mes:andon:handle",
                    "mes:andon:menu",
                    "mes:genealogy:view",
                    "mes:genealogy:assemble",
                    "mes:genealogy:menu",
                    "mes:cockpit:view",
                    "mes:cockpit:menu",
                    "plm:doc:view",
                    "plm:doc:menu",
                    "plm:doc:borrow",
                    "erp:stock:view",
                    "erp:vehicle:menu",
                    "erp:vehicle:view",
                    "erp:vehicle:apply",
                    "system:feedback:menu",
                    "system:feedback:view",
                    "system:feedback:submit",
                ):
                    db.add(RolePermission(role_id=op_role.id, permission_id=p.id))

        # 4) 质检员 (QC)：工作台 + MES打压特检全权 + 图文档/物料/ECN查看 + MES工单查看 + 库存查看 + 发货放行确认与联调双签查看 + 质量门禁与谱系追溯 + 驾驶舱与OEE
        if qc_role:
            for p in all_perms:
                if (
                    p.code.startswith("mes:pressure") or
                    p.code.startswith("mes:commissioning:") or
                    p.code in (
                        "dashboard:view",
                        "plm:item:view", "plm:item:menu",
                        "plm:doc:view", "plm:doc:menu", "plm:doc:borrow",
                        "plm:ecn:view", "plm:ecn:menu",
                        "plm:routing:view", "plm:routing:menu",
                        "mes:order:view", "mes:order:menu",
                        "mes:dispatch:view", "mes:dispatch:menu",
                        "mes:station:view", "mes:station:menu",
                        "mes:andon:view", "mes:andon:create", "mes:andon:handle", "mes:andon:menu",
                        "mes:genealogy:view", "mes:genealogy:menu",
                        "mes:quality:view", "mes:quality:inspect",
                        "mes:cockpit:view", "mes:cockpit:menu",
                        "mes:analytics:view",
                        "erp:stock:view",
                        "erp:shipping:view", "erp:shipping:confirm",
                        "erp:vehicle:menu", "erp:vehicle:view", "erp:vehicle:apply",
                        "erp:purchase:view", "erp:purchase:qc",
                        "erp:subcontract:view", "erp:subcontract:inspect",
                        "asm:install:menu", "asm:install:view",
                        "asm:ticket:menu", "asm:ticket:view",
                        "system:feedback:menu", "system:feedback:view", "system:feedback:submit",
                    )
                ):
                    db.add(RolePermission(role_id=qc_role.id, permission_id=p.id))

        # 5) 生产计划与销售主管 (SALES)：工作台 + 全部 ERP + MES全模块全权 + PLM物料/BOM/图文档/ECN/工艺查看
        if sales_role:
            for p in all_perms:
                if (
                    p.code.startswith("erp:") or
                    p.code.startswith("mes:") or
                    p.code in (
                        "dashboard:view",
                        "plm:item:view", "plm:item:menu",
                        "plm:bom:view", "plm:bom:menu",
                        "plm:doc:view", "plm:doc:menu", "plm:doc:borrow",
                        "plm:ecn:view", "plm:ecn:menu",
                        "plm:routing:view", "plm:routing:menu",
                        "asm:dashboard:menu", "asm:dashboard:view",
                        "asm:install:menu", "asm:install:view",
                        "asm:ticket:menu", "asm:ticket:view", "asm:ticket:create",
                        "system:feedback:menu", "system:feedback:view", "system:feedback:submit",
                    )
                ):
                    db.add(RolePermission(role_id=sales_role.id, permission_id=p.id))

        # 6) PDM 图文档管理员 (PDM_DOC_ADMIN)：只开 PDM —— 工作台 + 图文档全权（除删除）+ 物料查看（图物关联核对）
        pdm_admin_role = db.query(Role).filter(Role.code == "PDM_DOC_ADMIN").first()
        if pdm_admin_role:
            for p in all_perms:
                if p.code in (
                    "dashboard:view",
                    "plm:doc:menu", "plm:doc:view", "plm:doc:create", "plm:doc:edit",
                    "plm:doc:distribute", "plm:doc:borrow",
                    "plm:doc:approve", "plm:doc:revise", "plm:doc:release",
                    "plm:item:menu", "plm:item:view",
                    "system:feedback:menu", "system:feedback:view", "system:feedback:submit",
                ):
                    db.add(RolePermission(role_id=pdm_admin_role.id, permission_id=p.id))

        # 7) PDM 图文档查阅者 (PDM_DOC_READER)：只开 PDM —— 工作台 + 图文档查看 + 借阅
        pdm_reader_role = db.query(Role).filter(Role.code == "PDM_DOC_READER").first()
        if pdm_reader_role:
            for p in all_perms:
                if p.code in (
                    "dashboard:view",
                    "plm:doc:menu", "plm:doc:view", "plm:doc:borrow",
                    "system:feedback:menu", "system:feedback:view", "system:feedback:submit",
                ):
                    db.add(RolePermission(role_id=pdm_reader_role.id, permission_id=p.id))

        # 8) 售后服务工程师 (AFTER_SALES)：工作台 + 全部 ASM + 出厂机台/BOM/物料/图文档/打压查看 + 派车申请
        if after_sales_role:
            for p in all_perms:
                if (
                    p.code.startswith("asm:") or
                    p.code in (
                        "dashboard:view",
                        "plm:equip:menu", "plm:bom:view", "plm:item:view", "plm:doc:view",
                        "mes:pressure:view",
                        "erp:vehicle:menu", "erp:vehicle:view", "erp:vehicle:apply",
                        "system:feedback:menu", "system:feedback:view", "system:feedback:submit",
                    )
                ):
                    db.add(RolePermission(role_id=after_sales_role.id, permission_id=p.id))

        db.commit()
        print("系统标准权限点树与四大业务角色精确授权全部完成！")

    @staticmethod
    def seed_mes_m4_permissions(db: Session):
        """增量播种 M4 车间数字化驾驶舱与 OEE 稼动率分析权限点并分配给角色"""
        dir_mes = db.query(Permission).filter(Permission.code == "mes:dir").first()
        if not dir_mes:
            return

        m_cockpit = db.query(Permission).filter(Permission.code == "mes:cockpit:menu").first()
        if not m_cockpit:
            m_cockpit = Permission(
                parent_id=dir_mes.id,
                name="车间数字化驾驶舱",
                code="mes:cockpit:menu",
                type="MENU",
                path="/mes/cockpit",
                component="MesCockpitView",
                icon="DataAnalysis",
                sort_order=60
            )
            db.add(m_cockpit)
            db.flush()

        b_cockpit_view = db.query(Permission).filter(Permission.code == "mes:cockpit:view").first()
        if not b_cockpit_view:
            b_cockpit_view = Permission(
                parent_id=m_cockpit.id,
                name="查看车间运营驾驶舱",
                code="mes:cockpit:view",
                type="BUTTON",
                sort_order=1
            )
            db.add(b_cockpit_view)

        b_analytics_view = db.query(Permission).filter(Permission.code == "mes:analytics:view").first()
        if not b_analytics_view:
            b_analytics_view = Permission(
                parent_id=m_cockpit.id,
                name="查看OEE与机台停机帕累托",
                code="mes:analytics:view",
                type="BUTTON",
                sort_order=2
            )
            db.add(b_analytics_view)

        db.flush()

        # 分配角色权限
        roles_to_grant = {
            "ADMIN": [m_cockpit.id, b_cockpit_view.id, b_analytics_view.id],
            "SuperADMIN": [m_cockpit.id, b_cockpit_view.id, b_analytics_view.id],
            "ENGINEER": [m_cockpit.id, b_cockpit_view.id, b_analytics_view.id],
            "QC": [m_cockpit.id, b_cockpit_view.id, b_analytics_view.id],
            "SALES": [m_cockpit.id, b_cockpit_view.id, b_analytics_view.id],
            "OPERATOR": [m_cockpit.id, b_cockpit_view.id],
        }

        for r_code, p_ids in roles_to_grant.items():
            role = db.query(Role).filter(Role.code == r_code).first()
            if role:
                for pid in p_ids:
                    has_rp = db.query(RolePermission).filter(
                        RolePermission.role_id == role.id,
                        RolePermission.permission_id == pid
                    ).first()
                    if not has_rp:
                        db.add(RolePermission(role_id=role.id, permission_id=pid))

        db.commit()
        print("MES M4 数字化运营驾驶舱与 OEE 分析权限增量播种完成！")

permission_service = PermissionService()

