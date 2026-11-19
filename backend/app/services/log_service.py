import json
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.log import LoginLog, OperationLog
from app.models.user import User


class LogService:
    @staticmethod
    def _cleanup_and_backfill_auth_logs(db: Session):
        """
        清理历史误记的匿名操作日志，并将历史实名钉钉免登记录归档至 LoginLog 登录日志表（软删除原误记项）
        """
        try:
            # 1. 查找历史误记在 OperationLog 中的实名钉钉登录记录，幂等回填到 LoginLog
            real_dd_logs = db.query(OperationLog).filter(
                OperationLog.request_url == "/api/v1/auth/dingtalk-login",
                OperationLog.operator_id.isnot(None),
                OperationLog.operator_name != "匿名用户",
                OperationLog.is_deleted == False
            ).all()

            if real_dd_logs:
                user_ids = {item.operator_id for item in real_dd_logs if item.operator_id}
                users_map = {
                    u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()
                } if user_ids else {}

                for item in real_dd_logs:
                    u = users_map.get(item.operator_id)
                    username = u.username if u else str(item.operator_id)
                    real_name = u.name if u else item.operator_name
                    target_time = item.oper_time or item.created_at or datetime.now()

                    exists = db.query(LoginLog).filter(
                        LoginLog.username == username,
                        LoginLog.login_time == target_time,
                        LoginLog.is_deleted == False
                    ).first()
                    if not exists:
                        login_type = "DINGTALK_JSAPI"
                        if item.oper_param:
                            try:
                                param_obj = json.loads(item.oper_param)
                                if param_obj.get("auth_type") == "oauth":
                                    login_type = "DINGTALK_QR"
                            except Exception:
                                pass

                        login_entry = LoginLog(
                            username=username,
                            user_name=real_name,
                            login_type=login_type,
                            ip_address=item.oper_ip or "127.0.0.1",
                            login_location=item.oper_location or "局域网内网",
                            browser="钉钉客户端 (DingTalk)" if login_type == "DINGTALK_JSAPI" else "Web Browser",
                            os="Windows",
                            status=item.status,
                            msg="钉钉端内实名免登成功" if login_type == "DINGTALK_JSAPI" else "钉钉扫码安全登录成功",
                            login_time=target_time
                        )
                        db.add(login_entry)
                    item.is_deleted = True

            # 2. 软删除 OperationLog 中历史遗留的“匿名用户”记录与登录端点重复记录
            anon_or_auth_count = db.query(OperationLog).filter(
                OperationLog.is_deleted == False,
                (OperationLog.operator_name == "匿名用户") |
                (OperationLog.request_url.in_(["/api/v1/auth/login", "/api/v1/auth/dingtalk-login"]))
            ).update({OperationLog.is_deleted: True}, synchronize_session=False)

            if real_dd_logs or anon_or_auth_count:
                db.commit()
        except Exception as e:
            db.rollback()
            print(f"[LogService] 归档与清理匿名日志异常: {e}")

    # ==================== 1. 操作日志服务 ====================
    @staticmethod
    def record_operation_log_sync(
        module: str,
        business_type: str,
        title: str,
        method: str,
        request_url: str,
        operator_id: Optional[int] = None,
        operator_name: Optional[str] = None,
        operator_dept: Optional[str] = None,
        oper_ip: Optional[str] = None,
        oper_param: Optional[str] = None,
        json_result: Optional[str] = None,
        status: int = 1,
        error_msg: Optional[str] = None,
        cost_time: int = 0
    ):
        """独立事务同步/异步记录操作日志（防止主业务事务回滚影响日志入库，禁止记录匿名用户）"""
        if not operator_name or operator_name == "匿名用户":
            return
        db = SessionLocal()
        try:
            log_item = OperationLog(
                module=module,
                business_type=business_type,
                title=title,
                method=method,
                request_url=request_url,
                operator_id=operator_id,
                operator_name=operator_name,
                operator_dept=operator_dept,
                oper_ip=oper_ip,
                oper_location="局域网内网",
                oper_param=oper_param,
                json_result=json_result,
                status=status,
                error_msg=error_msg,
                cost_time=cost_time,
                oper_time=datetime.now()
            )
            db.add(log_item)
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"[LogService] 写入操作日志失败: {e}")
        finally:
            db.close()

    @staticmethod
    def get_operations_page(
        db: Session,
        page: int = 1,
        size: int = 20,
        module: Optional[str] = None,
        business_type: Optional[str] = None,
        status: Optional[int] = None,
        operator_name: Optional[str] = None,
        keyword: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """多维分页查询业务操作日志"""
        LogService._cleanup_and_backfill_auth_logs(db)
        query = db.query(OperationLog).filter(
            OperationLog.is_deleted == False,
            OperationLog.operator_name != "匿名用户"
        )

        if module:
            query = query.filter(OperationLog.module == module.strip())
        if business_type:
            query = query.filter(OperationLog.business_type == business_type.strip())
        if status is not None:
            query = query.filter(OperationLog.status == status)
        if operator_name:
            query = query.filter(OperationLog.operator_name.ilike(f"%{operator_name.strip()}%"))
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                (OperationLog.title.ilike(kw)) |
                (OperationLog.request_url.ilike(kw)) |
                (OperationLog.operator_name.ilike(kw)) |
                (OperationLog.oper_ip.ilike(kw))
            )
        if start_time:
            query = query.filter(OperationLog.oper_time >= start_time)
        if end_time:
            query = query.filter(OperationLog.oper_time <= end_time)

        total = query.count()
        items = query.order_by(OperationLog.oper_time.desc(), OperationLog.id.desc()).offset((page - 1) * size).limit(size).all()

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def get_operation_by_id(db: Session, log_id: int) -> OperationLog:
        """获取操作日志详情"""
        item = db.query(OperationLog).filter(OperationLog.id == log_id, OperationLog.is_deleted == False).first()
        if not item:
            raise ValueError("操作日志不存在或已被删除")
        return item

    @staticmethod
    def batch_delete_operations(db: Session, log_ids: List[int]) -> int:
        """批量软删除操作日志"""
        rows = db.query(OperationLog).filter(
            OperationLog.id.in_(log_ids),
            OperationLog.is_deleted == False
        ).update({OperationLog.is_deleted: True}, synchronize_session=False)
        db.commit()
        return rows

    @staticmethod
    def clear_operations(db: Session) -> int:
        """一键清空所有操作日志"""
        rows = db.query(OperationLog).filter(OperationLog.is_deleted == False).update(
            {OperationLog.is_deleted: True}, synchronize_session=False
        )
        db.commit()
        return rows

    # ==================== 2. 登录日志服务 ====================
    @staticmethod
    def record_login_log_sync(
        username: str,
        user_name: Optional[str] = None,
        login_type: str = "PASSWORD",
        ip_address: Optional[str] = None,
        browser: Optional[str] = None,
        os: Optional[str] = None,
        status: int = 1,
        msg: Optional[str] = None
    ):
        """记录系统登录与安全日志"""
        db = SessionLocal()
        try:
            log_item = LoginLog(
                username=username,
                user_name=user_name,
                login_type=login_type,
                ip_address=ip_address,
                login_location="局域网内网",
                browser=browser,
                os=os,
                status=status,
                msg=msg,
                login_time=datetime.now()
            )
            db.add(log_item)
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"[LogService] 写入登录日志失败: {e}")
        finally:
            db.close()

    @staticmethod
    def get_logins_page(
        db: Session,
        page: int = 1,
        size: int = 20,
        username: Optional[str] = None,
        login_type: Optional[str] = None,
        status: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """分页查询登录与安全审计日志"""
        LogService._cleanup_and_backfill_auth_logs(db)
        query = db.query(LoginLog).filter(LoginLog.is_deleted == False)

        if username:
            query = query.filter(
                (LoginLog.username.ilike(f"%{username.strip()}%")) |
                (LoginLog.user_name.ilike(f"%{username.strip()}%"))
            )
        if login_type:
            query = query.filter(LoginLog.login_type == login_type.strip())
        if status is not None:
            query = query.filter(LoginLog.status == status)
        if start_time:
            query = query.filter(LoginLog.login_time >= start_time)
        if end_time:
            query = query.filter(LoginLog.login_time <= end_time)

        total = query.count()
        items = query.order_by(LoginLog.login_time.desc(), LoginLog.id.desc()).offset((page - 1) * size).limit(size).all()

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def batch_delete_logins(db: Session, log_ids: List[int]) -> int:
        """批量软删除登录日志"""
        rows = db.query(LoginLog).filter(
            LoginLog.id.in_(log_ids),
            LoginLog.is_deleted == False
        ).update({LoginLog.is_deleted: True}, synchronize_session=False)
        db.commit()
        return rows

    @staticmethod
    def clear_logins(db: Session) -> int:
        """一键清空登录日志"""
        rows = db.query(LoginLog).filter(LoginLog.is_deleted == False).update(
            {LoginLog.is_deleted: True}, synchronize_session=False
        )
        db.commit()
        return rows

    # ==================== 3. 统计看板汇总 ====================
    @staticmethod
    def get_log_stats(db: Session) -> Dict[str, Any]:
        """获取今日日志指标概览"""
        LogService._cleanup_and_backfill_auth_logs(db)
        today_start = datetime.combine(date.today(), datetime.min.time())
        today_end = today_start + timedelta(days=1)

        # 1. 今日操作日志总量与成功率
        today_oper_q = db.query(OperationLog).filter(
            OperationLog.oper_time >= today_start,
            OperationLog.oper_time < today_end,
            OperationLog.operator_name != "匿名用户",
            OperationLog.is_deleted == False
        )
        today_oper_count = today_oper_q.count()
        today_success_count = today_oper_q.filter(OperationLog.status == 1).count()
        today_error_count = today_oper_count - today_success_count
        success_rate = round((today_success_count / today_oper_count * 100), 1) if today_oper_count > 0 else 100.0

        # 2. 平均耗时
        avg_cost = db.query(func.avg(OperationLog.cost_time)).filter(
            OperationLog.oper_time >= today_start,
            OperationLog.oper_time < today_end,
            OperationLog.operator_name != "匿名用户",
            OperationLog.is_deleted == False
        ).scalar() or 0.0

        # 3. 今日登录人次
        today_login_count = db.query(LoginLog).filter(
            LoginLog.login_time >= today_start,
            LoginLog.login_time < today_end,
            LoginLog.is_deleted == False
        ).count()

        return {
            "today_oper_count": today_oper_count,
            "today_oper_success_rate": success_rate,
            "today_error_count": today_error_count,
            "avg_cost_time_ms": round(float(avg_cost), 1),
            "today_login_count": today_login_count
        }


log_service = LogService()
