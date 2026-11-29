"""Store endpoints: orders and inventory."""
import time

import pytest

from petstore_api.client import eventually
from tests.conftest import unique_id


@pytest.fixture
def order(api, new_pet):
    """An order for a new pet, deleted after the test."""
    pet = new_pet()
    data = {
        "id": unique_id() % 1_000_000_000,
        "petId": pet["id"],
        "quantity": 2,
        "shipDate": "2026-12-01T10:00:00.000Z",
        "status": "placed",
        "complete": False,
    }
    yield data
    api.delete_order(data["id"])


@pytest.mark.smoke
def test_tc_s01_place_an_order(api, order, assert_schema):
    response = api.place_order(order)

    assert response.status_code == 200
    body = response.json()
    assert_schema(body, "order")
    assert {k: body[k] for k in ("id", "petId", "quantity", "status", "complete")} == {
        k: order[k] for k in ("id", "petId", "quantity", "status", "complete")
    }
    assert body["shipDate"].startswith("2026-12-01T10:00:00")


@pytest.mark.regression
def test_tc_s02_get_an_order_by_id(api, order, assert_schema):
    api.place_order(order)

    response = eventually(lambda: api.get_order(order["id"]), expected_status=200)

    assert response.status_code == 200
    assert_schema(response.json(), "order")
    assert response.json()["petId"] == order["petId"]


@pytest.mark.regression
def test_tc_s03_delete_an_order(api, order):
    api.place_order(order)
    eventually(lambda: api.get_order(order["id"]), expected_status=200)

    response = api.delete_order(order["id"])

    assert response.status_code == 200
    gone = eventually(lambda: api.get_order(order["id"]), expected_status=404)
    assert gone.status_code == 404
    assert gone.json()["message"] == "Order not found"


@pytest.mark.regression
def test_tc_s04_inventory_is_a_map_of_status_to_quantity(api, new_pet):
    # The test creates its own "available" pet, so it never depends on the existing data.
    new_pet(status="available")

    response = api.get_inventory()

    assert response.status_code == 200
    inventory = response.json()
    assert isinstance(inventory, dict)
    assert all(isinstance(qty, int) and qty >= 0 for qty in inventory.values())
    assert inventory.get("available", 0) >= 1


@pytest.mark.regression
def test_tc_s05_inventory_answers_quickly(api):
    start = time.perf_counter()
    response = api.get_inventory()
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert response.status_code == 200
    assert elapsed_ms < 2000, f"response time budget is 2 s, got {elapsed_ms:.0f} ms"
