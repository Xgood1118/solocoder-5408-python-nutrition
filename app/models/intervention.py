from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

from app.models.enums import InterventionStatus


class InterventionPlanBase(BaseModel):
    customer_id: str
    nutritionist_id: str
    title: str
    description: str
    goals: List[str] = Field(default_factory=list)
    dietary_recommendations: List[str] = Field(default_factory=list)
    exercise_recommendations: List[str] = Field(default_factory=list)
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class InterventionPlanCreate(InterventionPlanBase):
    pass


class InterventionPlanUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    goals: Optional[List[str]] = None
    dietary_recommendations: Optional[List[str]] = None
    exercise_recommendations: Optional[List[str]] = None
    status: Optional[InterventionStatus] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class InterventionMessage(BaseModel):
    id: str
    plan_id: str
    sender_id: str
    sender_role: str
    content: str
    sent_at: datetime
    read: bool = False


class InterventionPlan(InterventionPlanBase):
    id: str
    status: InterventionStatus = InterventionStatus.ACTIVE
    created_at: datetime
    updated_at: datetime
    messages: List[InterventionMessage] = Field(default_factory=list)

    class Config:
        from_attributes = True
