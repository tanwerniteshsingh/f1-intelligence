import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5-coder:3b"


def generate_response(messages):
    payload = {
    "model": MODEL,
    "messages": messages,
    "stream": False,
    "options": {
        "temperature": 0
    }
}

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    return response.json()["message"]["content"]