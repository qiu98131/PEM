import os
from fastapi import APIRouter, HTTPException, status, Depends, Query, Body
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.schemas.dingtalk import DingTalkConfigUpdateRequest, DingTalkNoticeRequest
from app.schemas.organize import DingTalkSyncResult
from app.services.dingtalk_service import dingtalk_service

router = APIRouter(prefix="/dingtalk", tags=["钉钉配置与通讯录协同"])

ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), ".env")

def write_env_file(app_key: str, app_secret: str, agent_id: str, corp_id: str):
    """持久化写入 backend/.env 文件"""
    lines = []
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
    
    config_dict = {
        "DINGTALK_APP_KEY": app_key,
        "DINGTALK_APP_SECRET": app_secret,
        "DINGTALK_AGENT_ID": agent_id or "",
        "DINGTALK_CORP_ID": corp_id or "",
    }
    
    new_lines = []
    found_keys = set()
    for line in lines:
        stripped = line.strip()
        if "=" in stripped and not stripped.startswith("#"):
            k = stripped.split("=")[0].strip()
            if k in config_dict:
                new_lines.append(f"{k}={config_dict[k]}\n")
                found_keys.add(k)
                continue
        new_lines.append(line)
        
    for k, v in config_dict.items():
        if k not in found_keys:
            new_lines.append(f"{k}={v}\n")
            
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

@router.get("/status")
async def get_dingtalk_status():
    """检查钉钉配置状态与连通性"""
    is_configured = bool(
        settings.DINGTALK_APP_KEY and 
        settings.DINGTALK_APP_KEY != "ding_app_key_placeholder" and
        settings.DINGTALK_APP_SECRET and 
        settings.DINGTALK_APP_SECRET != "ding_app_secret_placeholder"
    )
    
    conn_status = "未配置"
    err_detail = None
    if is_configured:
        try:
            await dingtalk_service.get_access_token()
            conn_status = "连接正常"
        except Exception as e:
            conn_status = "连接异常"
            err_detail = str(e)

    return {
        "configured": is_configured,
        "status": conn_status,
        "error": err_detail,
        "app_key": settings.DINGTALK_APP_KEY if is_configured else "",
        "app_secret": settings.DINGTALK_APP_SECRET if is_configured else "",
        "agent_id": settings.DINGTALK_AGENT_ID if settings.DINGTALK_AGENT_ID != "12345678" else "",
        "corp_id": settings.DINGTALK_CORP_ID if settings.DINGTALK_CORP_ID != "ding_corp_id_placeholder" else ""
    }

@router.post("/test-token")
async def test_dingtalk_token():
    """测试获取 AccessToken 连通性"""
    try:
        return await dingtalk_service.test_connection()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/config")
async def save_dingtalk_config(req: DingTalkConfigUpdateRequest):
    """保存钉钉应用配置、持久化到 .env 并立即验证连通性"""
    if not req.app_key or not req.app_secret:
        raise HTTPException(status_code=400, detail="AppKey 与 AppSecret 不能为空")

    settings.DINGTALK_APP_KEY = req.app_key.strip()
    settings.DINGTALK_APP_SECRET = req.app_secret.strip()
    settings.DINGTALK_AGENT_ID = req.agent_id.strip() if req.agent_id else ""
    settings.DINGTALK_CORP_ID = req.corp_id.strip() if req.corp_id else ""

    dingtalk_service.reset_token()

    try:
        write_env_file(
            settings.DINGTALK_APP_KEY,
            settings.DINGTALK_APP_SECRET,
            settings.DINGTALK_AGENT_ID,
            settings.DINGTALK_CORP_ID
        )
    except Exception as e:
        print("写入 .env 失败:", e)

    try:
        test_res = await dingtalk_service.test_connection()
        return {
            "status": "success",
            "message": "配置已成功保存并写入 .env 文件，钉钉接口测试连接成功！",
            "data": test_res
        }
    except Exception as e:
        return {
            "status": "warning",
            "message": f"配置已保存，但测试获取 AccessToken 失败: {str(e)}"
        }

# ================= 通讯录同步与统计 =================
@router.post("/sync-contacts", response_model=DingTalkSyncResult)
async def sync_dingtalk_contacts(
    force_mock: bool = Body(False, embed=True),
    db: Session = Depends(get_db)
):
    """从钉钉全量/增量同步企业部门与员工通讯录"""
    try:
        res = await dingtalk_service.sync_contacts(db=db, force_mock=force_mock)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"通讯录同步失败: {str(e)}")

@router.get("/sync-stats")
def get_dingtalk_sync_stats(db: Session = Depends(get_db)):
    """获取钉钉组织与人员同步看板统计"""
    return dingtalk_service.get_sync_stats(db)

# ================= 工作通知 =================
@router.post("/send-notice")
async def send_dingtalk_notice(req: DingTalkNoticeRequest):
    """向钉钉员工发送工单/预警工作通知"""
    target_user_ids = list(req.user_ids) if req.user_ids else []

    if req.mobile and req.mobile.strip():
        try:
            uid = await dingtalk_service.get_userid_by_mobile(req.mobile.strip())
            if uid and uid not in target_user_ids:
                target_user_ids.append(uid)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"手机号查询 UserID 失败: {str(e)}")

    try:
        res = await dingtalk_service.send_work_notice(
            user_ids=target_user_ids,
            to_all_user=bool(req.to_all_user),
            title=req.title,
            text=req.content,
            single_url=req.single_url
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"发送通知失败: {str(e)}")

@router.get("/task-result/{task_id}")
async def query_task_result(task_id: int):
    """查询指定 task_id 的实际发送明细"""
    try:
        return await dingtalk_service.get_send_result(task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
