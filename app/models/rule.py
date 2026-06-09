from __future__ import annotations
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime

from app.models.enums import ChronicDisease, RuleStatus


class RuleCondition(BaseModel):
    field: str
    operator: str
    value: float


class RuleAction(BaseModel):
    type: str
    message: str
    severity: str


class ChronicRuleBase(BaseModel):
    name: str
    disease: ChronicDisease
    description: str
    conditions: List[RuleCondition]
    actions: List[RuleAction]
    scope: str = "meal"


class ChronicRuleCreate(ChronicRuleBase):
    pass


class ChronicRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[List[RuleCondition]] = None
    actions: Optional[List[RuleAction]] = None
    scope: Optional[str] = None


class ChronicRule(ChronicRuleBase):
    id: str
    version: int = 1
    status: RuleStatus = RuleStatus.ACTIVE
    created_by: str
    created_by_role: str
    created_at: datetime
    updated_at: datetime
    parent_rule_id: Optional[str] = None

    class Config:
        from_attributes = True


class RuleEvaluationResult(BaseModel):
    rule_id: str
    rule_name: str
    disease: ChronicDisease
    triggered: bool
    severity: str
    message: str
    actual_value: Optional[float] = None
    threshold: Optional[float] = None
