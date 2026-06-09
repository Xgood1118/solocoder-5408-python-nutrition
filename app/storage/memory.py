from __future__ import annotations
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
import threading

from app.models.food import Food, FoodCreate, FoodUpdate
from app.models.customer import (
    User, UserCreate, CustomerProfile, CustomerProfileCreate,
    CustomerProfileUpdate, AuditLogEntry
)
from app.models.meal import Meal, MealCreate
from app.models.rule import ChronicRule, ChronicRuleCreate, ChronicRuleUpdate
from app.models.intervention import InterventionPlan, InterventionPlanCreate, InterventionMessage


class MemoryStorage:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init_storage()
        return cls._instance

    def _init_storage(self):
        self.users: Dict[str, User] = {}
        self.username_index: Dict[str, str] = {}
        self.password_hashes: Dict[str, str] = {}

        self.foods: Dict[str, Food] = {}
        self.food_name_index: Dict[str, str] = {}
        self.food_alias_index: Dict[str, List[str]] = {}
        self.food_pinyin_index: Dict[str, List[str]] = {}
        self.food_category_index: Dict[str, List[str]] = {}

        self.customer_profiles: Dict[str, CustomerProfile] = {}
        self.customer_id_to_profile: Dict[str, str] = {}
        self.audit_logs: Dict[str, List[AuditLogEntry]] = {}
        self.nutritionist_customers: Dict[str, List[str]] = {}

        self.meals: Dict[str, Meal] = {}
        self.customer_meals: Dict[str, List[str]] = {}

        self.rules: Dict[str, ChronicRule] = {}
        self.disease_rules: Dict[str, List[str]] = {}
        self.creator_rules: Dict[str, List[str]] = {}

        self.intervention_plans: Dict[str, InterventionPlan] = {}
        self.customer_plans: Dict[str, List[str]] = {}
        self.nutritionist_plans: Dict[str, List[str]] = {}

    def _gen_id(self) -> str:
        return uuid.uuid4().hex

    def _now(self) -> datetime:
        return datetime.utcnow()


storage = MemoryStorage()
