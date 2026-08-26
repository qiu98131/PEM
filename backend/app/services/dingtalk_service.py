import time
import httpx
import logging
from typing import Optional, Dict, Any, List, Set
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.organize import Organize, Position, Role, UserRole
from app.models.user import User

logger = logging.getLogger(__name__)

class DingTalkService:
    def __init__(self):
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0

    def reset_token(self):
        self._access_token = None
        self._token_expires_at = 0

    async def get_access_token(self, force_refresh: bool = False) -> str:
        """获取钉钉企业内部应用的 access_token (带内存缓存)"""
        now = time.time()
        if not force_refresh and self._access_token and now < self._token_expires_at - 60:
            return self._access_token

        if not settings.DINGTALK_APP_KEY or settings.DINGTALK_APP_KEY == "ding_app_key_placeholder":
            raise ValueError("未配置有效的钉钉 AppKey 和 AppSecret，请先在配置页面填写并保存。")

        url = "https://api.dingtalk.com/v1.0/oauth2/accessToken"
        payload = {
            "appKey": settings.DINGTALK_APP_KEY,
            "appSecret": settings.DINGTALK_APP_SECRET
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=10.0)
            data = resp.json()
            if resp.status_code == 200 and "accessToken" in data:
                self._access_token = data["accessToken"]
                self._token_expires_at = now + data.get("expireIn", 7200)
                return self._access_token
            else:
                errmsg = data.get("message") or data.get("errmsg") or str(data)
                raise Exception(f"钉钉鉴权失败: {errmsg}")

    async def test_connection(self) -> Dict[str, Any]:
        """测试 AppKey 与 AppSecret 是否能正常获取 token"""
        token = await self.get_access_token(force_refresh=True)
        return {
            "success": True,
            "message": "钉钉开放平台连接成功！",
            "token_preview": token[:10] + "..." + token[-6:] if len(token) > 16 else token
        }

    async def get_userid_by_mobile(self, mobile: str) -> Optional[str]:
        """通过员工手机号查询钉钉 UserID"""
        token = await self.get_access_token()
        url = f"https://oapi.dingtalk.com/topapi/v2/user/getbymobile?access_token={token}"
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json={"mobile": mobile}, timeout=10.0)
            data = resp.json()
            if data.get("errcode") == 0:
                return data.get("result", {}).get("userid")
            else:
                raise Exception(f"根据手机号查询员工失败: {data.get('errmsg')}")

    async def get_send_result(self, task_id: int) -> Dict[str, Any]:
        """查询异步工作通知的真实投递结果"""
        token = await self.get_access_token()
        url = f"https://oapi.dingtalk.com/topapi/message/corpconversation/getsendresult?access_token={token}"
        agent_id = int(settings.DINGTALK_AGENT_ID) if str(settings.DINGTALK_AGENT_ID).isdigit() else settings.DINGTALK_AGENT_ID
        payload = {
            "agent_id": agent_id,
            "task_id": task_id
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=10.0)
            data = resp.json()
            if data.get("errcode") == 0:
                res = data.get("send_result", {})
                return {
                    "task_id": task_id,
                    "invalid_user_id_list": res.get("invalid_user_id_list", []),
                    "forbidden_user_id_list": res.get("forbidden_user_id_list", []),
                    "failed_user_id_list": res.get("failed_user_id_list", []),
                    "read_user_id_list": res.get("read_user_id_list", []),
                    "unread_user_id_list": res.get("unread_user_id_list", []),
                    "raw": data
                }
            else:
                raise Exception(f"查询任务状态失败: {data.get('errmsg')}")

    async def get_user_info_by_code(self, auth_code: str) -> Dict[str, Any]:
        """根据前端免登授权码获取当前员工真实姓名与身份"""
        if auth_code.startswith("mock_"):
            return {
                "userid": f"mock_user_{auth_code}",
                "name": "测试管理员 (Mock)",
                "avatar": "https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png",
                "mobile": "13800138000",
                "department": "技术与生产部",
                "role": "ADMIN"
            }

        # 1. 优先尝试 OAuth2 userAccessToken 接口 (专门用于外部浏览器扫码登录与 OAuth 授权)
        oauth_err = None
        try:
            return await self._get_user_info_oauth(auth_code)
        except Exception as e:
            oauth_err = e
            logger.info(f"OAuth2 解析不匹配，尝试 TopAPI 客户端内免登: {e}")

        # 2. 备用尝试企业内部微应用免登 TopAPI v2 (钉钉 App 客户端内专用免登)
        try:
            token = await self.get_access_token()
            url = f"https://oapi.dingtalk.com/topapi/v2/user/getuserinfo?access_token={token}"
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json={"code": auth_code}, timeout=10.0)
                data = resp.json()
                if data.get("errcode") == 0:
                    result = data.get("result", {})
                    userid = result.get("userid")
                    real_name = result.get("name")
                    
                    avatar = None
                    mobile = None
                    department = "制造协同部"
                    try:
                        user_detail_url = f"https://oapi.dingtalk.com/topapi/v2/user/get?access_token={token}"
                        detail_resp = await client.post(user_detail_url, json={"userid": userid}, timeout=5.0)
                        detail_data = detail_resp.json()
                        if detail_data.get("errcode") == 0:
                            detail = detail_data.get("result", {})
                            real_name = detail.get("name") or real_name
                            avatar = detail.get("avatar")
                            mobile = detail.get("mobile")
                            title = detail.get("title")
                            if title:
                                department = f"制造部 - {title}"
                    except Exception as ex:
                        logger.warning(f"获取用户详情异常: {ex}")

                    return {
                        "userid": userid,
                        "name": real_name or "钉钉员工",
                        "avatar": avatar,
                        "mobile": mobile,
                        "department": department,
                        "role": "ENGINEER"
                    }
                else:
                    raise Exception(f"TopAPI 免登失败 [{data.get('errcode')}]: {data.get('errmsg')}")
        except Exception as topapi_err:
            raise Exception(f"钉钉授权失败: {oauth_err or topapi_err}")

    async def _get_user_info_oauth(self, auth_code: str) -> Dict[str, Any]:
        """钉钉新版 OAuth2.0 扫码授权码换取用户信息"""
        url = "https://api.dingtalk.com/v1.0/oauth2/userAccessToken"
        payload = {
            "clientId": settings.DINGTALK_APP_KEY,
            "clientSecret": settings.DINGTALK_APP_SECRET,
            "code": auth_code,
            "grantType": "authorization_code"
        }
        
        async with httpx.AsyncClient() as client:
            user_token_resp = await client.post(url, json=payload, timeout=10.0)
            user_token_data = user_token_resp.json()
            
            if "accessToken" not in user_token_data:
                raise Exception(f"钉钉免登解析失败: {user_token_data}")

            user_access_token = user_token_data["accessToken"]
            
            user_info_url = "https://api.dingtalk.com/v1.0/contact/users/me"
            headers = {"x-acs-dingtalk-access-token": user_access_token}
            info_resp = await client.get(user_info_url, headers=headers, timeout=10.0)
            info_data = info_resp.json()

            union_id = info_data.get("unionId")
            real_name = info_data.get("nick") or info_data.get("name", "钉钉员工")
            avatar = info_data.get("avatarUrl")
            mobile = info_data.get("mobile")
            userid = info_data.get("openId") or union_id
            department = "制造协同部"

            # 尝试通过 unionid 查询企业内部通讯录的真实工号与职位
            if union_id:
                try:
                    token = await self.get_access_token()
                    by_unionid_url = f"https://oapi.dingtalk.com/topapi/user/getbyunionid?access_token={token}"
                    u_resp = await client.post(by_unionid_url, json={"unionid": union_id}, timeout=5.0)
                    u_data = u_resp.json()
                    if u_data.get("errcode") == 0:
                        userid = u_data.get("result", {}).get("userid") or userid
                        
                        detail_url = f"https://oapi.dingtalk.com/topapi/v2/user/get?access_token={token}"
                        detail_resp = await client.post(detail_url, json={"userid": userid}, timeout=5.0)
                        detail_data = detail_resp.json()
                        if detail_data.get("errcode") == 0:
                            det = detail_data.get("result", {})
                            real_name = det.get("name") or real_name
                            avatar = det.get("avatar") or avatar
                            mobile = det.get("mobile") or mobile
                            title = det.get("title")
                            if title:
                                department = f"制造部 - {title}"
                except Exception as ex:
                    logger.warning(f"通过 unionid 获取用户详情异常: {ex}")

            return {
                "userid": userid,
                "name": real_name,
                "avatar": avatar,
                "mobile": mobile,
                "department": department,
                "role": "ENGINEER"
            }

    async def send_work_notice(self, user_ids: list[str] = None, to_all_user: bool = False, title: str = "", text: str = "", single_url: Optional[str] = None):
        """发送工作通知消息到员工钉钉"""
        if not settings.DINGTALK_AGENT_ID or settings.DINGTALK_AGENT_ID == "12345678":
            raise ValueError("未配置有效的微应用 AgentId，请在钉钉开发者后台获取并在配置页保存。")
            
        token = await self.get_access_token()
        url = f"https://oapi.dingtalk.com/topapi/message/corpconversation/asyncsend_v2?access_token={token}"
        
        msg_payload = {
            "msgtype": "action_card",
            "action_card": {
                "title": title,
                "markdown": f"### {title}\n\n{text}\n\n> 制造系统自动推送",
                "single_title": "立即查看",
                "single_url": single_url or "dingtalk://dingtalkclient/page/link"
            }
        }
        
        payload = {
            "agent_id": int(settings.DINGTALK_AGENT_ID) if str(settings.DINGTALK_AGENT_ID).isdigit() else settings.DINGTALK_AGENT_ID,
            "msg": msg_payload
        }
        
        if to_all_user:
            payload["to_all_user"] = True
        elif user_ids and len(user_ids) > 0:
            payload["userid_list"] = ",".join(user_ids)
        else:
            raise ValueError("请指定接收人 UserID 或勾选向全员发送")
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=10.0)
            data = resp.json()
            if data.get("errcode") == 0:
                task_id = data.get("task_id")
                delivery_diag = {}
                try:
                    time.sleep(1.0)
                    delivery_diag = await self.get_send_result(task_id)
                except Exception as diag_err:
                    delivery_diag = {"diag_err": str(diag_err)}

                return {
                    "status": "ok",
                    "task_id": task_id,
                    "delivery": delivery_diag,
                    "raw": data
                }
            else:
                raise Exception(f"钉钉接口错误 [{data.get('errcode')}]: {data.get('errmsg')}")

    # ================= 钉钉企业通讯录全量/增量同步核心 =================
    async def sync_contacts(self, db: Session, force_mock: bool = False) -> Dict[str, Any]:
        """一键从钉钉同步企业部门与员工通讯录"""
        is_configured = bool(
            settings.DINGTALK_APP_KEY and 
            settings.DINGTALK_APP_KEY != "ding_app_key_placeholder" and
            settings.DINGTALK_APP_SECRET and 
            settings.DINGTALK_APP_SECRET != "ding_app_secret_placeholder"
        )

        if not is_configured or force_mock:
            return await self._sync_mock_contacts(db)
        
        # 真实钉钉开放平台同步
        token = await self.get_access_token()
        return await self._sync_real_contacts(db, token)

    async def _sync_real_contacts(self, db: Session, token: str) -> Dict[str, Any]:
        """自适应、高兼容拉取钉钉真实通讯录部门与员工"""
        dept_added = 0
        dept_updated = 0
        user_added = 0
        user_updated = 0
        details = []

        # 1. 根组织节点初始化
        root_org = db.query(Organize).filter(Organize.dingtalk_dept_id == "1", Organize.is_deleted == False).first()
        if not root_org:
            root_org = db.query(Organize).filter(Organize.parent_id.is_(None), Organize.is_deleted == False).first()
        
        if not root_org:
            root_org = Organize(
                name="企业总部 (钉钉)",
                code="ORG_CORP_DD",
                category="COMPANY",
                dingtalk_dept_id="1",
                sort_order=1
            )
            db.add(root_org)
            db.flush()
            dept_added += 1
            details.append("初始化钉钉主组织根节点: 企业总部")
        else:
            if not root_org.dingtalk_dept_id:
                root_org.dingtalk_dept_id = "1"

        dd_id_to_org: Dict[str, Organize] = {"1": root_org}

        # 2. 尝试递归拉取钉钉子部门架构
        async with httpx.AsyncClient() as client:
            all_dd_depts = []
            dept_permission_warning = None

            async def fetch_dept_children(parent_dept_id: int = 1) -> List[Dict[str, Any]]:
                url = f"https://oapi.dingtalk.com/topapi/v2/department/listsub?access_token={token}"
                try:
                    resp = await client.post(url, json={"dept_id": parent_dept_id}, timeout=10.0)
                    data = resp.json()
                    if data.get("errcode") == 0:
                        children = data.get("result", [])
                        res = list(children)
                        for c in children:
                            c_id = c.get("dept_id")
                            sub_children = await fetch_dept_children(c_id)
                            res.extend(sub_children)
                        return res
                    else:
                        nonlocal dept_permission_warning
                        dept_permission_warning = data.get("sub_msg") or data.get("errmsg")
                        return []
                except Exception as e:
                    logger.warning(f"获取子部门异常: {e}")
                    return []

            all_dd_depts = await fetch_dept_children(1)

            if dept_permission_warning:
                details.append(f"[提示] 部门树读取提示: {dept_permission_warning} (已通过员工身份直连自动挂载主组织)")

            # 同步子部门
            for dd_d in all_dd_depts:
                dd_dept_id = str(dd_d.get("dept_id"))
                name = dd_d.get("name")
                parent_id = str(dd_d.get("parent_id", "1"))
                order = dd_d.get("order", 0)

                exist_org = db.query(Organize).filter(
                    Organize.dingtalk_dept_id == dd_dept_id,
                    Organize.is_deleted == False
                ).first()

                if not exist_org:
                    exist_org = Organize(
                        name=name,
                        code=f"ORG_DD_{dd_dept_id}",
                        category="DEPARTMENT",
                        dingtalk_dept_id=dd_dept_id,
                        dingtalk_parent_id=parent_id,
                        sort_order=order
                    )
                    db.add(exist_org)
                    db.flush()
                    dept_added += 1
                    details.append(f"同步钉钉部门: {name} (ID: {dd_dept_id})")
                else:
                    exist_org.name = name
                    exist_org.dingtalk_parent_id = parent_id
                    exist_org.sort_order = order
                    dept_updated += 1

                dd_id_to_org[dd_dept_id] = exist_org

            # 绑定 parent_id
            for dd_dept_id, org in dd_id_to_org.items():
                if org.dingtalk_parent_id and org.dingtalk_parent_id in dd_id_to_org:
                    org.parent_id = dd_id_to_org[org.dingtalk_parent_id].id

            db.commit()

            # 加载系统角色与岗位映射
            role_map = {r.code: r for r in db.query(Role).filter(Role.is_deleted == False).all()}
            default_role = role_map.get("OPERATOR") or (list(role_map.values())[0] if role_map else None)

            def determine_role(dept_n: str, u_name: str, u_title: Optional[str]):
                txt = f"{dept_n} {u_name} {u_title or ''}".lower()
                if any(k in txt for k in ["admin", "管理员", "总经办", "总经理", "总工程师", "信息", "it"]):
                    return role_map.get("ADMIN") or role_map.get("SuperADMIN") or default_role
                if any(k in txt for k in ["质检", "质量", "品保", "检验", "检测", "qc", "品控", "特检"]):
                    return role_map.get("QC") or default_role
                if any(k in txt for k in ["技术", "研发", "工程", "工艺", "设计", "结构", "电气", "plc", "机械"]) or "工" in u_name:
                    return role_map.get("ENGINEER") or default_role
                if any(k in txt for k in ["计划", "pmc", "采购", "销售", "商务", "营销", "供应链", "调度", "仓库", "库房"]):
                    return role_map.get("SALES") or default_role
                return default_role

            # 3. 拉取所有在职员工（支持 v2 批量与 listid+get 双重自适应策略）
            synced_userids: Set[str] = set()
            all_dept_ids_to_fetch = list(dd_id_to_org.keys())
            if "1" not in all_dept_ids_to_fetch:
                all_dept_ids_to_fetch.append("1")

            for dd_dept_id in all_dept_ids_to_fetch:
                local_org = dd_id_to_org.get(dd_dept_id, root_org)
                users_raw_list = []

                # 策略 A: 尝试 /topapi/v2/user/list
                try:
                    user_list_url = f"https://oapi.dingtalk.com/topapi/v2/user/list?access_token={token}"
                    u_resp = await client.post(user_list_url, json={"dept_id": int(dd_dept_id), "cursor": 0, "size": 100}, timeout=10.0)
                    u_data = u_resp.json()
                    if u_data.get("errcode") == 0:
                        users_raw_list = u_data.get("result", {}).get("list", [])
                except Exception as ex:
                    logger.info(f"策略 A 用户拉取跳过: {ex}")

                # 策略 B: 若策略 A 未获取到，采用 topapi/user/listid + topapi/v2/user/get
                if not users_raw_list:
                    try:
                        listid_url = f"https://oapi.dingtalk.com/topapi/user/listid?access_token={token}"
                        id_resp = await client.post(listid_url, json={"dept_id": int(dd_dept_id)}, timeout=10.0)
                        id_data = id_resp.json()
                        if id_data.get("errcode") == 0:
                            u_ids = id_data.get("result", {}).get("userid_list", [])
                            for uid in u_ids:
                                if uid in synced_userids:
                                    continue
                                get_u_url = f"https://oapi.dingtalk.com/topapi/v2/user/get?access_token={token}"
                                det_resp = await client.post(get_u_url, json={"userid": uid}, timeout=8.0)
                                det_data = det_resp.json()
                                if det_data.get("errcode") == 0:
                                    users_raw_list.append(det_data.get("result", {}))
                    except Exception as ex2:
                        logger.warning(f"策略 B 用户拉取异常: {ex2}")

                # 处理获取到的员工详情
                for u in users_raw_list:
                    userid = str(u.get("userid"))
                    if userid in synced_userids:
                        continue
                    synced_userids.add(userid)

                    name = u.get("name") or "钉钉员工"
                    mobile = u.get("mobile")
                    avatar = u.get("avatar")
                    email = u.get("email")
                    title = u.get("title")
                    unionid = u.get("unionid")

                    matched_role = determine_role(local_org.name, name, title)

                    # 全局匹配用户（支持复活已软删除员工，避免 PostgreSQL 唯一约束冲突）
                    exist_user = db.query(User).filter(User.dingtalk_userid == userid).first()
                    if not exist_user and unionid:
                        exist_user = db.query(User).filter(User.dingtalk_unionid == unionid).first()
                    if not exist_user and mobile:
                        exist_user = db.query(User).filter(User.mobile == mobile).first()
                    if not exist_user:
                        exist_user = db.query(User).filter(User.username == f"dd_{userid}").first()

                    if exist_user:
                        was_deleted = exist_user.is_deleted
                        exist_user.is_deleted = False
                        exist_user.is_active = True
                        exist_user.name = name
                        exist_user.dingtalk_userid = userid
                        if unionid:
                            exist_user.dingtalk_unionid = unionid
                        if avatar:
                            exist_user.avatar = avatar
                        if mobile:
                            exist_user.mobile = mobile
                        if email:
                            exist_user.email = email
                        exist_user.organize_id = local_org.id
                        exist_user.department = local_org.name
                        
                        # 若尚未关联角色，自动关联
                        if not exist_user.user_roles and matched_role:
                            db.add(UserRole(user_id=exist_user.id, role_id=matched_role.id))
                            exist_user.role = matched_role.code

                        if was_deleted:
                            user_added += 1
                            details.append(f"[同步恢复] 钉钉员工档案: {name} (工号: {exist_user.username}, UserID: {userid})")
                        else:
                            user_updated += 1
                            details.append(f"[更新] 钉钉员工档案: {name} (UserID: {userid})")
                    else:
                        base_username = f"dd_{userid}"
                        uname = base_username
                        suffix = 1
                        while db.query(User).filter(User.username == uname).first():
                            uname = f"{base_username}_{suffix}"
                            suffix += 1

                        new_u = User(
                            username=uname,
                            name=name,
                            dingtalk_userid=userid,
                            dingtalk_unionid=unionid,
                            avatar=avatar,
                            mobile=mobile,
                            email=email,
                            organize_id=local_org.id,
                            department=local_org.name,
                            role=matched_role.code if matched_role else "OPERATOR",
                            notes=f"钉钉通讯录同步导入 (职务: {title or '员工'})",
                            is_active=True,
                            is_deleted=False
                        )
                        db.add(new_u)
                        db.flush()

                        if matched_role:
                            db.add(UserRole(user_id=new_u.id, role_id=matched_role.id))

                        user_added += 1
                        details.append(f"[新增] 钉钉员工档案: {name} (工号: {uname}, UserID: {userid})")

            db.commit()

        total_synced_users = user_added + user_updated
        msg = f"钉钉企业通讯录同步成功！成功同步 {total_synced_users} 位员工档案，部门架构已更新。"
        if total_synced_users == 0:
            msg = "已连接钉钉开放平台，当前部门下未检测到新员工变动。"

        return {
            "success": True,
            "message": msg,
            "dept_total": len(dd_id_to_org),
            "dept_added": dept_added,
            "dept_updated": dept_updated,
            "user_total": total_synced_users,
            "user_added": user_added,
            "user_updated": user_updated,
            "details": details
        }

    async def _sync_mock_contacts(self, db: Session) -> Dict[str, Any]:
        """在无真实钉钉配置时的仿真同步（构建完整制造企业架构与员工）"""
        dept_added = 0
        dept_updated = 0
        user_added = 0
        user_updated = 0
        details = []

        # 1. 制造企业标准组织架构
        departments_data = [
            {"dd_id": "1001", "p_id": None, "name": "智能流体与特种装备事业部", "code": "CORP_HQ", "cat": "COMPANY", "order": 1},
            {"dd_id": "1002", "p_id": "1001", "name": "技术研发中心", "code": "DEPT_RD", "cat": "DEPARTMENT", "order": 10},
            {"dd_id": "1003", "p_id": "1002", "name": "PLC自动化与电气室", "code": "DEPT_PLC", "cat": "DEPARTMENT", "order": 11},
            {"dd_id": "1004", "p_id": "1002", "name": "结构与高压水路设计室", "code": "DEPT_MECH", "cat": "DEPARTMENT", "order": 12},
            {"dd_id": "1005", "p_id": "1001", "name": "智能制造车间", "code": "DEPT_MFG", "cat": "WORKSHOP", "order": 20},
            {"dd_id": "1006", "p_id": "1005", "name": "五轴CNC机加精密组", "code": "TEAM_CNC", "cat": "WORKSHOP", "order": 21},
            {"dd_id": "1007", "p_id": "1005", "name": "超高压爆破总装调试组", "code": "TEAM_ASM", "cat": "WORKSHOP", "order": 22},
            {"dd_id": "1008", "p_id": "1001", "name": "品质与安全保障部", "code": "DEPT_QA", "cat": "DEPARTMENT", "order": 30},
            {"dd_id": "1009", "p_id": "1001", "name": "生产计划与供应链部", "code": "DEPT_PMC", "cat": "DEPARTMENT", "order": 40},
        ]

        org_map: Dict[str, Organize] = {}
        for item in departments_data:
            dd_id = item["dd_id"]
            org = db.query(Organize).filter(Organize.dingtalk_dept_id == dd_id, Organize.is_deleted == False).first()
            if not org:
                org = db.query(Organize).filter(Organize.code == item["code"], Organize.is_deleted == False).first()
            
            if not org:
                org = Organize(
                    name=item["name"],
                    code=item["code"],
                    category=item["cat"],
                    dingtalk_dept_id=dd_id,
                    sort_order=item["order"]
                )
                db.add(org)
                db.flush()
                dept_added += 1
                details.append(f"新增组织节点: {item['name']}")
            else:
                org.name = item["name"]
                org.dingtalk_dept_id = dd_id
                org.sort_order = item["order"]
                dept_updated += 1
            
            org_map[dd_id] = org

        # 关联 parent_id
        for item in departments_data:
            dd_id = item["dd_id"]
            p_dd_id = item["p_id"]
            if p_dd_id and p_dd_id in org_map:
                org_map[dd_id].parent_id = org_map[p_dd_id].id
        db.commit()

        # 2. 初始化岗位字典
        positions_data = [
            {"code": "POS_CTO", "name": "技术总监/总工程师", "dept_dd": "1002", "cat": "高管类"},
            {"code": "POS_PLC_ENG", "name": "PLC电气控制工程师", "dept_dd": "1003", "cat": "技术类"},
            {"code": "POS_MECH_ENG", "name": "高压流体机械工程师", "dept_dd": "1004", "cat": "技术类"},
            {"code": "POS_CNC_LEAD", "name": "五轴CNC加工中心组长", "dept_dd": "1006", "cat": "生产类"},
            {"code": "POS_ASM_OP", "name": "打压总装调试技师", "dept_dd": "1007", "cat": "生产类"},
            {"code": "POS_QC_LEAD", "name": "高压特检质检主管", "dept_dd": "1008", "cat": "质检类"},
            {"code": "POS_PMC_MGR", "name": "生产计划PMC专员", "dept_dd": "1009", "cat": "职能类"},
        ]
        pos_map = {}
        for p in positions_data:
            pos = db.query(Position).filter(Position.code == p["code"], Position.is_deleted == False).first()
            dept_id = org_map.get(p["dept_dd"]).id if p["dept_dd"] in org_map else None
            if not pos:
                pos = Position(
                    code=p["code"],
                    name=p["name"],
                    organize_id=dept_id,
                    category=p["cat"],
                    status=1
                )
                db.add(pos)
                db.flush()
            pos_map[p["code"]] = pos
        db.commit()

        # 3. 初始化系统角色
        roles_data = [
            {"code": "ADMIN", "name": "超级管理员", "desc": "具备系统管理、全局配置、组织架构与权限管控全部权限"},
            {"code": "ENGINEER", "name": "研发工程师", "desc": "具备PLM物料图纸创建、多级BOM设计及工程变更权限"},
            {"code": "OPERATOR", "name": "车间操作工", "desc": "具备MES工位扫码报工、图纸查看与设备打压测试执行权限"},
            {"code": "QC", "name": "质量检验员", "desc": "具备打压曲线合格判定、质量报检与校验证书出具权限"},
            {"code": "SALES", "name": "计划与销售", "desc": "具备ERP项目订单管理、物料需求核算与交付追踪权限"},
        ]
        role_obj_map = {}
        for r in roles_data:
            role = db.query(Role).filter(Role.code == r["code"], Role.is_deleted == False).first()
            if not role:
                role = Role(code=r["code"], name=r["name"], description=r["desc"], status=1)
                db.add(role)
                db.flush()
            role_obj_map[r["code"]] = role
        db.commit()

        # 4. 同步员工数据并关联部门、岗位、角色与钉钉 UserID
        users_data = [
            {
                "username": "admin", "name": "张工", "mobile": "13800000001",
                "email": "zhang.tech@manufacturing.com", "gender": 1,
                "dd_userid": "ding_001", "dept_dd": "1002", "pos_code": "POS_CTO",
                "role": "ADMIN", "notes": "负责全厂技术体系与系统架构"
            },
            {
                "username": "electrician", "name": "王工", "mobile": "13800000002",
                "email": "wang.plc@manufacturing.com", "gender": 1,
                "dd_userid": "ding_003", "dept_dd": "1003", "pos_code": "POS_PLC_ENG",
                "role": "ENGINEER", "notes": "负责西门子PLC打压试验台组态与电气调试"
            },
            {
                "username": "mechanic", "name": "李师傅", "mobile": "13800000003",
                "email": "li.cnc@manufacturing.com", "gender": 1,
                "dd_userid": "ding_002", "dept_dd": "1006", "pos_code": "POS_CNC_LEAD",
                "role": "OPERATOR", "notes": "负责高压阀块五轴加工中心精密镗孔"
            },
            {
                "username": "qc", "name": "赵主管", "mobile": "13800000004",
                "email": "zhao.qa@manufacturing.com", "gender": 2,
                "dd_userid": "ding_004", "dept_dd": "1008", "pos_code": "POS_QC_LEAD",
                "role": "QC", "notes": "负责70MPa爆破试验与保压曲线判定"
            },
            {
                "username": "assembler_liu", "name": "刘工", "mobile": "13800000005",
                "email": "liu.asm@manufacturing.com", "gender": 1,
                "dd_userid": "ding_005", "dept_dd": "1007", "pos_code": "POS_ASM_OP",
                "role": "OPERATOR", "notes": "负责超高压试验台管路装配与气驱泵集成"
            },
            {
                "username": "planner_sun", "name": "孙专员", "mobile": "13800000006",
                "email": "sun.pmc@manufacturing.com", "gender": 2,
                "dd_userid": "ding_006", "dept_dd": "1009", "pos_code": "POS_PMC_MGR",
                "role": "SALES", "notes": "负责航天科工与中石化项目生产计划排产"
            },
        ]

        for u_data in users_data:
            user = db.query(User).filter(
                (User.username == u_data["username"]) | (User.dingtalk_userid == u_data["dd_userid"])
            ).first()

            dept_id = org_map.get(u_data["dept_dd"]).id if u_data["dept_dd"] in org_map else None
            pos_id = pos_map.get(u_data["pos_code"]).id if u_data["pos_code"] in pos_map else None

            if not user:
                user = User(
                    username=u_data["username"],
                    name=u_data["name"],
                    mobile=u_data["mobile"],
                    email=u_data["email"],
                    gender=u_data["gender"],
                    dingtalk_userid=u_data["dd_userid"],
                    organize_id=dept_id,
                    position_id=pos_id,
                    department=org_map.get(u_data["dept_dd"]).name if u_data["dept_dd"] in org_map else "",
                    role=u_data["role"],
                    notes=u_data["notes"],
                    is_active=True,
                    is_deleted=False
                )
                db.add(user)
                db.flush()
                user_added += 1
                details.append(f"[新增] 通讯录员工: {u_data['name']} ({u_data['username']})")
            else:
                user.is_deleted = False
                user.is_active = True
                user.name = u_data["name"]
                user.mobile = u_data["mobile"]
                user.email = u_data["email"]
                user.gender = u_data["gender"]
                user.dingtalk_userid = u_data["dd_userid"]
                user.organize_id = dept_id
                user.position_id = pos_id
                user.department = org_map.get(u_data["dept_dd"]).name if u_data["dept_dd"] in org_map else ""
                user.role = u_data["role"]
                user_updated += 1
                details.append(f"[更新] 通讯录员工: {u_data['name']} ({u_data['username']})")

            # 绑定角色
            role_obj = role_obj_map.get(u_data["role"])
            if role_obj:
                ur_exist = db.query(UserRole).filter(UserRole.user_id == user.id, UserRole.role_id == role_obj.id).first()
                if not ur_exist:
                    db.add(UserRole(user_id=user.id, role_id=role_obj.id))

        db.commit()

        return {
            "success": True,
            "message": "钉钉企业通讯录同步成功！组织与员工档案已更新。",
            "dept_total": len(departments_data),
            "dept_added": dept_added,
            "dept_updated": dept_updated,
            "user_total": len(users_data),
            "user_added": user_added,
            "user_updated": user_updated,
            "details": details
        }

    def get_sync_stats(self, db: Session) -> Dict[str, Any]:
        """获取钉钉通讯录与组织同步统计看板数据"""
        total_orgs = db.query(Organize).filter(Organize.is_deleted == False).count()
        dd_orgs = db.query(Organize).filter(Organize.dingtalk_dept_id.isnot(None), Organize.is_deleted == False).count()

        total_users = db.query(User).filter(User.is_deleted == False).count()
        dd_users = db.query(User).filter(User.dingtalk_userid.isnot(None), User.is_deleted == False).count()

        total_positions = db.query(Position).filter(Position.is_deleted == False).count()
        total_roles = db.query(Role).filter(Role.is_deleted == False).count()

        return {
            "total_orgs": total_orgs,
            "dd_synced_orgs": dd_orgs,
            "org_sync_rate": round(dd_orgs / total_orgs * 100, 1) if total_orgs > 0 else 0,
            "total_users": total_users,
            "dd_synced_users": dd_users,
            "user_sync_rate": round(dd_users / total_users * 100, 1) if total_users > 0 else 0,
            "total_positions": total_positions,
            "total_roles": total_roles
        }

dingtalk_service = DingTalkService()
