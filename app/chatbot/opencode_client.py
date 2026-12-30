import uuid

import requests
from dotenv import load_dotenv

from app.config import get_setting

load_dotenv()

# OpenCode Go exposes OpenAI-compatible Chat Completions.
# See https://opencode.ai/docs/console/go/ and
# https://opencode.ai/docs/console/api/inference/
DEFAULT_BASE_URL = "https://opencode.ai/inference/go"
DEFAULT_MODEL = "deepseek-v4.1-flash"
USER_AGENT = "f1-intelligence/1.0"

# Go requires a stable session ID per conversation.
SESSION_ID = str(uuid.uuid4())


def _get_config():
    api_key = get_setting("OPENCODE_API_KEY")
    base_url = get_setting("OPENCODE_BASE_URL", DEFAULT_BASE_URL)
    model = get_setting("OPENCODE_MODEL", DEFAULT_MODEL)
    url = f"{base_url.rstrip('/')}/openai/v1/chat/completions"
    return api_key, url, model


# Kept as module attributes for backwards compatibility and easy inspection.
OPENCODE_API_KEY = get_setting("OPENCODE_API_KEY")
OPENCODE_URL = (
    f"{get_setting('OPENCODE_BASE_URL', DEFAULT_BASE_URL).rstrip('/')}"
    "/openai/v1/chat/completions"
)
MODEL = get_setting("OPENCODE_MODEL", DEFAULT_MODEL)


def generate_response(messages):
    api_key, url, model = _get_config()

    if not api_key:
        raise RuntimeError(
            "OPENCODE_API_KEY is not set. Add it to your .env file or "
            "deployment environment variables."
        )

    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "stream": False,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
        "x-opencode-session": SESSION_ID,
    }

    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=120,
    )

    if not response.ok:
        detail = response.text
        try:
            body = response.json()
            detail = (
                body.get("error", {}).get("message")
                if isinstance(body.get("error"), dict)
                else body.get("error") or body.get("message") or detail
            )
        except ValueError:
            pass
        raise RuntimeError(
            f"OpenCode API request failed ({response.status_code}): {detail}"
        )

    data = response.json()
    content = data["choices"][0]["message"].get("content")

    if content is None:
        raise RuntimeError("OpenCode API returned an empty response.")

    return content.strip()
