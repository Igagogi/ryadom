from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from groq import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel

from app.ai.base import LLMProviderError
from app.ai.groq_provider import GroqProvider


class ExampleResponse(BaseModel):
    result: str


def make_provider():
    client = Mock()
    client.chat.completions.create = AsyncMock()

    with patch("app.ai.groq_provider.AsyncGroq", return_value=client):
        provider = GroqProvider(
            api_key="test-key",
            model="qwen/qwen3.8-27b",
        )

    return provider, client


@pytest.mark.anyio
@pytest.mark.parametrize(
    "error",
    [
        APIError("API error", request=Mock(), body=None),
        APIConnectionError(request=Mock()),
        APITimeoutError(request=Mock()),
    ],
    ids=["api-error", "connection-error", "timeout"],
)
async def test_groq_api_errors_are_converted(error):
    provider, client = make_provider()
    client.chat.completions.create.side_effect = error

    with pytest.raises(LLMProviderError):
        await provider.generate("system", "user", ExampleResponse)


@pytest.mark.anyio
async def test_finish_reason_length_raises_provider_error():
    provider, client = make_provider()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                finish_reason="length",
                message=SimpleNamespace(content='{"result": "partial"}'),
            )
        ]
    )

    with pytest.raises(LLMProviderError):
        await provider.generate("system", "user", ExampleResponse)


@pytest.mark.anyio
async def test_unexpected_finish_reason_raises_provider_error():
    provider, client = make_provider()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                finish_reason="content_filter",
                message=SimpleNamespace(content='{"result": "partial"}'),
            )
        ]
    )

    with pytest.raises(LLMProviderError):
        await provider.generate("system", "user", ExampleResponse)


@pytest.mark.anyio
async def test_empty_choices_raise_provider_error():
    provider, client = make_provider()
    client.chat.completions.create.return_value = SimpleNamespace(choices=[])

    with pytest.raises(LLMProviderError):
        await provider.generate("system", "user", ExampleResponse)


@pytest.mark.anyio
@pytest.mark.parametrize("content", [None, "", "   "])
async def test_empty_content_raises_provider_error(content):
    provider, client = make_provider()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )

    with pytest.raises(LLMProviderError):
        await provider.generate("system", "user", ExampleResponse)


@pytest.mark.anyio
async def test_success_returns_content_and_uses_configured_model():
    provider, client = make_provider()
    client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                finish_reason="stop",
                message=SimpleNamespace(content='{"result": "ok"}')
            )
        ]
    )

    result = await provider.generate("system", "user", ExampleResponse)

    assert result == '{"result": "ok"}'
    assert client.chat.completions.create.await_args.kwargs["model"] == (
        "qwen/qwen3.8-27b"
    )
