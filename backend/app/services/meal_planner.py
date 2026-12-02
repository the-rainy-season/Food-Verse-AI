
"""AI-powered meal planning service for FoodVerse AI."""

from app.schemas.meal_planner import (
    MealPlanRequest,
    MealPlanResponse,
)
from app.services.ollama_service import (
    OllamaAPIError,
    OllamaService,
)


class MealPlannerService:
    """Generate structured multi-day meal plans using Ollama."""

    def __init__(self):
        self.ollama = OllamaService()

    async def generate_meal_plan(
        self,
        request: MealPlanRequest,
    ) -> MealPlanResponse:
        """Generate and validate a meal plan with one Ollama request."""

        dietary_preferences = (
            ", ".join(request.dietary_preferences)
            if request.dietary_preferences
            else "No specific dietary restrictions"
        )

        cuisine = request.cuisine or "Any suitable cuisine"

        cooking_time = (
            f"{request.max_cooking_time_minutes} minutes maximum"
            if request.max_cooking_time_minutes
            else "No specific time limit"
        )

        additional_instructions = (
            request.additional_instructions or "None"
        )

        prompt = f"""
Create a practical {request.days}-day meal plan.

REQUEST:
- Days: {request.days}
- Servings per meal: {request.servings}
- Meals per day: {request.meals_per_day}
- Cuisine: {cuisine}
- Dietary preferences: {dietary_preferences}
- Maximum preparation + cooking time per meal: {cooking_time}
- Additional instructions: {additional_instructions}

REQUIREMENTS:

1. Generate exactly {request.days} days.
2. Generate exactly {request.meals_per_day} meals per day.
3. Every recipe must serve {request.servings} people.
4. Use recognizable, authentic recipes from the requested cuisine.
5. Respect all dietary preferences.
6. Use realistic ingredients with quantities and units.
7. Give every recipe a preparation time and cooking time in minutes.
8. Never set both preparation and cooking time to zero.
9. Keep combined preparation and cooking time within the requested
   limit when a limit is specified.
10. Give each recipe 4-6 specific, numbered cooking instructions.
11. Instructions must explain how to prepare that particular dish.
12. Do not reuse the same generic cooking instructions for different dishes.
13. Avoid unnecessary or unrelated ingredients.
14. Vary meals throughout the plan.
15. Include one or two relevant dietary or serving notes per meal.
16. Use practical ingredients commonly available in the requested region.
17. Do not invent nutritional values or make medical claims.

RECIPE ACCURACY EXAMPLES:

- Poha: rinse and drain poha, prepare tempering, cook vegetables,
  combine and finish the dish.
- Chana Masala: cook chickpeas, prepare onion-tomato masala,
  add spices and simmer.
- Palak Paneer: blanch spinach, prepare spinach gravy,
  cook the masala and add paneer.
- Idli: prepare or use idli batter, pour into moulds,
  steam and serve with sambar.

These examples explain the expected level of recipe-specific detail.
Do not repeat these recipes unless they fit the requested plan.

Return only structured data matching the supplied response schema.
Do not include Markdown formatting or text outside the structured data.
"""

        system_instruction = """
You are FoodVerse AI, an experienced chef and professional meal planner.

Generate realistic, varied recipes with accurate ingredients,
practical cooking instructions, and sensible preparation times.

Prioritize culinary accuracy over unnecessary detail.

Every recipe must have:
- A meaningful recipe title
- Relevant ingredients with quantities
- Preparation time in minutes
- Cooking time in minutes
- Four to six recipe-specific instructions
- Relevant dietary notes

Never use generic instructions for every recipe.
Never leave cooking times unspecified.
Respect the user's dietary preferences and cooking-time limit.

Return only valid structured data matching the supplied schema.
"""

        # Make exactly one generation request.
        result = await self.ollama.generate_structured_text(
            prompt=prompt,
            response_schema=MealPlanResponse,
            system_instruction=system_instruction,
        )

        # Validate the number of days.
        if len(result.days) != request.days:
            raise OllamaAPIError(
                f"Expected {request.days} days, but Ollama returned "
                f"{len(result.days)} days. Please try again.",
                502,
            )

        # Validate the number of meals per day.
        for day in result.days:
            if len(day.meals) != request.meals_per_day:
                raise OllamaAPIError(
                    f"Day {day.day} contains {len(day.meals)} meals, "
                    f"but {request.meals_per_day} were requested. "
                    "Please try again.",
                    502,
                )

        # Normalize response metadata.
        result = result.model_copy(
            update={
                "total_days": request.days,
                "servings": request.servings,
                "dietary_preferences": request.dietary_preferences,
                "cuisine": request.cuisine,
                "model_used": self.ollama.settings.ollama_text_model,
                "disclaimer": (
                    "Meal suggestions are AI-generated. Adjust ingredients "
                    "and portions to your nutritional needs, allergies, "
                    "and dietary requirements."
                ),
            }
        )

        return result


meal_planner_service = MealPlannerService()
