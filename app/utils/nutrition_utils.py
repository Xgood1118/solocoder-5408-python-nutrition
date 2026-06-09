from app.models.customer import RecommendedIntake, CustomerProfileBase
from app.models.enums import Gender, ActivityLevel


def calculate_bmr(weight_kg: float, height_cm: float, age: int, gender: Gender) -> float:
    if gender == Gender.MALE:
        bmr = 88.362 + (13.397 * weight_kg) + (4.799 * height_cm) - (5.677 * age)
    else:
        bmr = 447.593 + (9.247 * weight_kg) + (3.098 * height_cm) - (4.330 * age)
    return bmr


def get_activity_factor(activity_level: ActivityLevel) -> float:
    factors = {
        ActivityLevel.SEDENTARY: 1.2,
        ActivityLevel.LIGHT: 1.375,
        ActivityLevel.MODERATE: 1.55,
        ActivityLevel.ACTIVE: 1.725,
        ActivityLevel.VERY_ACTIVE: 1.9,
    }
    return factors.get(activity_level, 1.2)


def calculate_recommended_intake(profile: CustomerProfileBase) -> RecommendedIntake:
    bmr = calculate_bmr(profile.weight_kg, profile.height_cm, profile.age, profile.gender)
    activity_factor = get_activity_factor(profile.activity_level)
    daily_calories = bmr * activity_factor

    if profile.target_weight_kg:
        weight_diff = profile.target_weight_kg - profile.weight_kg
        if weight_diff < -2:
            daily_calories *= 0.85
        elif weight_diff < -0.5:
            daily_calories *= 0.95
        elif weight_diff > 2:
            daily_calories *= 1.15
        elif weight_diff > 0.5:
            daily_calories *= 1.05

    protein_ratio = 0.20
    fat_ratio = 0.25
    carbs_ratio = 0.55

    protein_g = (daily_calories * protein_ratio) / 4
    fat_g = (daily_calories * fat_ratio) / 9
    carbs_g = (daily_calories * carbs_ratio) / 4

    meals_per_day = 3
    breakfast_ratio = 0.30
    lunch_ratio = 0.40
    dinner_ratio = 0.30
    snack_ratio = 0.0

    return RecommendedIntake(
        daily_calories=round(daily_calories, 1),
        protein_ratio=protein_ratio,
        fat_ratio=fat_ratio,
        carbs_ratio=carbs_ratio,
        protein_g=round(protein_g, 1),
        fat_g=round(fat_g, 1),
        carbs_g=round(carbs_g, 1),
        meals_per_day=meals_per_day,
        breakfast_ratio=breakfast_ratio,
        lunch_ratio=lunch_ratio,
        dinner_ratio=dinner_ratio,
        snack_ratio=snack_ratio,
    )


def calculate_meal_feedback_color(actual: float, target: float, tolerance_low: float = 0.8, tolerance_high: float = 1.2) -> str:
    if target <= 0:
        return "green"
    ratio = actual / target
    if tolerance_low <= ratio <= tolerance_high:
        return "green"
    elif ratio < tolerance_low * 0.85 or ratio > tolerance_high * 1.15:
        return "red"
    else:
        return "yellow"


def calculate_overall_color(colors: list) -> str:
    if "red" in colors:
        return "red"
    elif "yellow" in colors:
        return "yellow"
    else:
        return "green"
