
"""Business logic for Smart Kitchen recipe generation."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.history import AnalysisHistory
from app.models.inventory import FoodInventory
from app.schemas.recipes import (
    GeneratedRecipe,
    RecipeGenerationRequest,
    RecipeGenerationResponse,
)
from app.services.ollama_service import OllamaService
from app.services.recipe_validator import (
    RecipeValidationError,
    RecipeValidator,
)


class RecipeService:
    """Generate, validate, repair, and save recipes using local Ollama."""

    def __init__(self) -> None:
        self.ollama_service = OllamaService()
        self.settings = get_settings()
        self.recipe_validator = RecipeValidator()
        
    def _correct_recipe_time_fields(
        self,
        recipe: GeneratedRecipe,
    ) -> GeneratedRecipe:
        """Correct time fields using explicit waiting times in instructions."""

        required_resting_time = (
            self.recipe_validator._extract_required_resting_time(recipe)
        )

        corrected_resting_time = max(
            recipe.resting_time_minutes,
            required_resting_time,
        )

        corrected_total_time = (
            recipe.prep_time_minutes
            + recipe.cook_time_minutes
            + corrected_resting_time
        )

        return recipe.model_copy(
            update={
                "resting_time_minutes": corrected_resting_time,
                "total_time_minutes": corrected_total_time,
            }
        )


    async def _validate_and_repair_recipe(
        self,
        recipe: GeneratedRecipe,
        request: RecipeGenerationRequest,
        inventory_context: str | None = None,
        validation_errors: list[str] | None = None,
    ) -> GeneratedRecipe:
        """Use Ollama to review and repair a generated recipe."""

        original_recipe = recipe.model_dump_json(indent=2)

        inventory_details = inventory_context or (
            "No inventory-specific information was supplied."
        )

        errors_text = "\n".join(validation_errors or [])

        validation_prompt = f"""
Review and improve the following AI-generated recipe.

ORIGINAL RECIPE:
{original_recipe}

USER-PROVIDED INGREDIENTS:
{", ".join(request.ingredients)}

INVENTORY INFORMATION:
{inventory_details}

REQUESTED SERVINGS:
{request.servings}

DIETARY PREFERENCES:
{", ".join(request.dietary_preferences) or "None specified"}

DETERMINISTIC VALIDATION ERRORS:
{errors_text or "No errors supplied."}

You MUST correct every listed validation error.

INGREDIENT COMPLETENESS:
1. Every food ingredient used in instructions must appear in the
   ingredients list.
2. Every listed ingredient must be used in the instructions.
3. Never list equipment or utensils as ingredients.
4. Use realistic quantities and units.
5. Clearly identify provided, additional, and optional ingredients.

INGREDIENT AVAILABILITY:
6. Mark user-supplied and inventory ingredients as provided.
7. Mark necessary unavailable ingredients as additional.
8. Mark nonessential ingredients as optional.
9. Never claim additional ingredients are available in inventory.
10. Respect recorded inventory quantities.

COOKING METHOD:
11. Ensure the ingredients and instructions produce the named dish.
12. Include essential ingredients required by the cooking method.
13. A thickened pudding must contain a suitable thickener or
    setting agent and explain how to use it.
14. Heating and refrigerating plain milk does not produce a
    conventional thickened pudding.
15. If the available ingredients cannot produce the requested dish,
    choose a technically correct alternative and rename it accurately.

TIME CALCULATION - CRITICAL:
16. Return all four time fields:
    - prep_time_minutes
    - cook_time_minutes
    - resting_time_minutes
    - total_time_minutes

17. prep_time_minutes must represent active preparation time.
18. cook_time_minutes must represent active cooking time.
19. resting_time_minutes must include ALL required inactive time,
    including:
    - Refrigeration
    - Chilling
    - Cooling when waiting is required
    - Setting
    - Marinating
    - Dough resting
    - Other required waiting periods

20. Do not include resting or refrigeration time in active cooking time.
21. Read every instruction carefully and identify required waiting periods.
22. If an instruction requires refrigeration for 2 hours,
    resting_time_minutes must include at least 120 minutes.
23. If an instruction specifies multiple sequential resting periods,
    include all of them in resting_time_minutes.
24. Do not double-count the same waiting period.
25. Calculate total_time_minutes using:

    total_time_minutes =
        prep_time_minutes
        + cook_time_minutes
        + resting_time_minutes

26. Never omit required resting time from total_time_minutes.
27. Do not return an estimated total that is shorter than the
    actual time required by the instructions.
28. If the original recipe has incorrect time values, correct them.

MAXIMUM COOKING TIME:
29. The requested maximum cooking time applies to active preparation
    plus active cooking, not mandatory refrigeration or resting.
30. Do not remove necessary resting time to satisfy the maximum.

FOOD SAFETY:
31. Include suitable food handling and storage instructions.
32. Never recommend expired or spoiled ingredients.

PRESERVATION:
33. Respect servings and dietary preferences.
34. Avoid unnecessary changes to a recipe that is already correct.
35. Do not invent nutritional values or medical benefits.

Return only structured recipe data matching the response schema.
"""

        validation_instruction = """
You are FoodVerse AI's recipe quality reviewer.

Your task is to repair recipes that contain missing ingredients,
incorrect cooking methods, unavailable ingredients, or inconsistent
cooking times.

Pay special attention to deterministic validation errors supplied
in the prompt.

TIME RULES:
- Always populate prep_time_minutes.
- Always populate cook_time_minutes.
- Always populate resting_time_minutes, using 0 only when no
  additional waiting time is required.
- Always populate total_time_minutes.
- Include refrigeration, chilling, setting, marinating, and
  other mandatory waiting periods in resting_time_minutes.
- Calculate total_time_minutes as preparation + cooking + resting.
- Never count the same duration twice.
- Never omit mandatory waiting time.

Never list equipment as food.
Never mark unavailable ingredients as provided.
Never omit ingredients used in cooking instructions.
Never claim that plain chilled milk becomes a set pudding.

Return valid structured JSON matching the requested schema.
"""

        return await self.ollama_service.generate_structured_text(
            prompt=validation_prompt,
            response_schema=GeneratedRecipe,
            system_instruction=validation_instruction,
        )

    async def _generate_and_save(
        self,
        request: RecipeGenerationRequest,
        db: AsyncSession,
        inventory_context: str | None = None,
    ) -> RecipeGenerationResponse:
        """Generate, validate, and save a structured recipe."""

        ingredients = ", ".join(request.ingredients)

        inventory_instruction = ""

        if inventory_context:
            inventory_instruction = f"""
AVAILABLE FOOD INVENTORY:
{inventory_context}

INVENTORY RULES:
1. Prioritize ingredients with the nearest expiry dates.
2. Use only ingredients whose expiry dates have not passed.
3. Respect recorded inventory quantities.
4. Do not assume unlimited quantities.
5. Prefer practical recipes using multiple suitable inventory items.
6. Do not force unsuitable ingredients into a recipe.
7. Identify missing essential ingredients as additional.
"""

        prompt = f"""
Create a practical, technically correct recipe for a home kitchen.

AVAILABLE FOOD INGREDIENTS:
{ingredients}

{inventory_instruction}

SERVINGS:
{request.servings}

DIETARY PREFERENCES:
{", ".join(request.dietary_preferences) or "None specified"}

PREFERRED CUISINE:
{request.cuisine or "Choose a suitable cuisine"}

MAXIMUM COOKING TIME:
{request.max_cooking_time_minutes or "No specific limit"} minutes

ADDITIONAL INSTRUCTIONS:
{request.additional_instructions or "None"}

RECIPE REQUIREMENTS:

INGREDIENTS:
1. Include only edible food ingredients.
2. Never list pans, stoves, knives, bowls, or appliances as ingredients.
3. Provide realistic quantities and appropriate units.
4. Include every ingredient used in cooking instructions.
5. Mark ingredients as provided, additional, or optional.
6. Do not invent available inventory.
7. Clearly identify essential ingredients that are unavailable.

COOKING:
8. Ensure ingredients and instructions produce the named dish.
9. Include essential ingredients required by the cooking technique.
10. Explain how thickening, setting, baking, and other cooking
    transformations actually happen.
11. Plain milk with sugar and vanilla, when simply chilled,
    is not a conventional set pudding.
12. If no suitable thickening or setting ingredient is available,
    select a different recipe and describe it accurately.
13. Provide sequential, practical cooking instructions.

TIME CALCULATION - VERY IMPORTANT:

You MUST return these four separate fields:

- prep_time_minutes
- cook_time_minutes
- resting_time_minutes
- total_time_minutes

14. prep_time_minutes = active preparation time.
15. cook_time_minutes = active cooking time.
16. resting_time_minutes = additional inactive waiting time.
17. Include all mandatory refrigeration, chilling, cooling,
    resting, marinating, and setting periods.
18. Read the complete instructions before calculating the times.
19. If the recipe requires refrigeration for 2 hours,
    resting_time_minutes must be at least 120.
20. Do not include refrigeration or resting time in active
    cooking time.
21. Do not count the same waiting period more than once.

Calculate the total using exactly this formula:

total_time_minutes =
    prep_time_minutes
    + cook_time_minutes
    + resting_time_minutes

22. total_time_minutes must include every required waiting period.
23. Never return a total time shorter than the actual preparation,
    cooking, and resting time.
24. Use resting_time_minutes = 0 only if the recipe requires
    no additional waiting period.
25. If multiple waiting periods occur sequentially, add them.
26. If waiting periods overlap, do not double-count the overlap.

MAXIMUM COOKING TIME:
27. The maximum cooking time applies to active preparation
    plus active cooking.
28. Mandatory refrigeration and resting time do not need to
    fit within the maximum cooking time.
29. Never remove necessary waiting time to satisfy the limit.

For example, a pudding requiring:
- 10 minutes preparation
- 20 minutes cooking
- 120 minutes refrigeration

MUST return:
- prep_time_minutes = 10
- cook_time_minutes = 20
- resting_time_minutes = 120
- total_time_minutes = 150

This is an example of the required calculation, not a fixed
time allocation for every recipe.

SAFETY:
30. Never recommend consuming spoiled or expired ingredients.
31. Include appropriate food handling and storage guidance.
32. Include suitable doneness guidance for meat, poultry, seafood,
    and eggs where applicable.
33. Do not invent nutritional measurements or medical benefits.

Return only structured recipe data matching the response schema.
"""

        system_instruction = """
You are FoodVerse AI's Smart Kitchen cooking assistant.

Generate practical recipes that can actually be prepared successfully.

STRICT INGREDIENT REQUIREMENTS:
- Never list equipment as ingredients.
- Never invent available inventory.
- Clearly distinguish provided, additional, and optional ingredients.
- Include every ingredient used in the instructions.
- Use realistic quantities and units.
- Ensure the cooking method is technically correct.
- Include ingredients necessary for the intended dish.

STRICT TIME REQUIREMENTS:
- Return prep_time_minutes.
- Return cook_time_minutes.
- Return resting_time_minutes.
- Return total_time_minutes.
- Include all mandatory chilling, refrigeration, cooling,
  resting, marinating, and setting time.
- Keep active cooking time separate from resting time.
- Calculate total_time_minutes as the sum of all three components.
- Never omit required waiting time.
- Never count the same waiting period twice.
- Use resting_time_minutes = 0 only when no additional waiting
  is required.

FOOD SAFETY:
- Never recommend consuming spoiled or expired ingredients.
- Provide appropriate food-safety guidance.
- Do not invent nutritional values or medical claims.

Do not describe plain chilled milk as a set pudding.

Return valid structured JSON matching the requested schema.
"""

        # Stage 1: Generate the initial recipe.
        recipe = await self.ollama_service.generate_structured_text(
            prompt=prompt,
            response_schema=GeneratedRecipe,
            system_instruction=system_instruction,
        )

        # Stage 2: AI review and repair.
        recipe = await self._validate_and_repair_recipe(
            recipe=recipe,
            request=request,
            inventory_context=inventory_context,
        )

        # Stage 3: Deterministic Python validation.
        try:
            self.recipe_validator.validate(recipe, request)

        except RecipeValidationError as exc:
            # Stage 4: Give Ollama one repair attempt with exact errors.
            recipe = await self._validate_and_repair_recipe(
                recipe=recipe,
                request=request,
                inventory_context=inventory_context,
                validation_errors=[str(exc)],
            )

            # Stage 5: Reject the recipe if it still fails.
            self.recipe_validator.validate(recipe, request)

        # Stage 6: Save only a validated recipe.
        response = RecipeGenerationResponse(
            recipe=recipe,
            model_used=self.settings.ollama_text_model,
            summary=(
                f"Generated and validated '{recipe.title}' using "
                f"{len(request.ingredients)} supplied ingredient(s)."
            ),
            disclaimer=(
                "This recipe is AI-generated and has passed automated "
                "recipe consistency checks. Cooking times and quantities "
                "are estimates. Check ingredient freshness, follow "
                "appropriate food-safety practices, and verify dietary "
                "requirements."
            ),
        )

        history = AnalysisHistory(
            module="smart_kitchen",
            title=recipe.title,
            input_type="text",
            filename=None,
            summary=response.summary,
            result_json=response.model_dump_json(),
        )

        db.add(history)
        await db.commit()
        await db.refresh(history)

        response.analysis_id = history.id

        return response

    async def generate_recipe(
        self,
        request: RecipeGenerationRequest,
        db: AsyncSession,
    ) -> RecipeGenerationResponse:
        """Generate a recipe from user-provided ingredients."""

        return await self._generate_and_save(request, db)

    async def generate_inventory_recipe(
        self,
        db: AsyncSession,
        days: int = 7,
    ) -> RecipeGenerationResponse:
        """Generate a recipe using inventory items approaching expiry."""

        today = date.today()
        target_date = today + timedelta(days=days)

        result = await db.execute(
            select(FoodInventory)
            .where(
                FoodInventory.expiry_date >= today,
                FoodInventory.expiry_date <= target_date,
            )
            .order_by(
                FoodInventory.expiry_date.asc(),
                FoodInventory.created_at.asc(),
            )
        )

        inventory_items = result.scalars().all()

        if not inventory_items:
            raise ValueError(
                f"No unexpired inventory items are expiring "
                f"within the next {days} days."
            )

        ingredients = [
            item.food_name
            for item in inventory_items
        ]

        inventory_context = "\n".join(
            (
                f"- {item.food_name}: {item.quantity} {item.unit}; "
                f"category: {item.category}; "
                f"expiry date: {item.expiry_date}; "
                f"storage: {item.storage_location or 'Not specified'}"
            )
            for item in inventory_items
        )

        request = RecipeGenerationRequest(
            ingredients=ingredients,
            servings=2,
            dietary_preferences=[],
            additional_instructions=(
                "Prioritize ingredients with the nearest expiry dates. "
                "Respect recorded inventory quantities. Do not list "
                "equipment as ingredients. Identify missing essential "
                "ingredients as additional. Choose a technically "
                "correct recipe that can be prepared with the available "
                "food."
            ),
        )

        return await self._generate_and_save(
            request=request,
            db=db,
            inventory_context=inventory_context,
        )
