import os

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import sessionmaker

from app.db.database import get_db
from app.db.models import Scenario, User
from app.main import app
from app.utils.rate_limit import request_counts

load_dotenv("tests/.env.test")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise ValueError("TEST_DATABASE_URL не установлен в переменных окружения.")

try:
    test_database_name = make_url(TEST_DATABASE_URL).database
    primary_database_url = os.getenv("DATABASE_URL")
    primary_database_name = (
        make_url(primary_database_url).database
        if primary_database_url
        else None
    )
except ArgumentError:
    raise ValueError("Некорректный формат URL базы данных.") from None

if not test_database_name:
    raise ValueError("TEST_DATABASE_URL должен содержать имя базы данных.")

if primary_database_name and test_database_name == primary_database_name:
    raise ValueError("Тестовая и основная базы данных не должны совпадать.")

if not test_database_name.endswith("_test"):
    raise ValueError("Имя тестовой базы данных должно заканчиваться на '_test'.")

test_engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(bind=test_engine)

@pytest.fixture
def db():
    """Fixture для предоставления тестовой сессии базы данных."""
    with TestSessionLocal() as session:
        try:
            yield session
        finally:
            session.rollback()
            session.query(User).delete()
            session.query(Scenario).delete()
            session.commit()

@pytest.fixture
def client(db):
    """Fixture для предоставления тестового клиента FastAPI с переопределенной зависимостью get_db."""
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)
    yield client

    app.dependency_overrides.clear()

@pytest.fixture(autouse=True)
def reset_rate_limit():
    """Fixture для сброса счетчиков запросов перед каждым тестом."""
    request_counts.clear()
    yield
    request_counts.clear()
