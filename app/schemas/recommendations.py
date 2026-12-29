import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

_PLACEHOLDER_PATTERN = re.compile(r"\[[^\]]+\]")


def _validate_recommendation_text(value: str) -> str:
    if not value.strip():
        raise ValueError("Text must not be empty or whitespace-only")

    if not any(character.isalpha() for character in value):
        raise ValueError("Text must contain letters")

    if _PLACEHOLDER_PATTERN.search(value):
        raise ValueError("Text must not contain unresolved placeholders")

    return value


class RecommendationRequest(BaseModel):
    age: int = Field(
        ge=2,
        le=6,
        description="Возраст ребёнка (от 2 до 6 лет)",
    )
    category: str = Field(
        min_length=1,
        description="Основная категория ситуации",
    )
    subcategory: str = Field(
        min_length=1,
        description="Подкатегория ситуации",
    )
    place: str | None = Field(
        default=None,
        description="Место, где происходит ситуация",
    )


class RecommendationResponse(BaseModel):
    title: str
    steps: list[str]
    phrase: str
    avoid: list[str]
    if_not_helped: str


class RecommendationAIResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    steps: list[str]
    phrase: str
    avoid: list[str]
    if_not_helped: str

    @field_validator("title", "phrase", "if_not_helped")
    @classmethod
    def validate_text_fields(cls, value: str) -> str:
        return _validate_recommendation_text(value)

    @field_validator("steps", "avoid")
    @classmethod
    def validate_recommendation_lists(cls, values: list[str]) -> list[str]:
        if not values:
            raise ValueError("List must contain at least one item")

        for value in values:
            _validate_recommendation_text(value)

        normalized_values = [" ".join(value.split()).casefold() for value in values]
        if len(normalized_values) != len(set(normalized_values)):
            raise ValueError("List items must not contain exact duplicates")

        return values
