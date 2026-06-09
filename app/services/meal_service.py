from __future__ import annotations
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import HTTPException

from app.storage.memory import storage
from app.models.meal import (
    Meal, MealCreate, MealNutritionSummary,
    MealFeedback, MealItem
)
from app.models.enums import FeedbackColor, MealType, ChronicDisease
from app.utils.time_utils import local_to_utc, utc_to_local_date
from app.utils.nutrition_utils import calculate_meal_feedback_color, calculate_overall_color
from app.services.food_service import food_service
from app.services.customer_service import customer_service


class MealService:
    @staticmethod
    def create_meal(meal_create: MealCreate) -> Meal:
        customer_service.get_profile_by_customer_id_or_404(meal_create.customer_id)

        meal_id = storage._gen_id()
        now = storage._now()

        items = []
        for item in meal_create.items:
            food = food_service.get_food(item.food_id)
            if not food:
                raise HTTPException(status_code=400, detail=f"食物不存在: {item.food_id}")

            grams = item.grams
            factor = grams / 100.0

            calories = food.calories_per_100g * factor
            protein = food.protein_per_100g * factor
            fat = food.fat_per_100g * factor
            carbs = food.carbs_per_100g * factor
            fiber = food.fiber_per_100g * factor
            sodium = food.sodium_per_100g * factor
            cholesterol = food.cholesterol_per_100g * factor
            purine = food.purine_per_100g * factor

            gl_value = None
            if food.gi_value is not None:
                gl_value = (food.gi_value * carbs) / 100.0

            meal_item = MealItem(
                food_id=food.id,
                food_name=food.name,
                grams=grams,
                calories=round(calories, 2),
                protein=round(protein, 2),
                fat=round(fat, 2),
                carbs=round(carbs, 2),
                fiber=round(fiber, 2),
                sodium=round(sodium, 2),
                cholesterol=round(cholesterol, 2),
                purine=round(purine, 2),
                gi_value=food.gi_value,
                gl_value=round(gl_value, 2) if gl_value is not None else None,
            )
            items.append(meal_item)

        total_calories = sum(i.calories for i in items)
        total_protein = sum(i.protein for i in items)
        total_fat = sum(i.fat for i in items)
        total_carbs = sum(i.carbs for i in items)
        total_fiber = sum(i.fiber for i in items)
        total_sodium = sum(i.sodium for i in items)
        total_cholesterol = sum(i.cholesterol for i in items)
        total_purine = sum(i.purine for i in items)
        total_gl = sum(i.gl_value for i in items if i.gl_value is not None) or None

        nutrition_summary = MealNutritionSummary(
            total_calories=round(total_calories, 2),
            total_protein=round(total_protein, 2),
            total_fat=round(total_fat, 2),
            total_carbs=round(total_carbs, 2),
            total_fiber=round(total_fiber, 2),
            total_sodium=round(total_sodium, 2),
            total_cholesterol=round(total_cholesterol, 2),
            total_purine=round(total_purine, 2),
            total_gl=round(total_gl, 2) if total_gl is not None else None,
        )

        meal_time_utc = local_to_utc(meal_create.meal_time_local, meal_create.timezone)

        meal = Meal(
            id=meal_id,
            customer_id=meal_create.customer_id,
            meal_type=meal_create.meal_type,
            meal_time_local=meal_create.meal_time_local,
            timezone=meal_create.timezone,
            items=items,
            meal_time_utc=meal_time_utc,
            nutrition_summary=nutrition_summary,
            feedback=None,
            created_at=now,
        )

        storage.meals[meal_id] = meal

        if meal_create.customer_id not in storage.customer_meals:
            storage.customer_meals[meal_create.customer_id] = []
        storage.customer_meals[meal_create.customer_id].append(meal_id)

        meal.feedback = MealService._calculate_meal_feedback(meal)
        storage.meals[meal_id] = meal

        return meal

    @staticmethod
    def _calculate_meal_feedback(meal: Meal) -> MealFeedback:
        from app.services.rule_service import rule_service

        profile = customer_service.get_profile_by_customer_id(meal.customer_id)
        if not profile or not profile.recommended:
            return MealFeedback(
                overall=FeedbackColor.GREEN,
                calories_color=FeedbackColor.GREEN,
                protein_color=FeedbackColor.GREEN,
                fat_color=FeedbackColor.GREEN,
                carbs_color=FeedbackColor.GREEN,
            )

        rec = profile.recommended
        meal_type_ratios = {
            MealType.BREAKFAST: rec.breakfast_ratio,
            MealType.LUNCH: rec.lunch_ratio,
            MealType.DINNER: rec.dinner_ratio,
            MealType.SNACK: rec.snack_ratio,
        }
        ratio = meal_type_ratios.get(meal.meal_type, 0.33)

        target_calories = rec.daily_calories * ratio
        target_protein = rec.protein_g * ratio
        target_fat = rec.fat_g * ratio
        target_carbs = rec.carbs_g * ratio

        summary = meal.nutrition_summary
        calories_color = calculate_meal_feedback_color(summary.total_calories, target_calories)
        protein_color = calculate_meal_feedback_color(summary.total_protein, target_protein)
        fat_color = calculate_meal_feedback_color(summary.total_fat, target_fat)
        carbs_color = calculate_meal_feedback_color(summary.total_carbs, target_carbs)

        overall_color = calculate_overall_color([
            calories_color, protein_color, fat_color, carbs_color
        ])

        chronic_warnings = []
        suggestions = []

        rule_results = rule_service.evaluate_meal_rules(meal, profile)
        has_high_severity = False
        has_medium_severity = False

        for result in rule_results:
            if result.triggered:
                chronic_warnings.append(result.message)
                if result.severity == "high":
                    has_high_severity = True
                elif result.severity == "medium":
                    has_medium_severity = True

        if has_high_severity:
            overall_color = "red"
        elif has_medium_severity and overall_color == "green":
            overall_color = "yellow"

        if ChronicDisease.DIABETES in profile.chronic_diseases:
            if summary.total_gl and summary.total_gl > 20:
                if not any("血糖负荷过高" in w for w in chronic_warnings):
                    chronic_warnings.append(f"血糖负荷过高 (GL={summary.total_gl:.1f})，可能导致血糖飙升")
                suggestions.append("建议减少精制碳水，增加膳食纤维摄入")
            elif summary.total_gl and summary.total_gl > 10:
                suggestions.append(f"血糖负荷中等 (GL={summary.total_gl:.1f})，注意搭配蛋白质和蔬菜")

        if ChronicDisease.HYPERTENSION in profile.chronic_diseases:
            if summary.total_sodium > 800:
                if not any("钠摄入偏高" in w for w in chronic_warnings):
                    chronic_warnings.append(f"钠摄入偏高 ({summary.total_sodium:.0f}mg)，注意控制盐摄入")
                suggestions.append("建议选择低钠食物，避免腌制食品")

        if ChronicDisease.GOUT in profile.chronic_diseases:
            if summary.total_purine > 150:
                if not any("嘌呤摄入偏高" in w for w in chronic_warnings):
                    chronic_warnings.append(f"嘌呤摄入偏高 ({summary.total_purine:.0f}mg)，可能诱发痛风")
                suggestions.append("建议减少高嘌呤食物，多喝水")

        customer_allergens = set(a.lower() for a in profile.allergens)
        allergen_foods = []
        for item in meal.items:
            food = food_service.get_food(item.food_id)
            if food:
                food_allergens = set(a.lower() for a in food.allergens)
                matched = food_allergens & customer_allergens
                if matched:
                    allergen_foods.append(f"{food.name}({', '.join(matched)})")

        if allergen_foods:
            chronic_warnings.append(
                f"⚠️ 过敏原警告：以下食物含有您的过敏原 - {', '.join(allergen_foods)}"
            )
            suggestions.append("请避免食用含有过敏原的食物，如有不适请及时就医")
            overall_color = "red"

        return MealFeedback(
            overall=FeedbackColor(overall_color),
            calories_color=FeedbackColor(calories_color),
            protein_color=FeedbackColor(protein_color),
            fat_color=FeedbackColor(fat_color),
            carbs_color=FeedbackColor(carbs_color),
            chronic_warnings=chronic_warnings,
            suggestions=suggestions,
        )

    @staticmethod
    def get_meal(meal_id: str) -> Optional[Meal]:
        return storage.meals.get(meal_id)

    @staticmethod
    def get_meal_or_404(meal_id: str) -> Meal:
        meal = storage.meals.get(meal_id)
        if not meal:
            raise HTTPException(status_code=404, detail="打卡记录不存在")
        return meal

    @staticmethod
    def list_customer_meals(
        customer_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        meal_type: Optional[MealType] = None,
        timezone: str = "Asia/Shanghai",
    ) -> List[Meal]:
        meal_ids = storage.customer_meals.get(customer_id, [])
        meals = [storage.meals[mid] for mid in meal_ids if mid in storage.meals]

        if meal_type:
            meals = [m for m in meals if m.meal_type == meal_type]

        if start_date or end_date:
            if start_date:
                start_utc = local_to_utc(f"{start_date} 00:00:00", timezone)
                meals = [m for m in meals if m.meal_time_utc >= start_utc]
            if end_date:
                end_utc = local_to_utc(f"{end_date} 23:59:59", timezone)
                meals = [m for m in meals if m.meal_time_utc <= end_utc]

        meals.sort(key=lambda m: m.meal_time_utc, reverse=True)
        return meals

    @staticmethod
    def get_daily_meals(customer_id: str, date_str: str, timezone: str = "Asia/Shanghai") -> List[Meal]:
        return MealService.list_customer_meals(
            customer_id=customer_id,
            start_date=date_str,
            end_date=date_str,
            timezone=timezone,
        )

    @staticmethod
    def get_daily_nutrition(customer_id: str, date_str: str, timezone: str = "Asia/Shanghai") -> Dict[str, Any]:
        meals = MealService.get_daily_meals(customer_id, date_str, timezone)
        total_calories = sum(m.nutrition_summary.total_calories for m in meals)
        total_protein = sum(m.nutrition_summary.total_protein for m in meals)
        total_fat = sum(m.nutrition_summary.total_fat for m in meals)
        total_carbs = sum(m.nutrition_summary.total_carbs for m in meals)
        total_sodium = sum(m.nutrition_summary.total_sodium for m in meals)
        total_purine = sum(m.nutrition_summary.total_purine for m in meals)
        total_fiber = sum(m.nutrition_summary.total_fiber for m in meals)
        total_cholesterol = sum(m.nutrition_summary.total_cholesterol for m in meals)
        total_gl = sum(m.nutrition_summary.total_gl for m in meals if m.nutrition_summary.total_gl) or None

        return {
            "date": date_str,
            "meals_count": len(meals),
            "total_calories": round(total_calories, 2),
            "total_protein": round(total_protein, 2),
            "total_fat": round(total_fat, 2),
            "total_carbs": round(total_carbs, 2),
            "total_fiber": round(total_fiber, 2),
            "total_sodium": round(total_sodium, 2),
            "total_cholesterol": round(total_cholesterol, 2),
            "total_purine": round(total_purine, 2),
            "total_gl": round(total_gl, 2) if total_gl else None,
            "meals": meals,
        }

    @staticmethod
    def can_access_meal(user, meal: Meal) -> bool:
        from app.models.enums import UserRole
        if user.role == UserRole.ADMIN:
            return True
        if user.role == UserRole.NUTRITIONIST:
            profile = customer_service.get_profile_by_customer_id(meal.customer_id)
            return profile and profile.nutritionist_id == user.id
        if user.role == UserRole.CUSTOMER:
            return meal.customer_id == user.id
        return False


meal_service = MealService()
