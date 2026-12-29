import logging
import time

from openai import APIError, AsyncOpenAI
from pydantic import BaseModel

from app.ai.base import LLMProvider, LLMProviderError

CLOUDRU_BASE_URL = "https://foundation-models.api.cloud.ru/v1"
DEFAULT_CLOUDRU_MODEL = "GigaChat/GigaChat-4-708B-A41"

logger = logging.getLogger("uvicorn.error")


class CloudruProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = DEFAULT_CLOUDRU_MODEL):
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=CLOUDRU_BASE_URL,
        )
        self.model = model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> str:
        try:
            request_started_at = time.perf_counter()
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ],
                temperature=0.4,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_model.__name__,
                        "strict": True,
                        "schema": response_model.model_json_schema(),
                    },
                },
            )
            request_duration_seconds = time.perf_counter() - request_started_at
        except APIError as exc:
            raise LLMProviderError(
                f"Cloud.ru API request failed ({type(exc).__name__})",
                status_code=getattr(exc, "status_code", None),
                request_id=getattr(exc, "request_id", None),
            ) from exc

        if not response.choices:
            raise LLMProviderError("Cloud.ru returned no choices")

        choice = response.choices[0]
        finish_reason = getattr(choice, "finish_reason", None)
        if finish_reason != "stop":
            raise LLMProviderError(
                f"Cloud.ru generation ended with finish_reason={finish_reason}"
            )

        content = getattr(choice.message, "content", None)
        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError("Cloud.ru returned empty content")

        usage = getattr(response, "usage", None)
        logger.info(
            "Cloud.ru generation completed (model=%s, duration_seconds=%.3f, finish_reason=%s, completion_tokens=%s)",
            self.model,
            request_duration_seconds,
            finish_reason,
            getattr(usage, "completion_tokens", None),
        )

        return content
