from datetime import date, datetime, timedelta

from app.models.project import Project
from app.services.order_service import order_service


def test_job_gantt_schedule_logic(test_db):
    """验证作业号甘特图任务计算逻辑"""
    job = test_db.query(Project).filter(Project.job_no == "T26012").first()
    if not job:
        job = Project(
            project_no="PRJ-20260901-01",
            job_no="T26012",
            name="70MPa 超高压水压试验台",
            customer="中国航天科技集团",
            status="IN_PROGRESS",
            delivery_date=date.today() + timedelta(days=45),
            total_amount=1280000.0,
            is_deleted=False,
            created_at=datetime.utcnow() - timedelta(days=10)
        )
        test_db.add(job)
        test_db.commit()

    gantt_res = order_service.get_job_gantt_schedule(test_db, "T26012")
    assert "summary" in gantt_res
    assert "tasks" in gantt_res

    summary = gantt_res["summary"]
    assert summary["job_no"] == "T26012"
    assert summary["total_stages"] == 8
    assert summary["total_planned_days"] == 45
    assert 0 <= summary["overall_progress"] <= 100

    tasks = gantt_res["tasks"]
    assert len(tasks) == 8

    # 验证阶段 1
    t1 = tasks[0]
    assert t1["stage_no"] == 1
    assert t1["task_id"] == "STAGE_1_ORDER"
    assert t1["status"] == "COMPLETED"
    assert t1["progress"] == 100
    assert t1["is_milestone"] is True

    # 验证各阶段均有起止时间
    for t in tasks:
        assert t["planned_start"] is not None
        assert t["planned_end"] is not None
        assert t["planned_days"] > 0
        assert t["assignee"] is not None
        assert t["deliverable"] is not None


def test_job_gantt_api(client, admin_headers, test_db):
    """验证 GET /api/v1/erp/jobs/{job_no}/gantt 接口"""
    job = test_db.query(Project).filter(Project.job_no == "T26012").first()
    if not job:
        job = Project(
            project_no="PRJ-20260901-01",
            job_no="T26012",
            name="70MPa 超高压水压试验台",
            customer="中国航天科技集团",
            status="IN_PROGRESS",
            delivery_date=date.today() + timedelta(days=45),
            total_amount=1280000.0,
            is_deleted=False,
            created_at=datetime.utcnow() - timedelta(days=10)
        )
        test_db.add(job)
        test_db.commit()

    resp = client.get("/api/v1/erp/jobs/T26012/gantt", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    payload = data["data"]
    assert "summary" in payload
    assert len(payload["tasks"]) == 8


def test_projects_gantt_api(client, admin_headers):
    """验证 GET /api/v1/erp/projects/gantt 全局项目甘特图接口"""
    resp = client.get("/api/v1/erp/projects/gantt", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)
