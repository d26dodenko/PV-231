import sqlite3
import pytest


def get_role(db, user_id):
    row = db.execute(
        "SELECT role FROM users WHERE id = ?", 
        (user_id,)
    ).fetchone()

    return row[0] if row else None


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.execute(
        "CREATE TABLE users (id INTEGER, role TEXT)"
    )

    connection.executemany(
        "INSERT INTO users VALUES (?, ?)",
        [(1, "admin"), (2, "developer")]
    )
        
    yield connection

    connection.close()


@pytest.mark.parametrize(
    "user_id, expected",
    [
        (1, "admin"),
        (2, "developer"),
        (3, None)
    ]
)
def test_get_role(db, user_id, expected):
    assert get_role(db, user_id) == expected
