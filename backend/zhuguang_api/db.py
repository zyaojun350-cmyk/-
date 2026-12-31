"""PostgreSQL 连接与幂等建表。"""
from psycopg import connect
from psycopg.rows import dict_row

from .config import DB, SCHEMA_PATH


def db():
    return connect(DB, row_factory=dict_row)


def init_schema():
    """执行幂等的 schema.sql，让 Render/Neon 等托管数据库无需手动建表。"""
    if not SCHEMA_PATH.exists():
        print("Schema file not found:", SCHEMA_PATH)
        return
    statements = [s.strip() for s in SCHEMA_PATH.read_text(encoding="utf-8").split(";") if s.strip()]
    # 扩展单独用自动提交连接执行；部分托管平台可能不允许普通连接创建扩展，失败不影响建表。
    for stmt in [s for s in statements if s.upper().startswith("CREATE EXTENSION")]:
        try:
            with connect(DB, autocommit=True) as ext_conn:
                ext_conn.execute(stmt)
        except Exception as e:
            print("Extension skipped:", stmt, "->", str(e))
    with db() as conn:
        for stmt in statements:
            if stmt.upper().startswith("CREATE EXTENSION"):
                continue
            conn.execute(stmt)
