import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai_client import (
    AIClientError,
    AIConfigurationError,
    OPENAI_MODEL,
    generate_ai_text,
)


def main() -> None:
    try:
        answer = generate_ai_text("What is 2+2? Reply with only the number.")
    except (AIClientError, AIConfigurationError) as error:
        raise SystemExit(f"AI smoke failed: {error}") from error

    if "4" not in answer:
        raise SystemExit("AI smoke failed: unexpected answer")

    print(f"AI smoke passed with {OPENAI_MODEL}: {answer}")


if __name__ == "__main__":
    main()
