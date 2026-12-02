
"""Deterministic quality validation for generated recipes."""

import re

from app.schemas.recipes import (
    GeneratedRecipe,
    RecipeGenerationRequest,
)


class RecipeValidationError(ValueError):
    """Raised when a generated recipe fails quality validation."""


class RecipeValidator:
    """Validate recipe consistency before saving it."""

    EQUIPMENT_TERMS = {
        "pan",
        "saucepan",
        "pot",
        "stove",
        "oven",
        "microwave",
        "knife",
        "bowl",
        "spoon",
        "fork",
        "whisk",
        "spatula",
        "refrigerator",
        "fridge",
        "blender",
        "mixer",
        "tray",
        "plate",
        "cup",
        "dish",
        "strainer",
    }

    THICKENING_TERMS = {
        "cornstarch",
        "corn flour",
        "flour",
        "custard powder",
        "gelatin",
        "agar agar",
        "arrowroot",
        "tapioca starch",
        "tapioca flour",
        "pudding mix",
    }

    SETTING_DESSERT_TERMS = {
        "pudding",
        "custard",
        "jelly",
        "gelatin dessert",
        "mousse",
        "milk pudding",
    }

    FOOD_TERMS = {
        "milk",
        "sugar",
        "salt",
        "flour",
        "butter",
        "oil",
        "water",
        "egg",
        "eggs",
        "vanilla",
        "vanilla extract",
        "cornstarch",
        "corn flour",
        "cream",
        "cheese",
        "onion",
        "garlic",
        "tomato",
        "potato",
        "rice",
        "lemon",
        "pepper",
        "gelatin",
        "agar agar",
        "cocoa",
        "chocolate",
    }

    @staticmethod
    def _normalize_name(name: str) -> str:
        """Normalize ingredient names for reliable comparison."""

        normalized = re.sub(
            r"[^a-z0-9\s]",
            " ",
            name.lower(),
        )

        normalized = re.sub(r"\s+", " ", normalized).strip()

        # Handle common English plural forms.
        words = []

        for word in normalized.split():
            if len(word) > 3 and word.endswith("ies"):
                word = word[:-3] + "y"
            elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
                word = word[:-1]

            words.append(word)

        return " ".join(words)

    @classmethod
    def _names_match(
        cls,
        first: str,
        second: str,
    ) -> bool:
        """
        Compare ingredient names while allowing common variations.

        Examples:
        - oil / olive oil
        - tomato / tomatoes
        - egg / eggs
        - pepper / bell pepper
        """

        first_normalized = cls._normalize_name(first)
        second_normalized = cls._normalize_name(second)

        if not first_normalized or not second_normalized:
            return False

        if first_normalized == second_normalized:
            return True

        # Allow a complete ingredient phrase within a longer name.
        first_pattern = (
            r"(?<!\w)"
            + re.escape(first_normalized)
            + r"(?!\w)"
        )

        second_pattern = (
            r"(?<!\w)"
            + re.escape(second_normalized)
            + r"(?!\w)"
        )

        return bool(
            re.search(first_pattern, second_normalized)
            or re.search(second_pattern, first_normalized)
        )

    def validate(
        self,
        recipe: GeneratedRecipe,
        request: RecipeGenerationRequest,
    ) -> None:
        """Validate a recipe and raise an error for serious issues."""

        errors = []

        errors.extend(self._check_equipment(recipe))
        errors.extend(self._check_instruction_ingredients(recipe))
        errors.extend(self._check_availability(recipe, request))
        errors.extend(self._check_thickening(recipe))
        errors.extend(self._check_total_time(recipe))

        if errors:
            raise RecipeValidationError(
                "Recipe validation failed: "
                + "; ".join(errors)
            )

    def _check_equipment(
        self,
        recipe: GeneratedRecipe,
    ) -> list[str]:
        """Detect cooking equipment incorrectly listed as ingredients."""

        errors = []

        for ingredient in recipe.ingredients:
            name = self._normalize_name(ingredient.name)

            if name in self.EQUIPMENT_TERMS:
                errors.append(
                    f"'{ingredient.name}' is equipment, not a food ingredient"
                )

        return errors

    def _check_instruction_ingredients(
        self,
        recipe: GeneratedRecipe,
    ) -> list[str]:
        """Detect likely food ingredients used but not listed."""

        errors = []

        listed_names = [
            ingredient.name
            for ingredient in recipe.ingredients
        ]

        instruction_text = " ".join(
            step.instruction.lower()
            for step in recipe.instructions
        )

        for term in self.FOOD_TERMS:
            pattern = (
                r"(?<!\w)"
                + re.escape(term)
                + r"(?!\w)"
            )

            if not re.search(pattern, instruction_text):
                continue

            already_listed = any(
                self._names_match(term, name)
                for name in listed_names
            )

            if not already_listed:
                errors.append(
                    f"Instruction uses '{term}', but it is missing "
                    "from the ingredients list"
                )

        return errors

    def _check_availability(
        self,
        recipe: GeneratedRecipe,
        request: RecipeGenerationRequest,
    ) -> list[str]:
        """Check whether provided ingredients are labeled correctly."""

        errors = []

        supplied = request.ingredients

        for ingredient in recipe.ingredients:
            name = ingredient.name

            was_supplied = any(
                self._names_match(name, supplied_name)
                for supplied_name in supplied
            )

            if (
                was_supplied
                and ingredient.availability != "provided"
            ):
                errors.append(
                    f"'{ingredient.name}' was supplied but is not "
                    "marked as provided"
                )

            if (
                ingredient.availability == "provided"
                and not was_supplied
            ):
                errors.append(
                    f"'{ingredient.name}' is marked provided but "
                    "was not supplied in the request"
                )

        return errors

    def _check_thickening(
        self,
        recipe: GeneratedRecipe,
    ) -> list[str]:
        """Check whether setting desserts have a suitable setting method."""

        errors = []

        title_description = (
            recipe.title + " " + recipe.description
        ).lower()

        is_setting_dessert = any(
            term in title_description
            for term in self.SETTING_DESSERT_TERMS
        )

        if not is_setting_dessert:
            return errors

        ingredient_names = " ".join(
            ingredient.name.lower()
            for ingredient in recipe.ingredients
        )

        has_thickener = any(
            term in ingredient_names
            for term in self.THICKENING_TERMS
        )

        instruction_text = " ".join(
            step.instruction.lower()
            for step in recipe.instructions
        )

        describes_thickening = any(
            phrase in instruction_text
            for phrase in (
                "thicken",
                "thickens",
                "thickened",
                "until creamy",
                "until set",
                "until it sets",
                "until it thickens",
            )
        )

        if describes_thickening and not has_thickener:
            errors.append(
                "Recipe describes a thickened or set dessert "
                "but does not list a suitable thickening or "
                "setting ingredient"
            )

        has_setting_method = (
            has_thickener
            or any(
                term in instruction_text
                for term in (
                    "bake until set",
                    "cook until set",
                    "egg yolk",
                    "egg yolks",
                )
            )
        )

        if not has_setting_method:
            errors.append(
                "Recipe is described as a pudding or set dessert "
                "but has no identifiable setting method. Add a "
                "suitable setting ingredient and method, or rename "
                "it as a chilled milk dessert."
            )

        return errors

    def _check_total_time(
        self,
        recipe: GeneratedRecipe,
    ) -> list[str]:
        """Ensure total time includes preparation and cooking time."""

        errors = []

        minimum_time = (
            recipe.prep_time_minutes
            + recipe.cook_time_minutes
            + recipe.resting_time_minutes
        )

        if recipe.total_time_minutes < minimum_time:
            errors.append(
                f"Total time is {recipe.total_time_minutes} minutes, "
                f"but preparation, cooking, and resting require "
                f"at least {minimum_time} minutes"
            )

        return errors
