from types import SimpleNamespace

import pytest

from app.ai_client import (
    AIClientError,
    AIConfigurationError,
    OPENAI_MODEL,
    create_combined_ca_bundle,
    find_ca_bundle,
    generate_board_ai_response,
    generate_ai_text,
    get_openai_api_key,
)
from app.database import get_or_create_board


class FakeResponses:
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text
        self.kwargs = {}

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(output_text=self.output_text)


class FakeClient:
    def __init__(self, output_text: str = "4") -> None:
        self.responses = FakeResponses(output_text)


def test_get_openai_api_key_reads_env_file(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    env_path = tmp_path / ".env"
    env_path.write_text("OPENAI_API_KEY=test-key\n", encoding="utf-8")

    assert get_openai_api_key(env_path) == "test-key"


def test_get_openai_api_key_requires_key(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(AIConfigurationError, match="OPENAI_API_KEY"):
        get_openai_api_key(tmp_path / "missing.env")


def test_find_ca_bundle_uses_existing_env_path(tmp_path, monkeypatch) -> None:
    ca_bundle = tmp_path / "ca.pem"
    ca_bundle.write_text("test certificate", encoding="utf-8")
    monkeypatch.setenv("OPENAI_CA_BUNDLE", str(ca_bundle))

    assert find_ca_bundle() == ca_bundle


def test_find_ca_bundle_uses_default_data_path(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_CA_BUNDLE", raising=False)
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    monkeypatch.delenv("NODE_EXTRA_CA_CERTS", raising=False)
    ca_bundle = tmp_path / "openai-ca.pem"
    ca_bundle.write_text("test certificate", encoding="utf-8")
    monkeypatch.setattr("app.ai_client.DEFAULT_CA_BUNDLE_PATHS", (ca_bundle,))

    assert find_ca_bundle() == ca_bundle


def test_create_combined_ca_bundle_includes_extra_ca(tmp_path) -> None:
    ca_bundle = tmp_path / "ca.pem"
    ca_bundle.write_text("EXTRA TEST CERTIFICATE", encoding="utf-8")

    combined_bundle = create_combined_ca_bundle(ca_bundle)

    assert "EXTRA TEST CERTIFICATE" in combined_bundle.read_text(encoding="utf-8")


def test_generate_ai_text_calls_responses_api() -> None:
    client = FakeClient("4")

    assert generate_ai_text("  What is 2+2?  ", client=client) == "4"
    assert client.responses.kwargs == {
        "model": OPENAI_MODEL,
        "input": "What is 2+2?",
        "store": False,
    }


def test_generate_ai_text_requires_prompt() -> None:
    with pytest.raises(AIConfigurationError, match="Prompt"):
        generate_ai_text(" ", client=FakeClient())


def test_generate_ai_text_requires_output_text() -> None:
    with pytest.raises(AIClientError, match="text output"):
        generate_ai_text("What is 2+2?", client=FakeClient(""))


def test_generate_board_ai_response_sends_profile_context() -> None:
    client = FakeClient('{"message":"Yoyok is the profile name.","operations":[]}')
    board = get_or_create_board()

    response = generate_board_ai_response(
        board,
        "Siapa nama profile ini?",
        [{"role": "user", "content": "Halo"}],
        client=client,
    )

    assert response == {
        "message": "Yoyok is the profile name.",
        "operations": [],
    }
    request_payload = client.responses.kwargs
    assert request_payload["model"] == OPENAI_MODEL
    assert "profile" in request_payload["input"]
    assert "yoyok tri wahyono" in request_payload["input"]
    assert "create_card" in request_payload["instructions"]
