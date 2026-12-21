"""Общие фикстуры для unit- и интеграционных тестов."""

import pytest

from shop import create_app


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.sqlite3"
    application = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database),
            "SECRET_KEY": "test-secret-key",
        }
    )
    yield application


@pytest.fixture
def client(app):
    return app.test_client()
