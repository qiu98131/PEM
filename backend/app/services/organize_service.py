from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.organize import Organize, Position, Role, UserRole
from app.models.user import User
from app.schemas.organize import OrganizeCreate, OrganizeUpdate, PositionCreate, PositionUpdate, RoleCreate, RoleUpdate
from app.schemas.user import UserCreate, UserUpdate


class OrganizeService:
    # ================= 组织管理 =================
    @staticmethod
    def get_organize_tree(db: Session, include_disabled: bool = True) -> List[Dict[str, Any]]:
        """获取组织架构完整嵌套树，并统计直属用户数"""
        query = db.query(Organize).filter(Organize.is_deleted == False)
        if not include_disabled:
            query = query.filter(Organize.status == 1)
        orgs = query.order_by(Organize.sort_order.asc(), Organize.id.asc()).all()

        # 统计每个组织下的用户数
        user_counts = db.query(User.organize_id, func.count(User.id)).filter(
            User.is_deleted == False
        ).group_by(User.organize_id).all()
        count_map = {item[0]: item[1] for item in user_counts if item[0] is not None}

        # 转换为节点字典
        node_map: Dict[int, Dict[str, Any]] = {}
        for org in orgs:
            node_map[org.id] = {
                "id": org.id,
                "name": org.name,
                "code": org.code,
                "parent_id": org.parent_id,
                "category": org.category,
                "manager_name": org.manager_name,
                "manager_id": org.manager_id,
                "sort_order": org.sort_order,
                "dingtalk_dept_id": org.dingtalk_dept_id,
                "dingtalk_parent_id": org.dingtalk_parent_id,
                "status": org.status,
                "notes": org.notes,
                "created_at": org.created_at,
                "updated_at": org.updated_at,
                "user_count": count_map.get(org.id, 0),
                "children": []
            }

        tree: List[Dict[str, Any]] = []
        for org_id, node in node_map.items():
            pid = node["parent_id"]
            if pid and pid in node_map:
                node_map[pid]["children"].append(node)
            else:
                tree.append(node)

        return tree

    @staticmethod
    def get_organizes_flat(db: Session) -> List[Organize]:
        """获取组织平铺列表"""
        return db.query(Organize).filter(Organize.is_deleted == False).order_by(Organize.sort_order.asc()).all()

    @staticmethod
    def create_organize(db: Session, data: OrganizeCreate) -> Organize:
        """新增组织节点"""
        # 校验 code 唯一性
        exist = db.query(Organize).filter(Organize.code == data.code, Organize.is_deleted == False).first()
        if exist:
            raise ValueError(f"组织编码 [{data.code}] 已存在")

        org = Organize(**data.model_dump())
        db.add(org)
        db.commit()
        db.refresh(org)
        return org

    @staticmethod
    def update_organize(db: Session, org_id: int, data: OrganizeUpdate) -> Organize:
        """更新组织信息"""
        org = db.query(Organize).filter(Organize.id == org_id, Organize.is_deleted == False).first()
        if not org:
            raise ValueError("指定的组织不存在")

        update_data = data.model_dump(exclude_unset=True)
        if "code" in update_data and update_data["code"] != org.code:
            exist = db.query(Organize).filter(
                Organize.code == update_data["code"],
                Organize.id != org_id,
                Organize.is_deleted == False
            ).first()
            if exist:
                raise ValueError(f"组织编码 [{update_data['code']}] 已被占用")

        for k, v in update_data.items():
            setattr(org, k, v)

        db.commit()
        db.refresh(org)
        return org

    @staticmethod
    def delete_organize(db: Session, org_id: int) -> bool:
        """删除组织（包含子节点和用户检查）"""
        org = db.query(Organize).filter(Organize.id == org_id, Organize.is_deleted == False).first()
        if not org:
            raise ValueError("指定的组织不存在")

        # 检查是否有子组织
        has_children = db.query(Organize).filter(Organize.parent_id == org_id, Organize.is_deleted == False).count() > 0
        if has_children:
            raise ValueError("该组织下存在下级部门，请先迁移或删除下级部门")

        # 检查是否有在职用户
        has_users = db.query(User).filter(User.organize_id == org_id, User.is_deleted == False).count() > 0
        if has_users:
            raise ValueError("该组织下存在归属员工，请先将员工移至其他部门后再删除")

        org.is_deleted = True
        db.commit()
        return True

    # ================= 岗位管理 =================
    @staticmethod
    def get_positions(db: Session, organize_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """获取岗位列表"""
        query = db.query(Position).filter(Position.is_deleted == False)
        if organize_id:
            query = query.filter(Position.organize_id == organize_id)
        positions = query.order_by(Position.sort_order.asc(), Position.id.asc()).all()

        user_counts = db.query(User.position_id, func.count(User.id)).filter(
            User.is_deleted == False
        ).group_by(User.position_id).all()
        count_map = {item[0]: item[1] for item in user_counts if item[0] is not None}

        result = []
        for pos in positions:
            result.append({
                "id": pos.id,
                "name": pos.name,
                "code": pos.code,
                "organize_id": pos.organize_id,
                "organize_name": pos.organize.name if pos.organize else None,
                "category": pos.category,
                "sort_order": pos.sort_order,
                "status": pos.status,
                "notes": pos.notes,
                "user_count": count_map.get(pos.id, 0),
                "created_at": pos.created_at
            })
        return result

    @staticmethod
    def create_position(db: Session, data: PositionCreate) -> Position:
        exist = db.query(Position).filter(Position.code == data.code, Position.is_deleted == False).first()
        if exist:
            raise ValueError(f"岗位编码 [{data.code}] 已存在")
        pos = Position(**data.model_dump())
        db.add(pos)
        db.commit()
        db.refresh(pos)
        return pos

    @staticmethod
    def update_position(db: Session, pos_id: int, data: PositionUpdate) -> Position:
        pos = db.query(Position).filter(Position.id == pos_id, Position.is_deleted == False).first()
        if not pos:
            raise ValueError("岗位不存在")
        update_data = data.model_dump(exclude_unset=True)
        if "code" in update_data and update_data["code"] != pos.code:
            exist = db.query(Position).filter(
                Position.code == update_data["code"],
                Position.id != pos_id,
                Position.is_deleted == False
            ).first()
            if exist:
                raise ValueError(f"岗位编码 [{update_data['code']}] 已被占用")
        for k, v in update_data.items():
            setattr(pos, k, v)
        db.commit()
        db.refresh(pos)
        return pos

    @staticmethod
    def delete_position(db: Session, pos_id: int) -> bool:
        pos = db.query(Position).filter(Position.id == pos_id, Position.is_deleted == False).first()
        if not pos:
            raise ValueError("岗位不存在")
        has_users = db.query(User).filter(User.position_id == pos_id, User.is_deleted == False).count() > 0
        if has_users:
            raise ValueError("该岗位下有员工正在任职，无法直接删除")
        pos.is_deleted = True
        db.commit()
        return True

    # ================= 角色管理 =================
    @staticmethod
    def get_roles(db: Session) -> List[Dict[str, Any]]:
        """获取角色列表（仅统计在职有效成员数）"""
        roles = db.query(Role).filter(Role.is_deleted == False).order_by(Role.sort_order.asc(), Role.id.asc()).all()
        user_counts = db.query(
            UserRole.role_id, func.count(UserRole.user_id)
        ).join(
            User, UserRole.user_id == User.id
        ).filter(
            User.is_deleted == False
        ).group_by(UserRole.role_id).all()
        count_map = {item[0]: item[1] for item in user_counts if item[0] is not None}

        result = []
        for r in roles:
            result.append({
                "id": r.id,
                "name": r.name,
                "code": r.code,
                "category": r.category or "全局角色",
                "data_scope": r.data_scope or "ALL",
                "description": r.description,
                "sort_order": r.sort_order,
                "status": r.status,
                "user_count": count_map.get(r.id, 0),
                "created_at": r.created_at
            })
        return result

    @staticmethod
    def create_role(db: Session, data: RoleCreate) -> Role:
        exist = db.query(Role).filter(Role.code == data.code, Role.is_deleted == False).first()
        if exist:
            raise ValueError(f"角色编码 [{data.code}] 已存在")
        role = Role(**data.model_dump())
        db.add(role)
        db.commit()
        db.refresh(role)
        return role

    @staticmethod
    def update_role(db: Session, role_id: int, data: RoleUpdate) -> Role:
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("角色不存在")
        update_data = data.model_dump(exclude_unset=True)
        if "code" in update_data and update_data["code"] != role.code:
            exist = db.query(Role).filter(
                Role.code == update_data["code"],
                Role.id != role_id,
                Role.is_deleted == False
            ).first()
            if exist:
                raise ValueError(f"角色编码 [{update_data['code']}] 已被占用")
        for k, v in update_data.items():
            setattr(role, k, v)
        db.commit()
        db.refresh(role)
        return role

    @staticmethod
    def delete_role(db: Session, role_id: int) -> bool:
        role = db.query(Role).filter(Role.id == role_id, Role.is_deleted == False).first()
        if not role:
            raise ValueError("角色不存在")
        role.is_deleted = True
        db.commit()
        return True

    # ================= 用户管理 =================
    @staticmethod
    def get_users_page(
        db: Session,
        page: int = 1,
        size: int = 20,
        organize_id: Optional[int] = None,
        position_id: Optional[int] = None,
        role_id: Optional[int] = None,
        role_code: Optional[str] = None,
        keyword: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
        """分页多维查询用户列表（支持多角色多维度联查）"""
        query = db.query(User).filter(User.is_deleted == False)

        if organize_id:
            # 完整递归查找该组织及其所有各级子孙组织的 ID
            all_orgs = db.query(Organize.id, Organize.parent_id).filter(Organize.is_deleted == False).all()
            parent_child_map: Dict[int, List[int]] = {}
            for oid, pid in all_orgs:
                if pid is not None:
                    parent_child_map.setdefault(pid, []).append(oid)

            all_org_ids = [organize_id]
            queue = [organize_id]
            while queue:
                curr = queue.pop(0)
                children = parent_child_map.get(curr, [])
                for cid in children:
                    if cid not in all_org_ids:
                        all_org_ids.append(cid)
                        queue.append(cid)
            query = query.filter(User.organize_id.in_(all_org_ids))

        if position_id:
            query = query.filter(User.position_id == position_id)

        if role_id:
            user_ids_with_role = db.query(UserRole.user_id).filter(
                UserRole.role_id == role_id
            ).scalar_subquery()
            query = query.filter(User.id.in_(user_ids_with_role))

        if role_code:
            # 支持通过角色编码 (如 ADMIN, SuperADMIN)、角色名称 (如 超级管理员, 研发工程师) 或 User.role 进行匹配
            user_ids_with_role = db.query(UserRole.user_id).join(
                Role, UserRole.role_id == Role.id
            ).filter(
                (Role.code == role_code) |
                (Role.name == role_code) |
                (Role.code.ilike(f"%{role_code}%")) |
                (Role.name.ilike(f"%{role_code}%")),
                Role.is_deleted == False
            ).scalar_subquery()

            query = query.filter(
                (User.id.in_(user_ids_with_role)) |
                (User.role == role_code) |
                (User.role.ilike(f"%{role_code}%"))
            )

        if is_active is not None:
            query = query.filter(User.is_active == is_active)

        if keyword:
            kw = f"%{keyword.strip()}%"
            # 同时也支持搜索匹配角色名称
            user_ids_matching_role = db.query(UserRole.user_id).join(
                Role, UserRole.role_id == Role.id
            ).filter(
                (Role.name.ilike(kw)) | (Role.code.ilike(kw)),
                Role.is_deleted == False
            ).scalar_subquery()

            query = query.filter(
                (User.name.ilike(kw)) |
                (User.username.ilike(kw)) |
                (User.mobile.ilike(kw)) |
                (User.dingtalk_userid.ilike(kw)) |
                (User.role.ilike(kw)) |
                (User.id.in_(user_ids_matching_role))
            )

        total = query.count()
        users = query.order_by(User.id.asc()).offset((page - 1) * size).limit(size).all()

        items = []
        for u in users:
            role_names = list(dict.fromkeys([ur.role.name for ur in u.user_roles if ur.role and not ur.role.is_deleted]))
            role_ids = list(dict.fromkeys([ur.role_id for ur in u.user_roles if ur.role and not ur.role.is_deleted]))
            if not role_names and u.role:
                # 尝试从系统角色表中查出对应的角色中文名
                r_obj = db.query(Role).filter(Role.code == u.role, Role.is_deleted == False).first()
                role_names = [r_obj.name if r_obj else u.role]

            items.append({
                "id": u.id,
                "username": u.username,
                "name": u.name,
                "organize_id": u.organize_id,
                "organize_name": u.organize.name if u.organize else (u.department or "未分配部门"),
                "position_id": u.position_id,
                "position_name": u.position.name if u.position else "-",
                "dingtalk_userid": u.dingtalk_userid,
                "dingtalk_unionid": u.dingtalk_unionid,
                "avatar": u.avatar,
                "mobile": u.mobile,
                "email": u.email,
                "gender": u.gender,
                "department": u.department,
                "role": u.role,
                "role_names": role_names,
                "role_ids": role_ids,
                "is_active": u.is_active,
                "notes": u.notes,
                "created_at": u.created_at
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def create_user(db: Session, data: UserCreate) -> User:
        """新增员工"""
        exist = db.query(User).filter(User.username == data.username, User.is_deleted == False).first()
        if exist:
            raise ValueError(f"工号/登录账号 [{data.username}] 已存在")

        user_dict = data.model_dump(exclude={"password", "role_ids"})
        if data.password:
            user_dict["hashed_password"] = get_password_hash(data.password)
        else:
            user_dict["hashed_password"] = get_password_hash("123456") # 默认初始密码

        user = User(**user_dict)
        db.add(user)
        db.flush()

        # 分配角色并同步 user.role 字段
        if data.role_ids:
            for rid in data.role_ids:
                db.add(UserRole(user_id=user.id, role_id=rid))
            first_role = db.query(Role).filter(Role.id == data.role_ids[0]).first()
            if first_role:
                user.role = first_role.code

        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
        """更新员工"""
        user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
        if not user:
            raise ValueError("员工不存在")

        update_data = data.model_dump(exclude_unset=True, exclude={"password", "role_ids"})
        for k, v in update_data.items():
            setattr(user, k, v)

        if data.password and data.password.strip():
            user.hashed_password = get_password_hash(data.password.strip())

        if data.role_ids is not None:
            # 重新关联角色
            db.query(UserRole).filter(UserRole.user_id == user_id).delete()
            for rid in data.role_ids:
                db.add(UserRole(user_id=user.id, role_id=rid))
            if data.role_ids:
                first_role = db.query(Role).filter(Role.id == data.role_ids[0]).first()
                if first_role:
                    user.role = first_role.code

        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def delete_user(db: Session, user_id: int) -> bool:
        """软删除员工"""
        user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
        if not user:
            raise ValueError("员工不存在")
        user.is_deleted = True
        user.is_active = False
        db.commit()
        return True

    @staticmethod
    def reset_password(db: Session, user_id: int, new_password: str = "123456") -> bool:
        user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
        if not user:
            raise ValueError("员工不存在")
        user.hashed_password = get_password_hash(new_password)
        db.commit()
        return True

organize_service = OrganizeService()
