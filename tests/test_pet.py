"""Pet endpoints: create, read, update, delete, search and error handling."""
import pytest

from petstore_api.client import eventually
from tests.conftest import build_pet


@pytest.mark.smoke
def test_tc_p01_create_pet_returns_the_pet(api, assert_schema):
    pet = build_pet()

    response = api.create_pet(pet)

    assert response.status_code == 200
    body = response.json()
    assert_schema(body, "pet")
    assert body == pet, "the API must return exactly the pet that was sent"
    api.delete_pet(pet["id"])


@pytest.mark.smoke
def test_tc_p02_get_pet_by_id(api, new_pet, assert_schema):
    pet = new_pet()

    response = eventually(lambda: api.get_pet(pet["id"]), expected_status=200)

    assert response.status_code == 200
    assert_schema(response.json(), "pet")
    assert response.json()["name"] == pet["name"]


@pytest.mark.regression
def test_tc_p03_update_pet_with_put(api, new_pet):
    pet = new_pet()
    updated = {**pet, "name": f"{pet['name']}-renamed", "status": "sold"}

    response = api.update_pet(updated)

    assert response.status_code == 200
    assert response.json()["name"] == updated["name"]
    stored = eventually(lambda: api.get_pet(pet["id"]), expected_status=200).json()
    assert (stored["name"], stored["status"]) == (updated["name"], "sold")


@pytest.mark.regression
def test_tc_p04_update_pet_with_form_data(api, new_pet, assert_schema):
    pet = new_pet()
    eventually(lambda: api.get_pet(pet["id"]), expected_status=200)

    response = api.update_pet_with_form(pet["id"], name="Rex", status="pending")

    assert response.status_code == 200
    assert_schema(response.json(), "api_response")
    assert response.json()["message"] == str(pet["id"])


@pytest.mark.smoke
def test_tc_p05_delete_pet_then_it_is_gone(api, new_pet):
    pet = new_pet()
    eventually(lambda: api.get_pet(pet["id"]), expected_status=200)

    response = api.delete_pet(pet["id"])

    assert response.status_code == 200
    assert response.json()["message"] == str(pet["id"])
    gone = eventually(lambda: api.get_pet(pet["id"]), expected_status=404)
    assert gone.status_code == 404
    assert gone.json()["message"] == "Pet not found"


@pytest.mark.regression
@pytest.mark.parametrize("status", ["available", "pending", "sold"])
def test_tc_p06_find_pets_by_status(api, new_pet, status):
    pet = new_pet(status=status)

    def search():
        return api.find_pets_by_status(status)

    response = search()
    assert response.status_code == 200
    pets = response.json()
    assert all(p.get("status") == status for p in pets), "every returned pet must have the requested status"
    # The new pet must be in the results (polling for the public multi-server demo).
    for _ in range(5):
        if any(p.get("id") == pet["id"] for p in pets):
            break
        pets = search().json()
    assert any(p.get("id") == pet["id"] for p in pets)


@pytest.mark.regression
def test_tc_p07_unknown_pet_returns_404(api):
    response = api.get_pet(987654321987)

    assert response.status_code == 404
    assert response.json() == {"code": 1, "type": "error", "message": "Pet not found"}


@pytest.mark.regression
def test_tc_p08_non_numeric_id_is_rejected(api):
    response = api.get_pet("not-a-number")

    assert response.status_code == 404
    assert "NumberFormatException" in response.json()["message"]


@pytest.mark.regression
def test_tc_p09_deleting_an_unknown_pet_returns_404(api):
    response = api.delete_pet(987654321988)

    assert response.status_code == 404
