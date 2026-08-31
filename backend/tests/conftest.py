"""Shared test fixtures.

Every test gets a freshly re-seeded in-memory store so cases stay isolated.
"""
from __future__ import annotations

import os

# Speed up the suite: use the cheapest bcrypt work factor. Must be set before
# app.config.get_settings() is first evaluated (below, via app.main import).
os.environ.setdefault("BCRYPT_ROUNDS", "4")

import pytest  # noqa: E402
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.repositories.memory import MockDB, get_db
from app.seed import REP_DANA, REP_PASSWORD, seed_database


@pytest.fixture
def db() -> MockDB:
    return seed_database(get_db(), reset=True)


@pytest.fixture
def client(db: MockDB) -> TestClient:
    return TestClient(app)


@pytest.fixture
def settings():
    return get_settings()


def _login(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture
def admin_token(client: TestClient, settings) -> str:
    return _login(client, settings.seed_admin_email, settings.seed_admin_password)


@pytest.fixture
def rep_token(client: TestClient, db: MockDB) -> str:
    dana = db.profiles.get(REP_DANA)
    return _login(client, dana["email"], REP_PASSWORD)


@pytest.fixture
def auth_header():
    return lambda token: {"Authorization": f"Bearer {token}"}
