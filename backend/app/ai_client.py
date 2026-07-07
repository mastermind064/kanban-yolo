import os
import ssl
import tempfile
import json
from pathlib import Path
from typing import Any

import certifi
import httpx
import truststore
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from .ai_operations import validate_ai_response_payload
from .board_data import BoardData
from .profile import PROFILE

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_CA_BUNDLE_PATHS = (
    Path("/app/data/openai-ca.pem"),
    PROJECT_ROOT / "data" / "openai-ca.pem",
)
OPENAI_MODEL = "gpt-5.4-mini"
_TRUSTSTORE_CONFIGURED = False


class AIConfigurationError(RuntimeError):
    pass


class AIClientError(RuntimeError):
    pass


AI_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "message": {"type": "string"},
        "operations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "create_card",
                            "update_card",
                            "move_card",
                            "rename_column",
                        ],
                    },
                    "cardId": {"type": ["string", "null"]},
                    "columnId": {"type": ["string", "null"]},
                    "targetColumnId": {"type": ["string", "null"]},
                    "targetIndex": {"type": ["integer", "null"]},
                    "title": {"type": ["string", "null"]},
                    "details": {"type": ["string", "null"]},
                },
                "required": [
                    "type",
                    "cardId",
                    "columnId",
                    "targetColumnId",
                    "targetIndex",
                    "title",
                    "details",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["message", "operations"],
    "additionalProperties": False,
}


def get_openai_api_key(env_path: Path = DEFAULT_ENV_PATH) -> str:
    if env_path.exists():
        load_dotenv(env_path, override=False)

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise AIConfigurationError("OPENAI_API_KEY is not configured")
    return api_key


def create_openai_client(api_key: str | None = None) -> OpenAI:
    configure_truststore()
    http_client = create_http_client()
    if http_client:
        return OpenAI(api_key=api_key or get_openai_api_key(), http_client=http_client)
    return OpenAI(api_key=api_key or get_openai_api_key())


def create_http_client() -> httpx.Client | None:
    ca_bundle = find_ca_bundle()
    if not ca_bundle:
        return None
    ssl_context = ssl.create_default_context(
        cafile=str(create_combined_ca_bundle(ca_bundle))
    )
    ssl_context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return httpx.Client(verify=ssl_context)


def find_ca_bundle() -> Path | None:
    for variable_name in (
        "OPENAI_CA_BUNDLE",
        "SSL_CERT_FILE",
        "REQUESTS_CA_BUNDLE",
        "NODE_EXTRA_CA_CERTS",
    ):
        value = os.environ.get(variable_name, "").strip()
        if value and Path(value).is_file():
            return Path(value)
    for ca_bundle_path in DEFAULT_CA_BUNDLE_PATHS:
        if ca_bundle_path.is_file():
            return ca_bundle_path
    return None


def create_combined_ca_bundle(extra_ca_bundle: Path) -> Path:
    combined_path = Path(tempfile.gettempdir()) / "pm-openai-ca-bundle.pem"
    certifi_bundle = Path(certifi.where()).read_text(encoding="utf-8")
    extra_bundle = extra_ca_bundle.read_text(encoding="utf-8")
    combined_path.write_text(
        f"{certifi_bundle.rstrip()}\n{extra_bundle.strip()}\n",
        encoding="utf-8",
    )
    return combined_path


def configure_truststore() -> None:
    global _TRUSTSTORE_CONFIGURED
    if not _TRUSTSTORE_CONFIGURED:
        truststore.inject_into_ssl()
        _TRUSTSTORE_CONFIGURED = True


def generate_ai_text(
    prompt: str,
    client: OpenAI | None = None,
    model: str = OPENAI_MODEL,
) -> str:
    clean_prompt = prompt.strip()
    if not clean_prompt:
        raise AIConfigurationError("Prompt is required")

    openai_client = client or create_openai_client()
    try:
        response = openai_client.responses.create(
            model=model,
            input=clean_prompt,
            store=False,
        )
    except OpenAIError as error:
        raise AIClientError("OpenAI request failed") from error

    output_text = getattr(response, "output_text", "").strip()
    if not output_text:
        raise AIClientError("OpenAI response did not include text output")
    return output_text


def generate_board_ai_response(
    board: BoardData,
    message: str,
    history: list[dict[str, str]],
    client: OpenAI | None = None,
    model: str = OPENAI_MODEL,
) -> dict[str, Any]:
    openai_client = client or create_openai_client()
    try:
        response = openai_client.responses.create(
            model=model,
            instructions=build_board_instructions(),
            input=json.dumps(
                {
                    "board": board,
                    "profile": PROFILE,
                    "message": message,
                    "history": history,
                },
                separators=(",", ":"),
            ),
            text={
                "format": {
                    "type": "json_schema",
                    "name": "board_ai_response",
                    "schema": AI_RESPONSE_SCHEMA,
                    "strict": True,
                }
            },
            store=False,
        )
    except OpenAIError as error:
        raise AIClientError("OpenAI request failed") from error

    output_text = getattr(response, "output_text", "").strip()
    if not output_text:
        raise AIClientError("OpenAI response did not include text output")

    try:
        payload = json.loads(output_text)
    except json.JSONDecodeError as error:
        raise AIClientError("OpenAI response was not valid JSON") from error

    return validate_ai_response_payload(payload, board)


def build_board_instructions() -> str:
    return (
        "You are an assistant for a local project management Kanban board. "
        "You can also answer questions about the provided read-only person "
        "profile. Answer briefly and propose board operations only when they "
        "are clearly requested. Never invent card or column ids. For "
        "create_card, use an existing columnId from the board and do not "
        "invent a cardId. For move_card, use an integer targetIndex when the "
        "user asks for a specific position; otherwise use null to append the "
        "card to the end of the target column. Supported operations are "
        "create_card, update_card, move_card, and rename_column only. Return "
        "no operations when the user only asks a question or asks about the "
        "profile."
    )
