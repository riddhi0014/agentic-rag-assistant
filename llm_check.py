"""Quick check: can we reach the AI model with our key?"""

import sys

import requests

from project_mcp.config import ConfigError, get_gemini_api_key, get_gemini_model


def main() -> None:
    try:
        key = get_gemini_api_key()
    except ConfigError as error:
        sys.exit(str(error))

    model = get_gemini_model()
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key},
        json={"contents": [{"parts": [{"text": "Reply with one short greeting."}]}]},
        timeout=60,
    )
    if not response.ok:
        sys.exit(f"Gemini returned {response.status_code}: {response.text}")

    parts = response.json()["candidates"][0]["content"]["parts"]
    print(f"{model} says:", "".join(part.get("text", "") for part in parts))


if __name__ == "__main__":
    main()