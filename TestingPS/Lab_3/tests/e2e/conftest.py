"""Фикстуры для E2E-тестов Playwright."""

import threading
import uuid

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from shop import create_app


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    """Поднимает настоящее Flask-приложение на свободном порту с временной БД."""
    db_path = tmp_path_factory.mktemp("e2e") / "shop.sqlite3"
    app = create_app(
        {
            "TESTING": False,
            "DATABASE": str(db_path),
            "SECRET_KEY": "e2e-secret-key",
        }
    )
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def page(browser, live_server):
    context = browser.new_context()
    page = context.new_page()
    page.set_default_timeout(5000)
    yield page
    context.close()


@pytest.fixture
def unique_email():
    return f"user_{uuid.uuid4().hex[:10]}@example.com"
