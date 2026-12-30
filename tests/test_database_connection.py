import pytest

from database import connection


def test_normalize_database_url():
    assert connection.normalize_database_url(
        "postgres://user:pass@host:5432/db"
    ) == "postgresql+psycopg://user:pass@host:5432/db"
    assert connection.normalize_database_url(
        "postgresql://user:pass@host:5432/db"
    ) == "postgresql+psycopg://user:pass@host:5432/db"
    assert connection.normalize_database_url(
        "postgresql+psycopg://user:pass@host:5432/db"
    ) == "postgresql+psycopg://user:pass@host:5432/db"


def test_get_engine_requires_database_url(monkeypatch):
    connection.get_engine.cache_clear()
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(
        connection, "get_setting", lambda name, default=None: None
    )

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        connection.get_engine()

    connection.get_engine.cache_clear()


def test_check_connection_reports_failure(monkeypatch):
    def fail():
        raise RuntimeError("connection refused")

    monkeypatch.setattr(connection, "get_engine", fail)

    connected, error = connection.check_connection()

    assert connected is False
    assert "connection refused" in error
