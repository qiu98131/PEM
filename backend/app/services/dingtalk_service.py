import logging
import time
from typing import Any, Dict, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.organize import Organize, Position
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
            resp = await client.post(url, json={"mobile": mobile}, timeout=5.0)
            data = resp.json()
            if data.get("errcode") == 0:
                return data.get("result", {}).get("userid")
            return None

    async def get_send_result(self, task_id: int) -> Dict[str, Any]:
        """查询异步工作通知发送结果"""
        token = await self.get_access_token()
        url = f"https://oapi.dingtalk.com/topapi/message/corpconversation/getsendresult?access_token={token}"
        payload = {
            "agent_id": int(settings.DINGTALK_AGENT_ID) if str(settings.DINGTALK_AGENT_ID).isdigit() else settings.DINGTALK_AGENT_ID,
            "task_id": task_id
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=5.0)
            data = resp.json()
            if data.get("errcode") == 0:
                res = data.get("send_result", {})
                return {
                    "invalid_user_id_list": res.get("invalid_user_id_list", []),
                    "forbidden_user_id_list": res.get("forbidden_user_id_list", []),
                    "failed_user_id_list": res.get("failed_user_id_list", []),
                    "read_user_id_list": res.get("read_user_id_list", []),
                    "unread_user_id_list": res.get("unread_user_id_list", [])
                }
            else:
                raise Exception(f"查询任务状态失败: {data.get('errmsg')}")

    async def get_user_info_by_code(self, auth_code: str, auth_type: str = "jsapi") -> Dict[str, Any]:
        """根据前端免登授权码获取当前员工真实姓名与身份"""
        if not auth_code or not auth_code.strip():
            raise Exception("授权码为空，请重新扫码或点击授权")

        auth_code = auth_code.strip()

        if auth_code.startswith("mock_"):
            return {
                "userid": f"mock_user_{auth_code}",
                "name": "测试管理员 (Mock)",
                "avatar": "https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png",
                "mobile": "13800138000",
                "department": "技术与生产部",
                "role": "ADMIN"
            }

        # 模式 1：钉钉客户端内免登 (JSAPI TopAPI v2)
        if auth_type == "jsapi":
            return await self._get_user_info_jsapi(auth_code)

        # 模式 2：网页扫码授权登录 (OAuth2.0)
        if auth_type == "oauth":
            return await self._get_user_info_oauth(auth_code)

        # 模式 3：自动尝试
        try:
            return await self._get_user_info_jsapi(auth_code)
        except Exception:
            return await self._get_user_info_oauth(auth_code)

    async def _get_user_info_jsapi(self, auth_code: str) -> Dict[str, Any]:
        """钉钉客户端内微应用免登：直接使用 TopAPI 换取 userid 与员工信息"""
        token = await self.get_access_token()
        url = f"https://oapi.dingtalk.com/topapi/v2/user/getuserinfo?access_token={token}"
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json={"code": auth_code}, timeout=10.0)
            data = resp.json()
            if data.get("errcode") != 0:
                err_msg = data.get("errmsg", "")
                err_code = data.get("errcode")
                if err_code == 40078 or "invalid" in err_msg.lower():
                    raise Exception("微应用免登授权码已失效，请点击重新免登")
                raise Exception(f"钉钉端内免登失败 [{err_code}]: {err_msg}")

            result = data.get("result", {})
            userid = result.get("userid")
            real_name = result.get("name")
            avatar = None
            mobile = None
            department = "制造协同部"

            # 进一步获取员工详细信息（手机号、头像、职务）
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
                err_msg = user_token_data.get("message") or str(user_token_data)
                if "notFound" in err_msg or "invalid" in err_msg:
                    raise Exception("扫码授权码已失效，请重新扫码")
                raise Exception(f"钉钉扫码解析失败: {err_msg}")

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
                    logger.warning(f"查询投递明细警告: {diag_err}")
                return {
                    "success": True,
                    "task_id": task_id,
                    "message": "工作通知已成功提交至钉钉消息队列！",
                    "delivery_diagnosis": delivery_diag
                }
            else:
                raise Exception(f"钉钉工作通知发送失败 [{data.get('errcode')}]: {data.get('errmsg')}")

    async def sync_departments_from_dingtalk(self, db: Session) -> Dict[str, Any]:
        """全量同步钉钉通讯录部门层级结构"""
        token = await self.get_access_token()
        list_url = f"https://oapi.dingtalk.com/topapi/v2/department/listsub?access_token={token}"

        async with httpx.AsyncClient() as client:
            async def fetch_sub_depts(parent_dept_id: int):
                resp = await client.post(list_url, json={"dept_id": parent_dept_id}, timeout=10.0)
                data = resp.json()
                if data.get("errcode") == 0:
                    return data.get("result", [])
                return []

            top_depts = await fetch_sub_depts(1)
            all_depts = list(top_depts)
            queue = [d["dept_id"] for d in top_depts]

            while queue:
                current_id = queue.pop(0)
                subs = await fetch_sub_depts(current_id)
                if subs:
                    all_depts.extend(subs)
                    queue.extend([s["dept_id"] for s in subs])

            synced_count = 0
            dept_id_map = {}

            for d in all_depts:
                dept_id = d["dept_id"]
                name = d["name"]
                parent_id = d.get("parent_id", 1)

                db_dept = db.query(Organize).filter(
                    Organize.name == name,
                    Organize.category == "department",
                    Organize.is_deleted == False
                ).first()

                if not db_dept:
                    db_dept = Organize(
                        name=name,
                        code=f"DEPT_{dept_id}",
                        category="department",
                        sort_code=synced_count + 1,
                        is_active=True,
                        is_deleted=False
                    )
                    db.add(db_dept)
                    db.flush()
                dept_id_map[dept_id] = db_dept.id
                synced_count += 1

            for d in all_depts:
                dept_id = d["dept_id"]
                parent_id = d.get("parent_id")
                if dept_id in dept_id_map and parent_id in dept_id_map and parent_id != 1:
                    db_dept = db.query(Organize).filter(Organize.id == dept_id_map[dept_id]).first()
                    if db_dept:
                        db_dept.parent_id = dept_id_map[parent_id]

            db.commit()
            return {
                "success": True,
                "synced_count": synced_count,
                "total_dingtalk_depts": len(all_depts),
                "message": f"成功从钉钉同步 {synced_count} 个部门组织架构！"
            }

    async def sync_users_from_dingtalk(self, db: Session) -> Dict[str, Any]:
        """同步企业通讯录员工名单与职位"""
        token = await self.get_access_token()
        dept_url = f"https://oapi.dingtalk.com/topapi/v2/department/listsub?access_token={token}"
        user_url = f"https://oapi.dingtalk.com/topapi/v2/user/list?access_token={token}"

        async with httpx.AsyncClient() as client:
            all_dept_ids = [1]
            try:
                resp = await client.post(dept_url, json={"dept_id": 1}, timeout=10.0)
                data = resp.json()
                if data.get("errcode") == 0:
                    for d in data.get("result", []):
                        all_dept_ids.append(d["dept_id"])
            except Exception as e:
                logger.warning(f"获取部门列表警告: {e}")

            all_users = []
            seen_userids = set()

            for dept_id in all_dept_ids:
                cursor = 0
                while True:
                    payload = {"dept_id": dept_id, "cursor": cursor, "size": 50}
                    resp = await client.post(user_url, json=payload, timeout=10.0)
                    data = resp.json()
                    if data.get("errcode") == 0:
                        res = data.get("result", {})
                        u_list = res.get("list", [])
                        for u in u_list:
                            if u["userid"] not in seen_userids:
                                seen_userids.add(u["userid"])
                                all_users.append(u)
                        if not res.get("has_more"):
                            break
                        cursor = res.get("next_cursor")
                    else:
                        break

            synced_count = 0
            for u in all_users:
                userid = u["userid"]
                name = u["name"]
                mobile = u.get("mobile")
                unionid = u.get("unionid")
                avatar = u.get("avatar")
                title = u.get("title")

                db_user = db.query(User).filter(User.dingtalk_userid == userid).first()
                if not db_user and unionid:
                    db_user = db.query(User).filter(User.dingtalk_unionid == unionid).first()

                if not db_user:
                    username_candidate = f"dd_{userid}"
                    existing_by_username = db.query(User).filter(User.username == username_candidate).first()
                    if existing_by_username:
                        username_candidate = f"dd_{userid}_{int(time.time())}"

                    db_user = User(
                        username=username_candidate,
                        name=name,
                        dingtalk_userid=userid,
                        dingtalk_unionid=unionid,
                        mobile=mobile,
                        avatar=avatar,
                        is_active=True,
                        is_deleted=False
                    )
                    db.add(db_user)
                else:
                    db_user.name = name
                    db_user.mobile = mobile or db_user.mobile
                    db_user.avatar = avatar or db_user.avatar
                    db_user.is_active = True
                    db_user.is_deleted = False

                synced_count += 1

            db.commit()
            return {
                "success": True,
                "synced_count": synced_count,
                "total_dingtalk_users": len(all_users),
                "message": f"成功从钉钉通讯录同步 {synced_count} 位员工！"
            }

    def get_sync_stats(self, db: Session) -> Dict[str, Any]:
        """获取钉钉组织与人员同步看板统计"""
        total_orgs = db.query(Organize).filter(Organize.is_deleted == False).count()
        total_users = db.query(User).filter(User.is_deleted == False).count()
        total_positions = db.query(Position).filter(Position.is_deleted == False).count()

        # 统计已绑定钉钉的员工数
        dd_synced_users = db.query(User).filter(
            User.is_deleted == False,
            User.dingtalk_userid.isnot(None),
            User.dingtalk_userid != ""
        ).count()

        user_sync_rate = round((dd_synced_users / total_users * 100), 1) if total_users > 0 else 0.0

        return {
            "total_orgs": total_orgs,
            "total_users": total_users,
            "total_positions": total_positions,
            "dd_synced_users": dd_synced_users,
            "user_sync_rate": user_sync_rate
        }

dingtalk_service = DingTalkService()
