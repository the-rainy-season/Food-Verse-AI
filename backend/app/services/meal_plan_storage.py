
"""Database persistence operations for generated meal plans."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meal_plan import MealPlan
from app.schemas.meal_planner import MealPlanResponse


class MealPlanStorageService:
    """Save and retrieve generated meal plans."""

    @staticmethod
    async def save_meal_plan(
        db: AsyncSession,
        plan: MealPlanResponse,
    ) -> MealPlan:
        """Save a generated meal plan to the database."""

        db_plan = MealPlan(
            plan_title=plan.plan_title,
            total_days=plan.total_days,
            servings=plan.servings,
            dietary_preferences=plan.dietary_preferences,
            cuisine=plan.cuisine,
            days=[
                day.model_dump()
                for day in plan.days
            ],
            summary=plan.summary,
            model_used=plan.model_used,
        )

        db.add(db_plan)
        await db.commit()
        await db.refresh(db_plan)

        return db_plan

    @staticmethod
    async def get_meal_plans(
        db: AsyncSession,
        limit: int = 20,
    ) -> list[MealPlan]:
        """Retrieve recent meal plans."""

        result = await db.execute(
            select(MealPlan)
            .order_by(MealPlan.created_at.desc())
            .limit(limit)
        )

        return list(result.scalars().all())

    @staticmethod
    async def get_meal_plan_by_id(
        db: AsyncSession,
        plan_id: int,
    ) -> MealPlan | None:
        """Retrieve one meal plan by its ID."""

        result = await db.execute(
            select(MealPlan).where(
                MealPlan.id == plan_id
            )
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def delete_meal_plan(
        db: AsyncSession,
        plan_id: int,
    ) -> bool:
        """Delete a saved meal plan."""

        plan = await MealPlanStorageService.get_meal_plan_by_id(
            db,
            plan_id,
        )

        if plan is None:
            return False

        await db.delete(plan)
        await db.commit()

        return True


meal_plan_storage = MealPlanStorageService()
