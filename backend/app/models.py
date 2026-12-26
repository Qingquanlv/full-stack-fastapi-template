import uuid
from datetime import UTC, datetime
from typing import Self

from pydantic import EmailStr, model_validator
from sqlmodel import Field, Relationship, SQLModel

from app.core.permissions import Permission, Role, Scope, scope_for


def get_datetime_utc() -> datetime:
    return datetime.now(UTC)


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    full_name: str | None = Field(default=None, max_length=255)


class RoleAssignment(SQLModel):
    roles: list[Role] | None = Field(default=None, min_length=1)
    is_superuser: bool | None = None

    @model_validator(mode="after")
    def check_roles(self) -> Self:
        if self.roles is not None:
            if len(set(self.roles)) != len(self.roles):
                raise ValueError("Duplicate role")
            if self.is_superuser is not None and self.is_superuser != (
                Role.SUPERUSER in self.roles
            ):
                raise ValueError("Conflicting roles and is_superuser")
        return self


class UserCreate(UserBase, RoleAssignment):
    password: str = Field(min_length=8, max_length=128)


# Properties to receive via API on update, all are optional
class UserUpdate(RoleAssignment):
    email: EmailStr | None = Field(default=None, max_length=255)
    is_active: bool | None = None
    full_name: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserRole(SQLModel, table=True):
    user_id: uuid.UUID = Field(
        foreign_key="user.id", ondelete="CASCADE", primary_key=True
    )
    role_code: str = Field(primary_key=True, max_length=64)


class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
    user_roles: list[UserRole] = Relationship(
        sa_relationship_kwargs={
            "lazy": "selectin",
            "cascade": "all, delete-orphan",
        }
    )

    @property
    def roles(self) -> list[Role]:
        valid_codes = {role.value for role in Role}
        return sorted(
            Role(ur.role_code) for ur in self.user_roles if ur.role_code in valid_codes
        )

    @property
    def is_superuser(self) -> bool:
        return Role.SUPERUSER in self.roles

    @property
    def can_manage_users(self) -> bool:
        return scope_for(self.roles, Permission.USER_MANAGE) is Scope.ALL

    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)


# Properties to return via API, id is always required
class UserPublic(UserBase):
    roles: list[Role]
    is_superuser: bool
    can_manage_users: bool
    id: uuid.UUID
    created_at: datetime | None = None


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(default_factory=get_datetime_utc)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime | None = None


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None
