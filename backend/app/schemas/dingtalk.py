from typing import List, Optional

from pydantic import BaseModel


class DingTalkAuthRequest(BaseModel):
    auth_code: str
    auth_type: Optional[str] = "jsapi"  # "jsapi" 为端内免登, "oauth" 为网页扫码

class DingTalkConfigUpdateRequest(BaseModel):
    app_key: str
    app_secret: str
    agent_id: Optional[str] = None
    corp_id: Optional[str] = None

class DingTalkNoticeRequest(BaseModel):
    user_ids: Optional[List[str]] = None
    mobile: Optional[str] = None
    to_all_user: Optional[bool] = False
    title: str
    content: str
    single_title: Optional[str] = "查看工单"
    single_url: Optional[str] = None
