
"""Temperature validation rules for food monitoring."""

TEMPERATURE_RULES = {
    "refrigerated": {
        "condition": "maximum",
        "limit": 5.0,
        "description": "Refrigerated food should be at or below 5°C.",
    },
    "animal_origin_refrigerated": {
        "condition": "maximum",
        "limit": 4.0,
        "description": "Refrigerated food of animal origin should be at or below 4°C.",
    },
    "frozen": {
        "condition": "maximum",
        "limit": -18.0,
        "description": "Frozen food should be at or below -18°C.",
    },
    "hot_hold_vegetarian": {
        "condition": "minimum",
        "limit": 65.0,
        "description": "Vegetarian hot-held food should be at or above 65°C.",
    },
    "hot_hold_non_vegetarian": {
        "condition": "minimum",
        "limit": 70.0,
        "description": "Non-vegetarian hot-held food should be at or above 70°C.",
    },
}


def evaluate_temperature(category: str, temperature_c: float) -> tuple[str, str]:
    """Evaluate a reading against its category's reference temperature."""

    rule = TEMPERATURE_RULES[category]
    limit = rule["limit"]

    if rule["condition"] == "maximum":
        is_safe = temperature_c <= limit
    else:
        is_safe = temperature_c >= limit

    status = "safe" if is_safe else "alert"

    return status, rule["description"]
