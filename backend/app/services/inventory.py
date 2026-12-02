from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inventory import FoodInventory
from app.schemas.inventory import InventoryCreate


async def create_inventory_item(
    db: AsyncSession,
    item_data: InventoryCreate
):
    item = FoodInventory(**item_data.model_dump())

    db.add(item)
    await db.commit()
    await db.refresh(item)

    return item


async def get_inventory_items(
    db: AsyncSession
):
    result = await db.execute(
        select(FoodInventory).order_by(FoodInventory.expiry_date.asc())
    )

    return result.scalars().all()


async def get_expiring_items(
    db: AsyncSession,
    days: int = 7
):
    today = date.today()
    target_date = date.fromordinal(today.toordinal() + days)

    result = await db.execute(
        select(FoodInventory)
        .where(
            FoodInventory.expiry_date >= today,
            FoodInventory.expiry_date <= target_date
        )
        .order_by(FoodInventory.expiry_date.asc())
    )

    return result.scalars().all()


async def delete_inventory_item(
    db: AsyncSession,
    item_id: int
):
    result = await db.execute(
        select(FoodInventory).where(FoodInventory.id == item_id)
    )

    item = result.scalar_one_or_none()

    if item is None:
        return None

    await db.delete(item)
    await db.commit()

    return item