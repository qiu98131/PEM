"""导出 FastAPI OpenAPI Schema，供前端 `npm run api:gen` 使用。

仅生成接口契约，不连接数据库。缺失环境变量时写入占位值，避免 Settings 校验阻断导出。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
FRONTEND_SPEC = REPO_ROOT / "frontend" / "openapi.json"

_PLACEHOLDER_ENV = {
    "SECRET_KEY": "openapi-export-placeholder-key-32ch",
    "DATABASE_URL": "postgresql+psycopg2://openapi:openapi@127.0.0.1:5432/openapi_export",
    "DINGTALK_APP_KEY": "openapi-export",
    "DINGTALK_APP_SECRET": "openapi-export",
    "DINGTALK_AGENT_ID": "0",
    "DINGTALK_CORP_ID": "openapi-export",
}


def _ensure_placeholder_env() -> None:
    for key, value in _PLACEHOLDER_ENV.items():
        os.environ.setdefault(key, value)


def main() -> int:
    _ensure_placeholder_env()
    if str(BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(BACKEND_ROOT))

    from main import app  # noqa: E402

    schema = app.openapi()
    FRONTEND_SPEC.parent.mkdir(parents=True, exist_ok=True)
    FRONTEND_SPEC.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    path_count = len(schema.get("paths") or {})
    print(f"OpenAPI 已写入 {FRONTEND_SPEC} （{path_count} 条路径）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
