from app.chatbot import sql_generator


def test_extract_sql_strips_markdown_fence():
    response = "```sql\nSELECT d.given_name FROM drivers d;\n```"
    assert sql_generator.extract_sql(response) == (
        "SELECT d.given_name FROM drivers d;"
    )


def test_extract_sql_strips_leading_explanation():
    response = "Here is the query you asked for:\nSELECT * FROM races;"
    assert sql_generator.extract_sql(response) == "SELECT * FROM races;"


def test_generate_sql_uses_model_output_and_prompt(monkeypatch):
    captured = {}

    def fake_generate(messages):
        captured["messages"] = messages
        return "```sql\nSELECT r.season FROM races r;\n```"

    monkeypatch.setattr(sql_generator, "generate_response", fake_generate)

    result = sql_generator.generate_sql("How many races?")

    assert result == "SELECT r.season FROM races r;"
    assert captured["messages"][0]["role"] == "user"
    prompt = captured["messages"][0]["content"]
    assert "How many races?" in prompt
    assert "TABLE: races" in prompt
