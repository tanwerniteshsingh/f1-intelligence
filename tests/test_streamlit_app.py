from pathlib import Path

from streamlit.testing.v1 import AppTest

import app.pages.ai_race_engineer as ai_page

APP_PATH = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def test_app_renders_gracefully_without_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(
        "database.connection.get_setting", lambda name, default=None: None
    )

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()

    assert len(at.exception) == 0
    sidebar_text = " ".join(markdown.value for markdown in at.sidebar.markdown)
    assert "DATABASE OFFLINE" in sidebar_text
    assert any("Database is not configured" in error.value for error in at.error)


def test_ai_race_engineer_chat_flow(monkeypatch):
    def fake_ask(question):
        return {
            "success": True,
            "answer": f"Answer for: {question}",
            "sql": "SELECT 1;",
            "data": [],
        }

    monkeypatch.setattr(ai_page, "ask_f1_question", fake_ask)

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    at.sidebar.radio[0].set_value("AI Race Engineer").run()
    at.chat_input[0].set_value("Who won?").run()

    assert len(at.exception) == 0
    rendered = " ".join(markdown.value for markdown in at.markdown)
    assert "Answer for: Who won?" in rendered
    assert any("SELECT 1;" in block.value for block in at.code)
