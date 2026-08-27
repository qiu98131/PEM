import json
import time
from typing import Any

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.database import SessionLocal
from app.core.security import decode_access_token
from app.models.user import User
from app.services.log_service import log_service

# 敏感字段黑名单（自动脱敏为 ***）
SENSITIVE_KEYS = {"password", "new_password", "old_password", "token", "app_secret", "access_token"}

# 路由到业务模块与中文动作的映射规则
MODULE_MAP = {
    "/users": ("基础平台", "员工用户管理"),
    "/organizes": ("基础平台", "组织架构管理"),
    "/permissions": ("基础平台", "权限体系管理"),
    "/dictionaries": ("基础平台", "数据字典管理"),
    "/codegen": ("基础平台", "代码生成器"),
    "/data-center": ("基础平台", "数据中心"),
    "/materials": ("PLM研发", "主物料管理"),
    "/boms": ("PLM研发", "BOM多级设计"),
    "/projects": ("ERP计划", "项目管理"),
    "/work-orders": ("MES车间", "生产工单管理"),
    "/pressure-tests": ("MES车间", "PLC打压质检"),
    "/mobile-report": ("MES车间", "移动扫码报工"),
    "/dingtalk": ("基础平台", "钉钉通讯录集成"),
}

METHOD_TYPE_MAP = {
    "POST": "INSERT",
    "PUT": "UPDATE",
    "DELETE": "DELETE",
    "GET": "SELECT"
}


def desensitize_data(data: Any) -> Any:
    """递归脱敏字典或列表中的敏感密码与私钥"""
    if isinstance(data, dict):
        new_dict = {}
        for k, v in data.items():
            if str(k).lower() in SENSITIVE_KEYS:
                new_dict[k] = "***"
            elif isinstance(v, (dict, list)):
                new_dict[k] = desensitize_data(v)
            else:
                new_dict[k] = v
        return new_dict
    elif isinstance(data, list):
        return [desensitize_data(item) for item in data]
    return data


class AuditLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        # 1. 过滤无需记录操作日志的路径
        path = request.url.path
        if (
            path.startswith("/docs") or
            path.startswith("/redoc") or
            path.startswith("/openapi.json") or
            path.startswith("/api/v1/logs") or # 避免日志查询自身死循环
            request.method == "GET" # 默认仅审计写操作 POST/PUT/DELETE
        ):
            return await call_next(request)

        start_time = time.time()

        # 2. 提取操作人信息
        auth_header = request.headers.get("Authorization", "")
        operator_id = None
        operator_name = "匿名用户"
        operator_dept = ""

        if auth_header.startswith("Bearer "):
            raw_token = auth_header[7:].strip()
            user_id = decode_access_token(raw_token)
            if user_id:
                try:
                    db = SessionLocal()
                    u = db.query(User).filter(User.id == int(user_id)).first()
                    if u:
                        operator_id = u.id
                        operator_name = u.name or u.username
                        operator_dept = u.department or (u.organize.name if u.organize else "")
                    db.close()
                except Exception:
                    pass

        # 3. 提取并脱敏请求入参
        oper_param_str = ""
        try:
            body_bytes = await request.body()
            if body_bytes:
                try:
                    json_body = json.loads(body_bytes.decode("utf-8"))
                    clean_body = desensitize_data(json_body)
                    oper_param_str = json.dumps(clean_body, ensure_ascii=False)
                except Exception:
                    oper_param_str = body_bytes.decode("utf-8", errors="ignore")[:1000]
        except Exception:
            pass

        # 4. 执行业务请求并捕获耗时与状态
        status = 1
        error_msg = None
        json_result_str = ""

        try:
            response = await call_next(request)
            if response.status_code >= 400:
                status = 0
                error_msg = f"HTTP Status {response.status_code}"
            return response
        except Exception as exc:
            status = 0
            error_msg = str(exc)
            raise exc
        finally:
            cost_time = int((time.time() - start_time) * 1000)

            # 5. 推断所属模块与标题
            module_name = "基础平台"
            action_desc = "业务操作"
            for route_prefix, (m_name, a_name) in MODULE_MAP.items():
                if route_prefix in path:
                    module_name = m_name
                    action_desc = a_name
                    break

            business_type = METHOD_TYPE_MAP.get(request.method, "OTHER")
            title = f"{action_desc} [{request.method} {path}]"

            # 客户端 IP
            client_ip = request.client.host if request.client else "127.0.0.1"
            forwarded = request.headers.get("x-forwarded-for")
            if forwarded:
                client_ip = forwarded.split(",")[0].strip()

            # 6. 异步独立入库
            log_service.record_operation_log_sync(
                module=module_name,
                business_type=business_type,
                title=title,
                method=request.method,
                request_url=path,
                operator_id=operator_id,
                operator_name=operator_name,
                operator_dept=operator_dept,
                oper_ip=client_ip,
                oper_param=oper_param_str[:2000] if oper_param_str else None,
                json_result=json_result_str[:1000] if json_result_str else None,
                status=status,
                error_msg=error_msg,
                cost_time=cost_time
            )
