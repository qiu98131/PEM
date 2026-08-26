import time
import httpx
import logging
from typing import Optional, Dict, Any
from app.core.config import settings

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

dingtalk_service = DingTalkService()
