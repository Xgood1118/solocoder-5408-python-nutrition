from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import uuid

from app.models.enums import FoodCategory


class FoodBase(BaseModel):
    name: str
    aliases: List[str] = Field(default_factory=list)
    category: FoodCategory
    calories_per_100g: float
    protein_per_100g: float
    fat_per_100g: float
    carbs_per_100g: float
    fiber_per_100g: float = 0.0
    sodium_per_100g: float = 0.0
    cholesterol_per_100g: float = 0.0
    purine_per_100g: float = 0.0
    gi_value: Optional[float] = None
    common_servings: Dict[str, float] = Field(default_factory=dict)
    image_url: Optional[str] = None
    allergens: List[str] = Field(default_factory=list)


class FoodCreate(FoodBase):
    pass


class FoodUpdate(BaseModel):
    name: Optional[str] = None
    aliases: Optional[List[str]] = None
    category: Optional[FoodCategory] = None
    calories_per_100g: Optional[float] = None
    protein_per_100g: Optional[float] = None
    fat_per_100g: Optional[float] = None
    carbs_per_100g: Optional[float] = None
    fiber_per_100g: Optional[float] = None
    sodium_per_100g: Optional[float] = None
    cholesterol_per_100g: Optional[float] = None
    purine_per_100g: Optional[float] = None
    gi_value: Optional[float] = None
    common_servings: Optional[Dict[str, float]] = None
    image_url: Optional[str] = None
    allergens: Optional[List[str]] = None


class Food(FoodBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
