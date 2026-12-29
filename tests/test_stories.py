from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.ai.service import AIService
from app.core.ai import get_ai_service
from app.schemas.story import StoryAIResponse, StoryRequest


def test_stories_endpoint(client):
    """Тестирование генерации истории через AI."""

    mock_result = StoryAIResponse(
        title="Тестовая история",
        story="Жил-был маленький герой...",
    )

    mock_ai_service = AsyncMock(spec=AIService)
    mock_ai_service.generate.return_value = mock_result

    def override_get_ai_service():
        return mock_ai_service

    from app.main import app

    app.dependency_overrides[get_ai_service] = override_get_ai_service

    response = client.post(
        "/stories",
        json={
            "age": 4,
            "name": "Миша",
            "mood": "funny",
            "character": "зайчик",
            "duration": "short",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["title"] == "Тестовая история"
    assert data["story"] == "Жил-был маленький герой..."

    mock_ai_service.generate.assert_awaited_once()


@pytest.mark.parametrize("age", range(2, 7))
def test_story_request_accepts_child_age_range(age):
    request = StoryRequest(
        age=age,
        name="Миша",
        mood="funny",
        character="зайчик",
        duration="short",
    )

    assert request.age == age


@pytest.mark.parametrize("age", [1, 7])
def test_story_request_rejects_child_age_outside_range(age):
    with pytest.raises(ValidationError):
        StoryRequest(
            age=age,
            name="Миша",
            mood="funny",
            character="зайчик",
            duration="short",
        )
