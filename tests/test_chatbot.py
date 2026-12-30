import contextlib

import pytest

from app.chatbot import chatbot


def test_ask_f1_question_success(monkeypatch):
    monkeypatch.setattr(
        chatbot, "generate_sql", lambda question: "SELECT 1 FROM races;"
    )
    monkeypatch.setattr(
        chatbot,
        "execute_sql",
        lambda sql: {"success": True, "data": [{"driver": "A", "points": 10}]},
    )
    monkeypatch.setattr(
        chatbot, "generate_response", lambda messages: "A scored 10 points."
    )

    result = chatbot.ask_f1_question("Who scored 10 points?")

    assert result["success"] is True
    assert result["answer"] == "A scored 10 points."
    assert result["sql"] == "SELECT 1 FROM races;"
    assert result["data"] == [{"driver": "A", "points": 10}]


def test_ask_f1_question_handles_sql_generation_failure(monkeypatch):
    def fail(question):
        raise RuntimeError("model down")

    monkeypatch.setattr(chatbot, "generate_sql", fail)

    result = chatbot.ask_f1_question("Who won?")

    assert result["success"] is False
    assert "SQL" in result["error"]


def test_ask_f1_question_handles_execution_failure(monkeypatch):
    monkeypatch.setattr(chatbot, "generate_sql", lambda question: "SELECT 1;")
    monkeypatch.setattr(
        chatbot,
        "execute_sql",
        lambda sql: {"success": False, "error": "bad query"},
    )

    result = chatbot.ask_f1_question("Who won?")

    assert result["success"] is False
    assert result["error"] == "bad query"
    assert result["sql"] == "SELECT 1;"


def test_ask_f1_question_handles_empty_results(monkeypatch):
    monkeypatch.setattr(
        chatbot, "generate_sql", lambda question: "SELECT * FROM laps l;"
    )
    monkeypatch.setattr(
        chatbot, "execute_sql", lambda sql: {"success": True, "data": []}
    )

    def should_not_be_called(messages):
        raise AssertionError("LLM should not be called for empty data")

    monkeypatch.setattr(chatbot, "generate_response", should_not_be_called)

    result = chatbot.ask_f1_question("Fastest lap?")

    assert result["success"] is True
    assert result["data"] == []
    assert "couldn't find" in result["answer"]
    assert "2023 onwards" in result["answer"]


def test_ask_f1_question_handles_answer_generation_failure(monkeypatch):
    monkeypatch.setattr(chatbot, "generate_sql", lambda question: "SELECT 1;")
    monkeypatch.setattr(
        chatbot,
        "execute_sql",
        lambda sql: {"success": True, "data": [{"x": 1}]},
    )

    def fail(messages):
        raise RuntimeError("llm down")

    monkeypatch.setattr(chatbot, "generate_response", fail)

    result = chatbot.ask_f1_question("Who won?")

    assert result["success"] is False
    assert result["data"] == [{"x": 1}]


def test_execute_sql_rejects_invalid_sql_without_database():
    result = chatbot.execute_sql("DROP TABLE races;")
    assert result["success"] is False


def test_execute_sql_enforces_row_cap(monkeypatch):
    rows = [{"driver_id": str(index)} for index in range(201)]

    class FakeMappings:
        def fetchmany(self, count):
            return rows[:count]

    class FakeResult:
        def mappings(self):
            return FakeMappings()

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def begin(self):
            return contextlib.nullcontext()

        def exec_driver_sql(self, query):
            return None

        def execute(self, query):
            return FakeResult()

    class FakeEngine:
        def connect(self):
            return FakeConnection()

    monkeypatch.setattr(chatbot, "get_engine", lambda: FakeEngine())

    result = chatbot.execute_sql("SELECT d.driver_id FROM drivers d;")

    assert result["success"] is False
    assert "too many rows" in result["error"].lower()


def test_execute_sql_returns_rows(monkeypatch):
    class FakeMappings:
        def fetchmany(self, count):
            return [{"driver_id": "max_verstappen"}]

    class FakeResult:
        def mappings(self):
            return FakeMappings()

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def begin(self):
            return contextlib.nullcontext()

        def exec_driver_sql(self, query):
            return None

        def execute(self, query):
            return FakeResult()

    class FakeEngine:
        def connect(self):
            return FakeConnection()

    monkeypatch.setattr(chatbot, "get_engine", lambda: FakeEngine())

    result = chatbot.execute_sql("SELECT d.driver_id FROM drivers d;")

    assert result["success"] is True
    assert result["data"] == [{"driver_id": "max_verstappen"}]
