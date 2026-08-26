import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from app.models.user import User
from app.models.material import Material
from app.models.bom import BOMHeader, BOMItem
from app.models.project import Project
from app.models.work_order import WorkOrder, WorkReport
from app.models.pressure_test import PressureTestRecord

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

def migrate_data():
    """使用 SQLAlchemy ORM 智能迁移所有数据与类型转换"""
    ensure_database_exists()

    sqlite_url = f"sqlite:///{SQLITE_PATH}"
    pg_url = f"postgresql://{PG_USER}:{PG_PASSWORD}@{PG_HOST}:{PG_PORT}/{PG_DBNAME}"

    sqlite_engine = create_engine(sqlite_url)
    pg_engine = create_engine(pg_url)

    print("\n正在初始化 PostgreSQL 8 张核心数据表结构...")
    Base.metadata.create_all(bind=pg_engine)
    print("表结构生成完成！")

    if not os.path.exists(SQLITE_PATH):
        print("未找到本地 SQLite 文件，跳过旧数据导入。")
        return

    SqliteSession = sessionmaker(bind=sqlite_engine)
    PgSession = sessionmaker(bind=pg_engine)

    sqlite_db = SqliteSession()
    pg_db = PgSession()

    models = [
        User,
        Material,
        BOMHeader,
        BOMItem,
        Project,
        WorkOrder,
        WorkReport,
        PressureTestRecord
    ]

    print("\n开始从 SQLite 同步数据至 PostgreSQL...")
    try:
        # 先清空目标表以支持重复幂等迁移
        with pg_engine.connect() as conn:
            for m in reversed(models):
                conn.execute(text(f'TRUNCATE TABLE "{m.__tablename__}" CASCADE;'))
            conn.commit()

        for model in models:
            records = sqlite_db.query(model).all()
            if not records:
                print(f" - [{model.__tablename__:<16}]: 0 条数据")
                continue

            for r in records:
                # 提取对象字典
                data = {c.name: getattr(r, c.name) for c in model.__table__.columns}
                
                # 自动转换布尔值
                for c in model.__table__.columns:
                    if str(c.type) == 'BOOLEAN' and c.name in data and data[c.name] is not None:
                        data[c.name] = bool(data[c.name])
                
                new_obj = model(**data)
                pg_db.add(new_obj)
            
            pg_db.commit()

            # 重置自增序列 Sequence ID
            with pg_engine.connect() as conn:
                try:
                    seq_query = text(f"SELECT setval(pg_get_serial_sequence('{model.__tablename__}', 'id'), COALESCE(MAX(id), 1)) FROM \"{model.__tablename__}\";")
                    conn.execute(seq_query)
                    conn.commit()
                except Exception:
                    pass

            print(f" - [{model.__tablename__:<16}]: 成功迁移 {len(records)} 条数据 [OK]")

        print("\n所有数据迁移完成！PostgreSQL 数据库已就绪！")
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
        print(f"\n迁移失败: {e}")
        sys.exit(1)