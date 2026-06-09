from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import date

from app.models.enums import FeedbackColor


class DailyNutritionStats(BaseModel):
    date: str
    total_calories: float
    target_calories: float
    total_protein: float
    target_protein: float
    total_fat: float
    target_fat: float
    total_carbs: float
    target_carbs: float
    total_sodium: float
    total_purine: float
    meals_count: int
    red_meals_count: int = 0
    calories_ratio: float
    protein_ratio: float
    fat_ratio: float
    carbs_ratio: float


class CustomerWeeklyReport(BaseModel):
    customer_id: str
    customer_name: str
    week_start: str
    week_end: str
    avg_daily_calories: float
    target_calories: float
    calories_target_rate: float
    avg_protein_ratio: float
    protein_target_rate: float
    avg_fat_ratio: float
    fat_target_rate: float
    avg_carbs_ratio: float
    carbs_target_rate: float
    meal_regularity_score: float
    daily_stats: List[DailyNutritionStats]
    chronic_risks: Dict[str, Any] = Field(default_factory=dict)
    red_days_count: int = 0
    consecutive_red_days: int = 0
    overall_feedback: str


class NutritionistWeeklyReport(BaseModel):
    nutritionist_id: str
    nutritionist_name: str
    week_start: str
    week_end: str
    total_customers_count: int
    active_customers_count: int
    avg_compliance_rate: float
    high_risk_customers: List[str] = Field(default_factory=list)
    customer_reports: List[CustomerWeeklyReport] = Field(default_factory=list)


class CompanyWeeklyReport(BaseModel):
    week_start: str
    week_end: str
    total_employees: int
    active_employees: int
    avg_calories_intake: float
    calories_over_rate: float
    avg_protein_ratio: float
    avg_fat_ratio: float
    avg_carbs_ratio: float
    chronic_disease_distribution: Dict[str, int] = Field(default_factory=dict)
    nutrition_knowledge_scores: Dict[str, int] = Field(default_factory=dict)
