import json
import logging

from pydantic import BaseModel, ValidationError

from app.ai.base import LLMProvider, LLMProviderError

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Ошибка при работе с AI-сервисом."""


class AIService:

    def __init__(self, provider: LLMProvider):
        self.provider = provider

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:

        try:
            raw_response = await self.provider.generate(
                system_prompt,
                user_prompt,
                response_model,
            )

            data = json.loads(raw_response)

            return response_model.model_validate(data)

        except (json.JSONDecodeError, ValidationError) as exc:
            logger.warning(
                "AI returned invalid structured output (%s)",
                type(exc).__name__,
            )

            raise AIServiceError(
                "AI вернул некорректный ответ"
            ) from exc
        except LLMProviderError as exc:
            logger.warning(
                "AI provider request failed (%s, status=%s, request_id=%s)",
                str(exc),
                exc.status_code,
                exc.request_id,
            )
            raise AIServiceError("AI-провайдер временно недоступен") from exc
