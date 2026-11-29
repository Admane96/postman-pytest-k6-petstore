"""Thin client for the Swagger Petstore v2 API, built on requests.Session."""
from __future__ import annotations

import time
from typing import Any, Callable

import requests


class PetstoreClient:
    def __init__(self, base_url: str, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        return self.session.request(method, self._url(path), **kwargs)

    # ---------- Pets ----------
    def create_pet(self, pet: dict) -> requests.Response:
        return self.request("POST", "/pet", json=pet)

    def update_pet(self, pet: dict) -> requests.Response:
        return self.request("PUT", "/pet", json=pet)

    def get_pet(self, pet_id: int | str) -> requests.Response:
        return self.request("GET", f"/pet/{pet_id}")

    def update_pet_with_form(self, pet_id: int, name: str, status: str) -> requests.Response:
        return self.request("POST", f"/pet/{pet_id}", data={"name": name, "status": status})

    def delete_pet(self, pet_id: int) -> requests.Response:
        return self.request("DELETE", f"/pet/{pet_id}")

    def find_pets_by_status(self, status: str) -> requests.Response:
        return self.request("GET", "/pet/findByStatus", params={"status": status})

    # ---------- Store ----------
    def place_order(self, order: dict) -> requests.Response:
        return self.request("POST", "/store/order", json=order)

    def get_order(self, order_id: int) -> requests.Response:
        return self.request("GET", f"/store/order/{order_id}")

    def delete_order(self, order_id: int) -> requests.Response:
        return self.request("DELETE", f"/store/order/{order_id}")

    def get_inventory(self) -> requests.Response:
        return self.request("GET", "/store/inventory")

    # ---------- Users ----------
    def create_user(self, user: dict) -> requests.Response:
        return self.request("POST", "/user", json=user)

    def get_user(self, username: str) -> requests.Response:
        return self.request("GET", f"/user/{username}")

    def update_user(self, username: str, user: dict) -> requests.Response:
        return self.request("PUT", f"/user/{username}", json=user)

    def delete_user(self, username: str) -> requests.Response:
        return self.request("DELETE", f"/user/{username}")

    def login(self, username: str, password: str) -> requests.Response:
        return self.request("GET", "/user/login", params={"username": username, "password": password})

    def logout(self) -> requests.Response:
        return self.request("GET", "/user/logout")


def eventually(call: Callable[[], requests.Response], expected_status: int, attempts: int = 6,
               delay: float = 1.0) -> requests.Response:
    """
    Repeats a call until it returns the expected status.

    The public Petstore runs on several servers behind a load balancer: a pet created on one server may
    not be visible on another for a short time (eventual consistency). Polling makes the tests reliable
    without hiding real errors: after the last attempt, the real response is returned and asserted.
    """
    response = call()
    for _ in range(attempts - 1):
        if response.status_code == expected_status:
            break
        time.sleep(delay)
        response = call()
    return response
