
"""Tests for Module 2: Nutrition Estimation and Health Scoring."""

import asyncio
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from app.schemas.nutrition import (
    FoodNutritionInputItem,
    NutrientBreakdown,
)
from app.services.nutrition import NutritionService


def test_nutrition_input_rejects_zero_portion():
    """A zero-gram portion must not be accepted."""
    with pytest.raises(ValidationError):
        FoodNutritionInputItem(
            name="Paneer",
            quantity=1,
            portion_grams=0,
        )


def test_nutrition_input_rejects_empty_food_name():
    """Food names must contain non-whitespace characters."""
    with pytest.raises(ValidationError):
        FoodNutritionInputItem(
            name="   ",
            quantity=1,
            portion_grams=100,
        )


def test_health_score_rewards_balanced_nutrients():
    """A nutrient-rich serving should receive a higher score."""
    nutrients = NutrientBreakdown(
        calories_kcal=250,
        protein_g=15,
        carbohydrates_g=30,
        fat_g=8,
        fiber_g=6,
        sugar_g=4,
        sodium_mg=100,
        saturated_fat_g=2,
    )

    report = NutritionService.calculate_health_score(nutrients)

    assert report.score == 100
    assert report.rating_label == "Excellent"
    assert len(report.criteria_breakdown) > 0


def test_health_score_penalizes_high_sugar_and_sodium():
    """High sugar and sodium should reduce the score."""
    nutrients = NutrientBreakdown(
        calories_kcal=400,
        protein_g=3,
        carbohydrates_g=60,
        fat_g=15,
        fiber_g=1,
        sugar_g=25,
        sodium_mg=900,
        saturated_fat_g=5,
    )

    report = NutritionService.calculate_health_score(nutrients)

    assert report.score == 45
    assert report.rating_label == "Needs Balance"
    assert len(report.recommendations) > 0


def test_estimate_item_scales_nutrients_to_confirmed_portion():
    """A 200 g serving should contain twice the per-100 g nutrients."""
    service = NutritionService()

    service.lookup_food = AsyncMock(return_value={
        "matched_food_name": "Paneer",
        "nutrients_per_100g": {
            "calories_kcal": 265,
            "protein_g": 18,
            "carbohydrates_g": 2,
            "fat_g": 21,
            "fiber_g": 0,
            "sugar_g": 1,
            "sodium_mg": 18,
            "saturated_fat_g": 14,
        },
        "data_source": "usda_fdc",
        "source_status": "verified_database",
        "source_id": "12345",
    })

    item = FoodNutritionInputItem(
        name="Paneer",
        quantity=1,
        portion_grams=200,
    )

    result = asyncio.run(service.estimate_item(item, None))

    assert result.effective_portion_grams == 200
    assert result.nutrients.calories_kcal == 530
    assert result.nutrients.protein_g == 36
    assert result.data_source == "usda_fdc"
    assert result.needs_portion_confirmation is False


def test_estimate_item_requests_portion_confirmation():
    """Without a serving weight, the service must not invent nutrient totals."""
    service = NutritionService()

    service.lookup_food = AsyncMock(return_value={
        "matched_food_name": "Paneer",
        "nutrients_per_100g": {"calories_kcal": 265},
        "data_source": "usda_fdc",
        "source_status": "verified_database",
        "source_id": "12345",
    })

    item = FoodNutritionInputItem(
        name="Paneer",
        quantity=1,
    )

    result = asyncio.run(service.estimate_item(item, None))

    assert result.nutrients is None
    assert result.needs_portion_confirmation is True
    assert result.effective_portion_grams == 0
