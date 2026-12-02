
"""Nutrition lookup and health scoring for Food Verse AI."""

from typing import Any

import httpx

from app.core.config import get_settings
from app.schemas.nutrition import (
    FoodNutritionInputItem,
    FoodNutritionItemResult,
    HealthScoreCriterion,
    HealthScoreReport,
    NutrientBreakdown,
)

USDA_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
OFF_URL = "https://world.openfoodfacts.org/api/v2/search"

# USDA nutrient IDs and their corresponding application fields.
USDA_NUTRIENTS = {
    1008: "calories_kcal",
    1003: "protein_g",
    1005: "carbohydrates_g",
    1004: "fat_g",
    1079: "fiber_g",
    2000: "sugar_g",
    1093: "sodium_mg",
    1258: "saturated_fat_g",
}


class NutritionAPIError(Exception):
    """Raised when an external nutrition provider fails."""


class NutritionNotFoundError(Exception):
    """Raised when no usable nutrition record is found."""


class NutritionService:
    """Retrieve nutrition information and calculate transparent estimates."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def _usda_lookup(
        self, client: httpx.AsyncClient, food_name: str
    ) -> dict[str, Any] | None:
        """Retrieve nutrition data from USDA FoodData Central."""

        if not self.settings.is_usda_configured:
            return None

        try:
            response = await client.get(
                USDA_URL,
                params={
                    "query": food_name,
                    "api_key": self.settings.usda_api_key,
                    "pageSize": 5,
                },
            )
            response.raise_for_status()

            foods = response.json().get("foods", [])
            if not foods:
                return None

            food = foods[0]
            nutrients = {}

            for item in food.get("foodNutrients", []):
                nutrient_id = item.get("nutrientId")
                amount = item.get("value")

                if nutrient_id in USDA_NUTRIENTS and amount is not None:
                    field = USDA_NUTRIENTS[nutrient_id]
                    nutrients[field] = float(amount)

            if not nutrients:
                return None

            return {
                "matched_food_name": food.get("description", food_name),
                "nutrients_per_100g": nutrients,
                "data_source": "usda_fdc",
                "source_status": "verified_database",
                "source_id": str(food.get("fdcId", "")) or None,
            }

        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise NutritionAPIError("USDA lookup failed.") from exc

    async def _off_lookup(
        self, client: httpx.AsyncClient, food_name: str
    ) -> dict[str, Any] | None:
        """Retrieve fallback nutrition data from Open Food Facts."""

        try:
            response = await client.get(
                OFF_URL,
                params={
                    "search_terms": food_name,
                    "fields": "product_name,nutriments,code",
                    "page_size": 5,
                },
            )
            response.raise_for_status()

            products = response.json().get("products", [])

            mappings = {
                "energy-kcal_100g": "calories_kcal",
                "proteins_100g": "protein_g",
                "carbohydrates_100g": "carbohydrates_g",
                "fat_100g": "fat_g",
                "fiber_100g": "fiber_g",
                "sugars_100g": "sugar_g",
                "saturated-fat_100g": "saturated_fat_g",
            }

            for product in products:
                raw = product.get("nutriments", {})
                nutrients = {}

                for source_key, target_key in mappings.items():
                    value = raw.get(source_key)
                    if value is not None:
                        nutrients[target_key] = float(value)

                sodium = raw.get("sodium_100g")
                if sodium is not None:
                    nutrients["sodium_mg"] = float(sodium) * 1000

                if nutrients:
                    return {
                        "matched_food_name": product.get(
                            "product_name", food_name
                        ),
                        "nutrients_per_100g": nutrients,
                        "data_source": "open_food_facts",
                        "source_status": "crowdsourced_fallback",
                        "source_id": str(product.get("code", "")) or None,
                    }

            return None

        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise NutritionAPIError(
                "Open Food Facts lookup failed."
            ) from exc

    async def lookup_food(
        self, client: httpx.AsyncClient, food_name: str
    ) -> dict[str, Any] | None:
        """Try USDA first, then Open Food Facts."""

        try:
            result = await self._usda_lookup(client, food_name)
            if result:
                return result
        except NutritionAPIError:
            # Try the fallback provider.
            pass

        try:
            return await self._off_lookup(client, food_name)
        except NutritionAPIError as exc:
            raise NutritionAPIError(
                "Both nutrition providers were unavailable."
            ) from exc

    async def estimate_item(
        self,
        item: FoodNutritionInputItem,
        client: httpx.AsyncClient,
    ) -> FoodNutritionItemResult:
        """Estimate nutrition for one food item."""

        record = await self.lookup_food(client, item.name)

        if not record:
            return FoodNutritionItemResult(
                requested_name=item.name,
                matched_food_name=None,
                data_source="unavailable",
                source_status="unavailable",
                source_id=None,
                quantity=item.quantity,
                effective_portion_grams=0,
                portion_source="default_standard_serving",
                needs_portion_confirmation=True,
                portion_note=(
                    "No nutrition record was found. Confirm the food "
                    "and portion before calculating nutrition."
                ),
                nutrients=None,
                lookup_notes=["No reliable nutrition data was available."],
            )

        if item.portion_grams is None:
            return FoodNutritionItemResult(
                requested_name=item.name,
                matched_food_name=record["matched_food_name"],
                data_source=record["data_source"],
                source_status=record["source_status"],
                source_id=record["source_id"],
                quantity=item.quantity,
                effective_portion_grams=0,
                portion_source="default_standard_serving",
                needs_portion_confirmation=True,
                portion_note=(
                    "Nutrition data was found, but the serving weight "
                    "is unknown. Enter grams per unit to calculate values."
                ),
                nutrients=None,
                lookup_notes=[
                    "Nutrition data is reported per 100 g.",
                    "No serving weight was assumed.",
                ],
            )

        effective_grams = item.portion_grams * item.quantity
        factor = effective_grams / 100
        raw = record["nutrients_per_100g"]

        scaled = {
            key: round(value * factor, 2)
            for key, value in raw.items()
        }

        notes = ["Values scaled from provider data per 100 g."]
        missing = set(USDA_NUTRIENTS.values()) - set(raw)
        if missing:
            notes.append(
                "Some nutrient fields were unavailable: "
                + ", ".join(sorted(missing))
            )

        return FoodNutritionItemResult(
            requested_name=item.name,
            matched_food_name=record["matched_food_name"],
            data_source=record["data_source"],
            source_status=record["source_status"],
            source_id=record["source_id"],
            quantity=item.quantity,
            effective_portion_grams=round(effective_grams, 2),
            portion_source="user_confirmed",
            needs_portion_confirmation=False,
            portion_note=(
                f"{item.quantity} unit(s), "
                f"{item.portion_grams} g per unit."
            ),
            nutrients=NutrientBreakdown(**scaled),
            lookup_notes=notes,
        )

    
    @staticmethod
    def calculate_health_score(nutrients: NutrientBreakdown) -> HealthScoreReport:
        score = 70
        criteria = []
        recommendations = []

        def add_rule(
            name: str,
            value: float,
            target: str,
            delta: int,
            rationale: str,
        ) -> None:
            nonlocal score
            score += delta
            criteria.append(
                HealthScoreCriterion(
                    criterion=name,
                    observed_value=str(value),
                    target_range=target,
                    points_delta=delta,
                    rationale=rationale,
                )
            )

        # Fiber
        if nutrients.fiber_g is not None:
            if nutrients.fiber_g >= 5:
                add_rule("Fiber", nutrients.fiber_g, "At least 5 g", 10,
                         "Higher fiber contributes to dietary quality.")
            elif nutrients.fiber_g < 2:
                add_rule("Fiber", nutrients.fiber_g, "At least 2 g", -5,
                         "This serving contains relatively little fiber.")

        # Protein
        if nutrients.protein_g is not None and nutrients.protein_g >= 10:
            add_rule("Protein", nutrients.protein_g, "At least 10 g", 10,
                     "This serving provides a useful amount of protein.")

        # Sugar
        if nutrients.sugar_g is not None:
            if nutrients.sugar_g > 15:
                add_rule("Sugar", nutrients.sugar_g, "15 g or less", -10,
                         "This serving has a relatively high sugar amount.")
                recommendations.append("Consider a lower-sugar alternative.")
            elif nutrients.sugar_g <= 5:
                add_rule("Sugar", nutrients.sugar_g, "5 g or less", 5,
                         "This serving has relatively little sugar.")

        # Sodium
        if nutrients.sodium_mg is not None:
            if nutrients.sodium_mg > 600:
                add_rule("Sodium", nutrients.sodium_mg, "600 mg or less", -10,
                         "This serving has a relatively high sodium amount.")
                recommendations.append("Consider reducing added salt.")
            elif nutrients.sodium_mg <= 140:
                add_rule("Sodium", nutrients.sodium_mg, "140 mg or less", 5,
                         "This serving has relatively little sodium.")

        # Saturated fat
        if nutrients.saturated_fat_g is not None:
            if nutrients.saturated_fat_g > 5:
                add_rule("Saturated fat", nutrients.saturated_fat_g,
                         "5 g or less", -10,
                         "This serving contains a relatively high amount of saturated fat.")
                recommendations.append(
                    "Consider a lower-saturated-fat alternative or a smaller portion."
                )
            elif nutrients.saturated_fat_g <= 1.5:
                add_rule("Saturated fat", nutrients.saturated_fat_g,
                         "1.5 g or less", 5,
                         "This serving contains relatively little saturated fat.")

        # Do not calculate a score if none of the scoring nutrients are available.
        if not criteria:
            return HealthScoreReport(
                score=None,
                base_score=70,
                rating_label="Unavailable",
                explanation=(
                    "A health score cannot be calculated because the "
                    "required nutrient values are unavailable."
                ),
                criteria_breakdown=[],
                recommendations=[
                    "Use a nutrition record with more complete nutrient information."
                ],
            )

        score = max(0, min(100, score))

        if score >= 85:
            label = "Excellent"
        elif score >= 70:
            label = "Good"
        elif score >= 50:
            label = "Moderate"
        else:
            label = "Needs Balance"

        if not recommendations:
            recommendations.append(
                "Consider the overall meal balance and serving size."
            )

        missing_fields = [
            field
            for field in (
                "fiber_g",
                "protein_g",
                "sugar_g",
                "sodium_mg",
                "saturated_fat_g",
            )
            if getattr(nutrients, field) is None
        ]

        if missing_fields:
            recommendations.append(
                "Some scoring nutrients were unavailable: "
                + ", ".join(missing_fields)
                + ". The score is based only on available values."
            )

        return HealthScoreReport(
            score=score,
            base_score=70,
            rating_label=label,
            explanation=(
                "An educational heuristic based on available fiber, protein, "
                "sugar, sodium and saturated-fat values. It is not a medical "
                "assessment or a personalized dietary recommendation."
            ),
            criteria_breakdown=criteria,
            recommendations=recommendations,
        )
