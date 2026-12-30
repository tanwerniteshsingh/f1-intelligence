from pathlib import Path

from dotenv import load_dotenv

from database.connection import get_engine

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def split_sql_statements(sql):
    """Split a SQL file into individual statements for psycopg execution."""
    statements = []
    buffer = []

    for line in sql.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            statement = "\n".join(buffer).strip().rstrip(";").strip()
            if statement:
                statements.append(statement)
            buffer = []

    remainder = "\n".join(buffer).strip().rstrip(";").strip()
    if remainder:
        statements.append(remainder)

    return statements


def init_db():
    sql_files = [PROJECT_ROOT / "database" / "schema.sql"]
    sql_files.extend(sorted((PROJECT_ROOT / "analytics" / "views").glob("*.sql")))

    engine = get_engine()

    for path in sql_files:
        sql = path.read_text(encoding="utf-8")
        statements = split_sql_statements(sql)

        with engine.begin() as connection:
            for statement in statements:
                connection.exec_driver_sql(statement)

        print(f"Applied {path.relative_to(PROJECT_ROOT)}")

    print("Database schema and views are ready.")


if __name__ == "__main__":
    init_db()
