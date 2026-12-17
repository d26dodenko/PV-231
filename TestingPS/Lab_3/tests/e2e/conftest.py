import pytest


@pytest.fixture(scope="session", autouse=True)
def allow_sync_django_in_playwright_process():
    # Sync Playwright uses an event loop in pytest's thread. Django's test
    # fixture executes its synchronous SQLite setup and cleanup in that thread.
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DJANGO_ALLOW_ASYNC_UNSAFE", "true")
        yield
