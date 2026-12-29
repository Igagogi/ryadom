import json
import logging
from typing import get_origin

from pydantic import BaseModel, ValidationError

from app.ai.base import LLMProvider, LLMProviderError

logger = logging.getLogger(__name__)

_EXPECTED_TYPES = {
    "string_type": "string",
    "string_parsing": "string",
    "int_type": "integer",
    "int_parsing": "integer",
    "float_type": "number",
    "float_parsing": "number",
    "bool_type": "boolean",
    "bool_parsing": "boolean",
    "list_type": "array",
    "dict_type": "object",
    "model_type": "object",
}
_SAFE_CONSTRAINT_KEYS = (
    "gt",
    "ge",
    "lt",
    "le",
    "min_length",
    "max_length",
    "multiple_of",
)
_FIELD_TYPE_NAMES = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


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
            validation_details = []
            if isinstance(exc, ValidationError):
                known_fields = response_model.model_fields
                for error in exc.errors():
                    safe_location = [
                        part
                        if isinstance(part, int)
                        else part
                        if isinstance(part, str) and part in known_fields
                        else "<unknown>"
                        for part in error.get("loc", ())
                    ]
                    error_type = error.get("type", "unknown")
                    detail = {
                        "loc": safe_location,
                        "type": error_type,
                    }

                    expected_type = _EXPECTED_TYPES.get(error_type)
                    location = error.get("loc", ())
                    field_name = next(
                        (
                            part
                            for part in location
                            if isinstance(part, str) and part in known_fields
                        ),
                        None,
                    )
                    if expected_type is None and field_name is not None:
                        annotation = known_fields[field_name].annotation
                        expected_type = _FIELD_TYPE_NAMES.get(
                            get_origin(annotation) or annotation
                        )
                    if expected_type is not None:
                        detail["expected_type"] = expected_type

                    context = error.get("ctx") or {}
                    constraints = {
                        key: context[key]
                        for key in _SAFE_CONSTRAINT_KEYS
                        if isinstance(context.get(key), (int, float))
                        and not isinstance(context[key], bool)
                    }
                    if constraints:
                        detail["constraints"] = constraints

                    validation_details.append(detail)

            logger.warning(
                "AI returned invalid structured output (%s, details=%s)",
                type(exc).__name__,
                validation_details,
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
