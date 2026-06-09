from __future__ import annotations
from typing import Optional
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    NUTRITIONIST = "nutritionist"
    CUSTOMER = "customer"


class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    RESIGNED = "resigned"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"


class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


class CustomerStatus(str, Enum):
    ACTIVE = "active"
    FROZEN = "frozen"
    ARCHIVED = "archived"


class MealType(str, Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"


class FoodCategory(str, Enum):
    STAPLE = "staple"
    MEAT = "meat"
    VEGETABLE = "vegetable"
    FRUIT = "fruit"
    DAIRY = "dairy"
    SOY = "soy"
    NUT = "nut"
    OIL = "oil"
    SEASONING = "seasoning"
    DRINK = "drink"
    SEAFOOD = "seafood"


class FeedbackColor(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


class ChronicDisease(str, Enum):
    DIABETES = "diabetes"
    HYPERTENSION = "hypertension"
    GOUT = "gout"


class InterventionStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class RuleStatus(str, Enum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
