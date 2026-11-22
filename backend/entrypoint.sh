#!/bin/sh
set -e

echo "[PLM Backend] Checking database schema status..."
DB_STATE=$(python -c "
from sqlalchemy import inspect, text
from app.core.database import engine
insp = inspect(engine)
tables = set(insp.get_table_names())
has_version = False
if 'alembic_version' in tables:
    with engine.connect() as conn:
        has_version = conn.execute(text('SELECT count(*) FROM alembic_version')).scalar() > 0
if has_version:
    print('MIGRATED')
elif 'mm_base_user' not in tables:
    print('EMPTY')
else:
    print('UNTRACKED')
")
echo "[PLM Backend] Database state: ${DB_STATE}"

if [ "$DB_STATE" = "EMPTY" ]; then
    echo "[PLM Backend] Fresh empty database detected. Bootstrapping schema from ORM models..."
    python -c "import app.models; from app.core.database import Base, engine; Base.metadata.create_all(bind=engine)"
    echo "[PLM Backend] Stamping Alembic revision to head..."
    alembic stamp head
elif [ "$DB_STATE" = "MIGRATED" ]; then
    echo "[PLM Backend] Existing Alembic-tracked database detected. Running alembic upgrade head..."
    alembic upgrade head
else
    echo "[PLM Backend] Existing database without alembic_version detected. Ensuring missing tables and stamping head..."
    python -c "import app.models; from app.core.database import Base, engine; Base.metadata.create_all(bind=engine)"
    alembic stamp head
fi

echo "[PLM Backend] Initializing seed data (if empty)..."
python init_data.py

echo "[PLM Backend] Starting Uvicorn..."
exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
