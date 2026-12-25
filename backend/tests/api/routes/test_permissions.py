import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.core.permissions import Permission, Role, Scope, scope_for
from app.models import RoleRecord
from tests.utils.user import user_authentication_headers
from tests.utils.utils import random_email, random_lower_string

api = settings.API_V1_STR


def test_assign_and_revoke_with_same_token(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    admin = superuser_token_headers
    email, password = random_email(), random_lower_string()
    new = client.post(
        f"{api}/users/signup",
        json={
            "email": email,
            "password": password,
            "roles": ["superuser"],
            "is_superuser": True,
        },
    )
    assert new.json()["roles"] == ["user"]
    headers = user_authentication_headers(client=client, email=email, password=password)
    endpoint = f"{api}/users/{new.json()['id']}"
    roles_url = f"{api}/users/roles"
    res = client.patch(
        f"{api}/users/me",
        headers=headers,
        json={"roles": ["superuser"], "is_superuser": True},
    )
    assert res.json()["can_manage_users"] is False
    assert (
        client.patch(
            endpoint, headers=headers, json={"roles": ["superuser"]}
        ).status_code
        == 403
    )
    assert client.get(roles_url, headers=headers).status_code == 403
    item = client.post(
        f"{api}/items/", headers=admin, json={"title": "Admin item"}
    ).json()
    item_url = f"{api}/items/{item['id']}"
    assert client.get(item_url, headers=headers).status_code == 403
    assert client.get(f"{api}/items/", headers=headers).json() == {
        "count": 0,
        "data": [],
    }
    res = client.patch(endpoint, headers=admin, json={"roles": ["user", "superuser"]})
    assert res.json()["roles"] == ["superuser", "user"]
    assert res.json()["is_superuser"] and res.json()["can_manage_users"]
    assert client.get(roles_url, headers=headers).json() == [
        role.value for role in Role
    ]
    assert client.get(item_url, headers=headers).status_code == 200
    assert client.patch(endpoint, headers=admin, json={"is_superuser": False}).json()[
        "roles"
    ] == ["user"]
    assert client.get(roles_url, headers=headers).status_code == 403
    assert client.delete(item_url, headers=headers).status_code == 403


@pytest.mark.parametrize("roles", [[], ["unknown"], ["user", "user"], ["superuser"]])
def test_invalid_or_conflicting_roles(
    client: TestClient, superuser_token_headers: dict[str, str], roles: list[str]
) -> None:
    res = client.post(
        f"{api}/users/",
        headers=superuser_token_headers,
        json={
            "email": random_email(),
            "password": random_lower_string(),
            "roles": roles,
            "is_superuser": False,
        },
    )
    assert res.status_code == 422


def test_inactive_roles_fail_closed(
    client: TestClient,
    db: Session,
    normal_user_token_headers: dict[str, str],
    superuser_token_headers: dict[str, str],
) -> None:
    role = db.get(RoleRecord, Role.USER.value)
    assert role
    role.is_active = False
    db.commit()
    try:
        assert (
            client.get(f"{api}/items/", headers=normal_user_token_headers).status_code
            == 403
        )
        res = client.post(
            f"{api}/users/",
            headers=superuser_token_headers,
            json={
                "email": random_email(),
                "password": random_lower_string(),
                "roles": ["user"],
            },
        )
        assert res.status_code == 422
    finally:
        role.is_active = True
        db.commit()


def test_permission_union() -> None:
    assert scope_for([], Permission.ITEM_READ) is None
    assert scope_for([Role.USER], Permission.USER_MANAGE) is None
    assert scope_for([Role.SUPERUSER, Role.USER], Permission.ITEM_READ) is Scope.ALL


def test_owner_scope_cannot_grant_global_user_management(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.permissions import ROLE_PERMISSIONS

    monkeypatch.setitem(ROLE_PERMISSIONS[Role.USER], Permission.USER_MANAGE, Scope.OWN)
    headers = normal_user_token_headers
    assert not client.get(f"{api}/users/me", headers=headers).json()["can_manage_users"]
    assert client.get(f"{api}/users/", headers=headers).status_code == 403
    assert client.get(f"{api}/users/roles", headers=headers).status_code == 403


def test_unknown_database_role_does_not_grant_access() -> None:
    from app.models import User

    user = User(assigned_roles=[RoleRecord(code="unknown")])
    assert user.roles == []
    assert not user.is_superuser and not user.can_manage_users
