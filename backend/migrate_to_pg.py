import os
import sys

import psycopg2
from alembic.config import Config
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from alembic import command
from app.models.bom import BOMHeader, BOMItem
from app.models.material import Material
from app.models.organize import Organize, Position, Role, UserRole
from app.models.permission import Permission, RolePermission
from app.models.pressure_test import PressureTestRecord
from app.models.project import Project
from app.models.user import User
from app.models.work_order import WorkOrder, WorkReport

SQLITE_PATH = os.path.join(os.path.dirname(__file__), "plm_database.db")
PG_HOST = os.environ.get("PG_HOST", "localhost")
PG_PORT = int(os.environ.get("PG_PORT", 5432))
PG_USER = os.environ.get("PG_USER", "postgres")
PG_PASSWORD = os.environ.get("PG_PASSWORD", "postgres")
PG_DBNAME = "plm_system"

def ensure_database_exists():
    """确保 PostgreSQL 中 plm_system 数据库存在"""
    print(f"正在连接 PostgreSQL ({PG_HOST}:{PG_PORT})...")
    conn = psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        user=PG_USER,
        password=PG_PASSWORD,
        dbname="postgres"
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (PG_DBNAME,))
    exists = cursor.fetchone()
    if not exists:
        print(f"创建目标数据库: {PG_DBNAME} ...")
        cursor.execute(f'CREATE DATABASE "{PG_DBNAME}" ENCODING "UTF8";')
        print(f"数据库 {PG_DBNAME} 创建成功！")
    else:
        print(f"数据库 {PG_DBNAME} 已就绪。")
    cursor.close()
    conn.close()

def run_alembic_migrations(pg_url: str):
    """使用 Alembic 运行全量数据库结构迁移 (替代 Base.metadata.create_all)"""
    print("\n正在通过 Alembic 应用最新的数据库迁移版本 (alembic upgrade head)...")
    alembic_ini_path = os.path.join(os.path.dirname(__file__), "alembic.ini")
    alembic_cfg = Config(alembic_ini_path)
    alembic_cfg.set_main_option("sqlalchemy.url", pg_url)
    command.upgrade(alembic_cfg, "head")
    print("Alembic 数据库迁移执行完毕！")

def migrate_data():
    """使用 Alembic 结构迁移 + ORM 数据泵安全迁移数据"""
    ensure_database_exists()

    sqlite_url = f"sqlite:///{SQLITE_PATH}"
    pg_url = f"postgresql://{PG_USER}:{PG_PASSWORD}@{PG_HOST}:{PG_PORT}/{PG_DBNAME}"

    # 1. 运行 Alembic 迁移创建并更新所有物理表结构
    run_alembic_migrations(pg_url)

    if not os.path.exists(SQLITE_PATH):
        print("未找到本地旧版 SQLite 数据库文件，无需搬迁历史数据。")
        return

    sqlite_engine = create_engine(sqlite_url)
    pg_engine = create_engine(pg_url)

    SqliteSession = sessionmaker(bind=sqlite_engine)
    PgSession = sessionmaker(bind=pg_engine)

    sqlite_db = SqliteSession()
    pg_db = PgSession()

    models = [
        Organize,
        Position,
        Role,
        User,
        UserRole,
        Permission,
        RolePermission,
        Material,
        BOMHeader,
        BOMItem,
        Project,
        WorkOrder,
        WorkReport,
        PressureTestRecord
    ]

    print("\n开始从 SQLite 同步数据至 PostgreSQL (标准 mm_* 体系)...")
    try:
        for model in models:
            records = sqlite_db.query(model).all()
            if not records:
                print(f" - [{model.__tablename__:<24}]: 0 条数据")
                continue

            for r in records:
                data = {c.name: getattr(r, c.name) for c in model.__table__.columns}
                for c in model.__table__.columns:
                    if str(c.type) == 'BOOLEAN' and c.name in data and data[c.name] is not None:
                        data[c.name] = bool(data[c.name])

                new_obj = model(**data)
                pg_db.merge(new_obj)

            pg_db.commit()

            # 重置自增序列 Sequence ID
            with pg_engine.connect() as conn:
                try:
                    seq_query = text(
                        f"SELECT setval(pg_get_serial_sequence('{model.__tablename__}', 'id'), "
                        f"COALESCE(MAX(id), 1)) FROM \"{model.__tablename__}\";"
                    )
                    conn.execute(seq_query)
                    conn.commit()
                except Exception:
                    pass

            print(f" - [{model.__tablename__:<24}]: 成功迁移 {len(records)} 条数据 [OK]")

        print("\n所有历史数据迁移完成！PostgreSQL 数据库已就绪！")
    except Exception as e:
        pg_db.rollback()
        raise e
    finally:
        sqlite_db.close()
        pg_db.close()

if __name__ == "__main__":
    try:
        migrate_data()
    except Exception as e:
        print(f"\n迁移执行异常: {e}")
        sys.exit(1)
