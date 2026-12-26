from typing import Any

from sqlalchemy import event
from sqlmodel import Session, create_engine, select

from app import crud
from app.core.config import settings
from app.core.permissions import Role
from app.models import User, UserCreate

_is_sqlite = settings.DATABASE_URL.startswith("sqlite")
connect_args: dict[str, Any] = {"check_same_thread": False} if _is_sqlite else {}
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=not _is_sqlite,
    connect_args=connect_args,
)

if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Make sure all SQLModel models are imported (app.models) before initializing DB
# so SQLAlchemy registers relationships properly.


def init_db(session: Session) -> None:
    superuser = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not superuser:
        crud.create_user(
            session=session,
            user_create=UserCreate(
                email=settings.FIRST_SUPERUSER,
                password=settings.FIRST_SUPERUSER_PASSWORD,
                full_name="Admin User",
                roles=[Role.SUPERUSER],
            ),
        )

    demo_user = session.exec(
        select(User).where(User.email == settings.FIRST_DEMO_USER)
    ).first()
    if not demo_user:
        crud.create_user(
            session=session,
            user_create=UserCreate(
                email=settings.FIRST_DEMO_USER,
                password=settings.FIRST_DEMO_USER_PASSWORD,
                full_name="Demo User",
                roles=[Role.USER],
            ),
        )
