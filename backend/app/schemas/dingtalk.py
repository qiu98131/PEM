from pydantic import BaseModel
from typing import Optional, List

class DingTalkAuthRequest(BaseModel):
    auth_code: str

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
