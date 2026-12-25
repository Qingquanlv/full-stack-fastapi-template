import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import col, func, select

from app.api.deps import AccessGrant, SessionDep, require_permission
from app.core.permissions import Permission, Scope
from app.models import Item, ItemCreate, ItemPublic, ItemsPublic, ItemUpdate, Message

router = APIRouter(prefix="/items", tags=["items"])


@router.get("/", response_model=ItemsPublic)
def read_items(
    session: SessionDep,
    grant: Annotated[AccessGrant, Depends(require_permission(Permission.ITEM_READ))],
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve items.
    """

    count_statement = select(func.count()).select_from(Item)
    statement = select(Item)
    if grant.scope is Scope.OWN:
        count_statement = count_statement.where(Item.owner_id == grant.user.id)
        statement = statement.where(Item.owner_id == grant.user.id)
    count = session.exec(count_statement).one()
    items = session.exec(
        statement.order_by(col(Item.created_at).desc()).offset(skip).limit(limit)
    ).all()

    items_public = [ItemPublic.model_validate(item) for item in items]
    return ItemsPublic(data=items_public, count=count)


@router.get("/{id}", response_model=ItemPublic)
def read_item(
    session: SessionDep,
    grant: Annotated[AccessGrant, Depends(require_permission(Permission.ITEM_READ))],
    id: uuid.UUID,
) -> Any:
    """
    Get item by ID.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    grant.check_owner(item.owner_id)
    return item


@router.post("/", response_model=ItemPublic)
def create_item(
    *,
    session: SessionDep,
    grant: Annotated[AccessGrant, Depends(require_permission(Permission.ITEM_CREATE))],
    item_in: ItemCreate,
) -> Any:
    """
    Create new item.
    """
    item = Item.model_validate(item_in, update={"owner_id": grant.user.id})
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/{id}", response_model=ItemPublic)
def update_item(
    *,
    session: SessionDep,
    grant: Annotated[AccessGrant, Depends(require_permission(Permission.ITEM_UPDATE))],
    id: uuid.UUID,
    item_in: ItemUpdate,
) -> Any:
    """
    Update an item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    grant.check_owner(item.owner_id)
    update_dict = item_in.model_dump(exclude_unset=True)
    item.sqlmodel_update(update_dict)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/{id}")
def delete_item(
    session: SessionDep,
    grant: Annotated[AccessGrant, Depends(require_permission(Permission.ITEM_DELETE))],
    id: uuid.UUID,
) -> Message:
    """
    Delete an item.
    """
    item = session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    grant.check_owner(item.owner_id)
    session.delete(item)
    session.commit()
    return Message(message="Item deleted successfully")
