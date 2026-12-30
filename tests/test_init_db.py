from pathlib import Path

from database.init_db import split_sql_statements

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_split_sql_statements_schema():
    sql = (PROJECT_ROOT / "database" / "schema.sql").read_text()
    statements = split_sql_statements(sql)
    assert len(statements) == 8
    assert all(statement.upper().startswith("CREATE TABLE") for statement in statements)


def test_split_sql_statements_views():
    views = sorted((PROJECT_ROOT / "analytics" / "views").glob("*.sql"))
    assert views
    for path in views:
        statements = split_sql_statements(path.read_text())
        assert len(statements) == 1
        assert statements[0].upper().startswith("CREATE OR REPLACE VIEW")
