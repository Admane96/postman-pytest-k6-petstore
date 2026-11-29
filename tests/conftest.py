"""Shared fixtures: API client, JSON schema validation and self-cleaning test data."""
from __future__ import annotations

import json
import os
import random
import time
import uuid
from pathlib import Path

import pytest
from jsonschema import validate

from petstore_api.client import PetstoreClient

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"


@pytest.fixture(scope="session")
def base_url() -> str:
    # Local Docker Petstore in CI, public demo by default.
    return os.getenv("PETSTORE_BASE_URL", "https://petstore.swagger.io/v2")


@pytest.fixture(scope="session")
def api(base_url: str) -> PetstoreClient:
    return PetstoreClient(base_url)


@pytest.fixture(scope="session")
def assert_schema():
    """Validates a JSON document against a schema of the schemas/ folder."""
    cache: dict[str, dict] = {}

    def _assert(document: dict, schema_name: str) -> None:
        if schema_name not in cache:
            cache[schema_name] = json.loads((SCHEMAS / f"{schema_name}.json").read_text())
        validate(instance=document, schema=cache[schema_name])

    return _assert


def unique_id() -> int:
    """Large unique id: avoids collisions with the data of other users of the public demo."""
    return int(time.time() * 1000) * 100 + random.randint(0, 99)


def build_pet(status: str = "available", **overrides) -> dict:
    pet = {
        "id": unique_id(),
        "category": {"id": 1, "name": "Dogs"},
        "name": f"qa-dog-{uuid.uuid4().hex[:6]}",
        "photoUrls": ["https://example.com/dog.png"],
        "tags": [{"id": 1, "name": "qa-portfolio"}],
        "status": status,
    }
    pet.update(overrides)
    return pet


def build_user(**overrides) -> dict:
    suffix = uuid.uuid4().hex[:8]
    user = {
        "id": unique_id(),
        "username": f"qa_user_{suffix}",
        "firstName": "Lina",
        "lastName": "Benali",
        "email": f"qa.{suffix}@example.com",
        "password": "Passw0rd!",
        "phone": "5550001111",
        "userStatus": 1,
    }
    user.update(overrides)
    return user


@pytest.fixture
def new_pet(api: PetstoreClient):
    """Creates a pet before the test and deletes it afterwards (even if the test fails)."""
    created: list[int] = []

    def _create(**overrides) -> dict:
        pet = build_pet(**overrides)
        response = api.create_pet(pet)
        assert response.status_code == 200, f"Test data setup failed: {response.status_code} {response.text}"
        created.append(pet["id"])
        return pet

    yield _create
    for pet_id in created:
        api.delete_pet(pet_id)


@pytest.fixture
def new_user(api: PetstoreClient):
    created: list[str] = []

    def _create(**overrides) -> dict:
        user = build_user(**overrides)
        response = api.create_user(user)
        assert response.status_code == 200, f"Test data setup failed: {response.status_code} {response.text}"
        created.append(user["username"])
        return user

    yield _create
    for username in created:
        api.delete_user(username)
