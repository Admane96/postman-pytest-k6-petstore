"""User endpoints: account lifecycle, login and logout."""
import pytest

from petstore_api.client import eventually


@pytest.mark.smoke
def test_tc_u01_create_then_read_a_user(api, new_user, assert_schema):
    user = new_user()

    response = eventually(lambda: api.get_user(user["username"]), expected_status=200)

    assert response.status_code == 200
    body = response.json()
    assert_schema(body, "user")
    assert {k: body[k] for k in ("username", "firstName", "lastName", "email", "phone")} == {
        k: user[k] for k in ("username", "firstName", "lastName", "email", "phone")
    }


@pytest.mark.regression
def test_tc_u02_update_a_user(api, new_user):
    user = new_user()
    eventually(lambda: api.get_user(user["username"]), expected_status=200)
    updated = {**user, "email": f"updated.{user['email']}", "phone": "5559998888"}

    response = api.update_user(user["username"], updated)

    assert response.status_code == 200
    stored = eventually(lambda: api.get_user(user["username"]), expected_status=200).json()
    assert (stored["email"], stored["phone"]) == (updated["email"], "5559998888")


@pytest.mark.regression
def test_tc_u03_delete_a_user(api, new_user):
    user = new_user()
    eventually(lambda: api.get_user(user["username"]), expected_status=200)

    response = api.delete_user(user["username"])

    assert response.status_code == 200
    assert response.json()["message"] == user["username"]
    gone = eventually(lambda: api.get_user(user["username"]), expected_status=404)
    assert gone.status_code == 404
    assert gone.json()["message"] == "User not found"


@pytest.mark.smoke
def test_tc_u04_login_returns_a_session_and_rate_limit_headers(api, new_user):
    user = new_user()

    response = api.login(user["username"], user["password"])

    assert response.status_code == 200
    assert response.json()["message"].startswith("logged in user session:")
    assert int(response.headers["X-Rate-Limit"]) > 0
    assert response.headers["X-Expires-After"]


@pytest.mark.regression
def test_tc_u05_logout(api):
    response = api.logout()

    assert response.status_code == 200
    assert response.json()["message"] == "ok"


@pytest.mark.regression
def test_tc_u06_unknown_user_returns_404(api):
    response = api.get_user("no_such_user_qa_portfolio_123")

    assert response.status_code == 404
    assert response.json()["message"] == "User not found"
