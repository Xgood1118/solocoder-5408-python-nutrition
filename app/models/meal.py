from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

from app.models.enums import MealType, FeedbackColor


class MealItem(BaseModel):
    food_id: str
    food_name: str
    grams: float
    calories: float
    protein: float
    fat: float
    carbs: float
    fiber: float
    sodium: float
    cholesterol: float
    purine: float
    gi_value: Optional[float] = None
    gl_value: Optional[float] = None


class MealBase(BaseModel):
    customer_id: str
    meal_type: MealType
    meal_time_local: str
    timezone: str = "Asia/Shanghai"
    items: List[MealItem]


class MealCreate(MealBase):
    pass


class MealNutritionSummary(BaseModel):
    total_calories: float
    total_protein: float
    total_fat: float
    total_carbs: float
    total_fiber: float
    total_sodium: float
    total_cholesterol: float
    total_purine: float
    total_gl: Optional[float] = None


class MealFeedback(BaseModel):
    overall: FeedbackColor
    calories_color: FeedbackColor
    protein_color: FeedbackColor
    fat_color: FeedbackColor
    carbs_color: FeedbackColor
    chronic_warnings: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)


class Meal(MealBase):
    id: str
    meal_time_utc: datetime
    nutrition_summary: MealNutritionSummary
    feedback: Optional[MealFeedback] = None
    created_at: datetime

    class Config:
        from_attributes = True
