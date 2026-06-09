from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr
from datetime import datetime

from app.models.enums import (
    UserRole, UserStatus, Gender, ActivityLevel, CustomerStatus,
    ChronicDisease
)


class UserBase(BaseModel):
    username: str
    role: UserRole


class UserCreate(UserBase):
    password: str
    email: Optional[str] = None
    phone: Optional[str] = None
    real_name: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class User(UserBase):
    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    real_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserWithToken(BaseModel):
    user: User
    access_token: str
    token_type: str = "bearer"


class CustomerProfileBase(BaseModel):
    height_cm: float
    weight_kg: float
    age: int
    gender: Gender
    activity_level: ActivityLevel
    chronic_diseases: List[ChronicDisease] = Field(default_factory=list)
    allergens: List[str] = Field(default_factory=list)
    target_weight_kg: Optional[float] = None
    timezone: str = "Asia/Shanghai"


class CustomerProfileCreate(CustomerProfileBase):
    customer_id: str
    nutritionist_id: Optional[str] = None


class CustomerProfileUpdate(BaseModel):
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    age: Optional[int] = None
    gender: Optional[Gender] = None
    activity_level: Optional[ActivityLevel] = None
    chronic_diseases: Optional[List[ChronicDisease]] = None
    allergens: Optional[List[str]] = None
    target_weight_kg: Optional[float] = None
    timezone: Optional[str] = None
    status: Optional[CustomerStatus] = None
    nutritionist_id: Optional[str] = None


class RecommendedIntake(BaseModel):
    daily_calories: float
    protein_ratio: float
    fat_ratio: float
    carbs_ratio: float
    protein_g: float
    fat_g: float
    carbs_g: float
    meals_per_day: int
    breakfast_ratio: float
    lunch_ratio: float
    dinner_ratio: float
    snack_ratio: float


class CustomerProfile(CustomerProfileBase):
    id: str
    customer_id: str
    nutritionist_id: Optional[str] = None
    status: CustomerStatus = CustomerStatus.ACTIVE
    recommended: Optional[RecommendedIntake] = None
    version: int = 1
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AuditLogEntry(BaseModel):
    id: str
    profile_id: str
    operator_id: str
    operator_role: UserRole
    field_name: str
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    changed_at: datetime
