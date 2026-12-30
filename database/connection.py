from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from app.config import get_setting

load_dotenv()


def normalize_database_url(url):
    """Normalize URLs supplied by hosting providers for SQLAlchemy + psycopg."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@lru_cache(maxsize=1)
def get_engine():
    database_url = get_setting("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set it in your environment "
            "or .env file."
        )

    return create_engine(
        normalize_database_url(database_url),
        pool_pre_ping=True,
        pool_recycle=1800,
        pool_size=int(get_setting("DB_POOL_SIZE", "5")),
        max_overflow=int(get_setting("DB_MAX_OVERFLOW", "10")),
        connect_args={"connect_timeout": 10},
    )


def check_connection():
    """Return (is_connected, error_message) without raising."""
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, None
    except Exception as error:
        return False, str(error)


if __name__ == "__main__":
    with get_engine().connect() as connection:
        print("Database connection successful!")

        result = connection.exec_driver_sql(
            "SELECT COUNT(*) FROM races"
        )

        print("Total races:", result.scalar())
