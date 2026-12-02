
"""Pydantic schemas for Smart Kitchen recipe generation."""

from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)


class RecipeGenerationRequest(BaseModel):
    """Input supplied by the user to generate a recipe."""

    ingredients: list[str] = Field(
        ...,
        min_length=1,
        max_length=30,
        description="Ingredients available to the user.",
    )

    servings: int = Field(default=2, ge=1, le=20)

    dietary_preferences: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Examples: vegetarian, vegan, gluten-free.",
    )

    cuisine: str | None = Field(default=None, max_length=80)

    max_cooking_time_minutes: int | None = Field(
        default=None,
        gt=0,
        le=600,
    )

    additional_instructions: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator("ingredients")
    @classmethod
    def validate_ingredients(cls, values: list[str]) -> list[str]:
        cleaned = []

        for value in values:
            ingredient = value.strip()

            if not ingredient:
                raise ValueError("Ingredient names cannot be blank.")

            if ingredient.lower() not in [
                item.lower() for item in cleaned
            ]:
                cleaned.append(ingredient)

        if not cleaned:
            raise ValueError("At least one valid ingredient is required.")

        return cleaned

    @field_validator("dietary_preferences")
    @classmethod
    def clean_dietary_preferences(
        cls,
        values: list[str],
    ) -> list[str]:
        return [
            value.strip()
            for value in values
            if value.strip()
        ]

    @model_validator(mode="after")
    def validate_instructions(self):
        if self.additional_instructions is not None:
            self.additional_instructions = (
                self.additional_instructions.strip() or None
            )

        if self.cuisine is not None:
            self.cuisine = self.cuisine.strip() or None

        return self


class RecipeIngredient(BaseModel):
    """An ingredient with quantity and availability information."""

    name: str = Field(min_length=1)
    quantity: str = Field(min_length=1)

    notes: str | None = None

    availability: Literal[
        "provided",
        "additional",
        "optional",
    ] = Field(
        default="provided",
        description=(
            "Whether the ingredient was provided by the user, "
            "is an additional required ingredient, or is optional."
        ),
    )

    @field_validator("name", "quantity")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("This field cannot be blank.")

        return cleaned

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None

        return value.strip() or None


class RecipeStep(BaseModel):
    """One cooking instruction."""

    step_number: int = Field(ge=1)
    instruction: str = Field(min_length=1)

    duration_minutes: int | None = Field(
        default=None,
        ge=0,
        le=600,
    )

    @field_validator("instruction")
    @classmethod
    def clean_instruction(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Cooking instructions cannot be blank.")

        return cleaned


class GeneratedRecipe(BaseModel):
    """Structured recipe returned by the AI model."""

    title: str = Field(min_length=1)
    description: str = Field(min_length=1)

    servings: int = Field(ge=1)

    prep_time_minutes: int = Field(ge=0)
    cook_time_minutes: int = Field(ge=0)

    resting_time_minutes: int = Field(
        default=0,
        ge=0,
        le=600,
        description=(
            "Additional inactive time, including chilling, "
            "refrigeration, cooling, marinating, or resting."
        ),
    )

    total_time_minutes: int = Field(ge=0)

    difficulty: Literal["easy", "medium", "hard"]

    ingredients: list[RecipeIngredient] = Field(min_length=1)
    instructions: list[RecipeStep] = Field(min_length=1)

    substitutions: list[str] = Field(default_factory=list)
    dietary_notes: list[str] = Field(default_factory=list)
    safety_tips: list[str] = Field(default_factory=list)

    @field_validator("title", "description")
    @classmethod
    def clean_recipe_text(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Recipe text cannot be blank.")

        return cleaned

    @model_validator(mode="after")
    def validate_recipe_consistency(self):
        # Cooking steps must be numbered consecutively from 1.
        expected_numbers = list(
            range(1, len(self.instructions) + 1)
        )

        actual_numbers = [
            step.step_number for step in self.instructions
        ]

        if actual_numbers != expected_numbers:
            raise ValueError(
                "Recipe instructions must be numbered consecutively "
                "starting from 1."
            )

        # Total time must include preparation, cooking, and resting.
        minimum_total = (
            self.prep_time_minutes
            + self.cook_time_minutes
            + self.resting_time_minutes
        )

        if self.total_time_minutes < minimum_total:
            raise ValueError(
                "Total time must be at least the sum of preparation, "
                "cooking, and resting time."
            )

        return self


class RecipeGenerationResponse(BaseModel):
    """API response containing the generated recipe."""

    analysis_id: int | None = None
    recipe: GeneratedRecipe
    model_used: str
    summary: str
    disclaimer: str
