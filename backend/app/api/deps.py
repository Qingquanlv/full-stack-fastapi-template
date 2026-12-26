from collections.abc import Callable, Generator
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from sqlmodel import Session

from app.core import security
from app.core.config import settings
from app.core.db import engine
from app.core.permissions import Permission, Scope, scope_for
from app.models import TokenPayload, User

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)


def get_db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(reusable_oauth2)]


def get_current_user(session: SessionDep, token: TokenDep) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        token_data = TokenPayload(**payload)
        if token_data.sub is None:
            raise credentials_exception
        user_id = UUID(token_data.sub)
    except (InvalidTokenError, ValidationError, ValueError):
        raise credentials_exception
    user = session.get(User, user_id)
    if not user:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user"
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


@dataclass(frozen=True)
class AccessGrant:
    user: User
    scope: Scope

    def check_owner(
        self, owner_id: UUID, detail: str = "Not enough permissions"
    ) -> None:
        if self.scope is not Scope.ALL and self.user.id != owner_id:
            raise HTTPException(status_code=403, detail=detail)


def require_permission(
    permission: Permission, *, all_records: bool = False
) -> Callable[[User], AccessGrant]:
    def authorize(current_user: CurrentUser) -> AccessGrant:
        scope = scope_for(current_user.roles, permission)
        if scope is None or (all_records and scope is not Scope.ALL):
            raise HTTPException(
                status_code=403, detail="The user doesn't have enough privileges"
            )
        return AccessGrant(user=current_user, scope=scope)

    return authorize
