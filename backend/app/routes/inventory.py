from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.inventory import InventoryCreate, InventoryResponse
from app.services.inventory import (
    create_inventory_item,
    get_inventory_items,
    get_expiring_items,
    delete_inventory_item,
)

router = APIRouter(
    prefix="/api/inventory",
    tags=["Food Inventory"]
)


@router.post(
    "/",
    response_model=InventoryResponse,
    status_code=status.HTTP_201_CREATED
)
async def add_inventory_item(
    item_data: InventoryCreate,
    db: AsyncSession = Depends(get_db)
):
    return await create_inventory_item(db, item_data)


@router.get(
    "/",
    response_model=list[InventoryResponse]
)
async def list_inventory_items(
    db: AsyncSession = Depends(get_db)
):
    return await get_inventory_items(db)


@router.get(
    "/expiring",
    response_model=list[InventoryResponse]
)
async def list_expiring_items(
    days: int = Query(default=7, ge=0, le=365),
    db: AsyncSession = Depends(get_db)
):
    return await get_expiring_items(db, days)


@router.delete("/{item_id}")
async def remove_inventory_item(
    item_id: int,
    db: AsyncSession = Depends(get_db)
):
    item = await delete_inventory_item(db, item_id)

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found"
        )

    return {"message": "Inventory item deleted successfully"}