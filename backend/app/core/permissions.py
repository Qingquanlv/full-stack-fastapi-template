"""The application declares capabilities. The database assigns roles to users."""

from collections.abc import Iterable
from enum import StrEnum


class Role(StrEnum):
    USER = "user"
    SUPERUSER = "superuser"


class Scope(StrEnum):
    OWN = "own"
    ALL = "all"


class Permission(StrEnum):
    ITEM_READ = "items:read"
    ITEM_CREATE = "items:create"
    ITEM_UPDATE = "items:update"
    ITEM_DELETE = "items:delete"
    USER_READ = "users:read"
    USER_MANAGE = "users:manage"
    TEST_EMAIL = "email:test"
    RECOVERY_PREVIEW = "password-recovery:preview"


ROLE_PERMISSIONS: dict[Role, dict[Permission, Scope]] = {
    Role.USER: {
        Permission.ITEM_READ: Scope.OWN,
        Permission.ITEM_CREATE: Scope.OWN,
        Permission.ITEM_UPDATE: Scope.OWN,
        Permission.ITEM_DELETE: Scope.OWN,
        Permission.USER_READ: Scope.OWN,
    },
    Role.SUPERUSER: {
        Permission.ITEM_READ: Scope.ALL,
        Permission.ITEM_CREATE: Scope.OWN,
        Permission.ITEM_UPDATE: Scope.ALL,
        Permission.ITEM_DELETE: Scope.ALL,
        Permission.USER_READ: Scope.ALL,
        Permission.USER_MANAGE: Scope.ALL,
        Permission.TEST_EMAIL: Scope.ALL,
        Permission.RECOVERY_PREVIEW: Scope.ALL,
    },
}


def scope_for(roles: Iterable[Role], permission: Permission) -> Scope | None:
    scopes = {ROLE_PERMISSIONS.get(role, {}).get(permission) for role in roles}
    if Scope.ALL in scopes:
        return Scope.ALL
    return Scope.OWN if Scope.OWN in scopes else None
