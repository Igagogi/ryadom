from groq import APIError, AsyncGroq
from pydantic import BaseModel

from app.ai.base import LLMProvider, LLMProviderError


class GroqProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.client = AsyncGroq(api_key=api_key)
        self.model = model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> str:
        try:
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
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_model.__name__,
                        "schema": response_model.model_json_schema(),
                    },
                },
            )
        except APIError as exc:
            raise LLMProviderError(
                f"Groq API request failed ({type(exc).__name__})",
                status_code=getattr(exc, "status_code", None),
                request_id=getattr(exc, "request_id", None),
            ) from exc

        if not response.choices:
            raise LLMProviderError("Groq returned no choices")

        choice = response.choices[0]
        finish_reason = getattr(choice, "finish_reason", None)
        if finish_reason != "stop":
            raise LLMProviderError(
                f"Groq generation ended with finish_reason={finish_reason}"
            )

        content = choice.message.content
        if not content or not content.strip():
            raise LLMProviderError("Groq returned empty content")

        return content
