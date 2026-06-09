from __future__ import annotations
from typing import List, Optional
from datetime import datetime

from fastapi import HTTPException

from app.storage.memory import storage
from app.models.intervention import (
    InterventionPlan, InterventionPlanCreate, InterventionPlanUpdate,
    InterventionMessage
)
from app.models.customer import User
from app.models.enums import InterventionStatus, UserRole


class InterventionService:
    @staticmethod
    def create_plan(plan_create: InterventionPlanCreate, creator: User) -> InterventionPlan:
        plan_id = storage._gen_id()
        now = storage._now()

        plan = InterventionPlan(
            id=plan_id,
            **plan_create.model_dump(),
            status=InterventionStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )

        storage.intervention_plans[plan_id] = plan

        if plan.customer_id not in storage.customer_plans:
            storage.customer_plans[plan.customer_id] = []
        if plan_id not in storage.customer_plans[plan.customer_id]:
            storage.customer_plans[plan.customer_id].append(plan_id)

        if plan.nutritionist_id not in storage.nutritionist_plans:
            storage.nutritionist_plans[plan.nutritionist_id] = []
        if plan_id not in storage.nutritionist_plans[plan.nutritionist_id]:
            storage.nutritionist_plans[plan.nutritionist_id].append(plan_id)

        return plan

    @staticmethod
    def get_plan(plan_id: str) -> Optional[InterventionPlan]:
        return storage.intervention_plans.get(plan_id)

    @staticmethod
    def get_plan_or_404(plan_id: str) -> InterventionPlan:
        plan = storage.intervention_plans.get(plan_id)
        if not plan:
            raise HTTPException(status_code=404, detail="干预方案不存在")
        return plan

    @staticmethod
    def update_plan(
        plan_id: str,
        plan_update: InterventionPlanUpdate,
        operator: User,
    ) -> InterventionPlan:
        plan = InterventionService.get_plan_or_404(plan_id)

        update_data = plan_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(plan, key, value)

        plan.updated_at = storage._now()
        storage.intervention_plans[plan_id] = plan

        return plan

    @staticmethod
    def pause_plan(plan_id: str, reason: str = "") -> InterventionPlan:
        plan = InterventionService.get_plan_or_404(plan_id)
        if plan.status == InterventionStatus.ACTIVE:
            plan.status = InterventionStatus.PAUSED
            plan.updated_at = storage._now()
            storage.intervention_plans[plan_id] = plan
        return plan

    @staticmethod
    def resume_plan(plan_id: str) -> InterventionPlan:
        plan = InterventionService.get_plan_or_404(plan_id)
        if plan.status == InterventionStatus.PAUSED:
            plan.status = InterventionStatus.ACTIVE
            plan.updated_at = storage._now()
            storage.intervention_plans[plan_id] = plan
        return plan

    @staticmethod
    def list_customer_plans(customer_id: str, status: Optional[InterventionStatus] = None) -> List[InterventionPlan]:
        plan_ids = storage.customer_plans.get(customer_id, [])
        plans = []
        for pid in plan_ids:
            plan = storage.intervention_plans.get(pid)
            if plan and (status is None or plan.status == status):
                plans.append(plan)
        return plans

    @staticmethod
    def list_nutritionist_plans(
        nutritionist_id: str,
        status: Optional[InterventionStatus] = None,
    ) -> List[InterventionPlan]:
        plan_ids = storage.nutritionist_plans.get(nutritionist_id, [])
        plans = []
        for pid in plan_ids:
            plan = storage.intervention_plans.get(pid)
            if plan and (status is None or plan.status == status):
                plans.append(plan)
        return plans

    @staticmethod
    def add_message(
        plan_id: str,
        content: str,
        sender: User,
    ) -> InterventionMessage:
        plan = InterventionService.get_plan_or_404(plan_id)

        msg = InterventionMessage(
            id=storage._gen_id(),
            plan_id=plan_id,
            sender_id=sender.id,
            sender_role=sender.role,
            content=content,
            sent_at=storage._now(),
        )

        plan.messages.append(msg)
        plan.updated_at = storage._now()
        storage.intervention_plans[plan_id] = plan

        return msg

    @staticmethod
    def get_messages(plan_id: str) -> List[InterventionMessage]:
        plan = InterventionService.get_plan_or_404(plan_id)
        return plan.messages

    @staticmethod
    def can_access_plan(user: User, plan: InterventionPlan) -> bool:
        if user.role == UserRole.ADMIN:
            return True
        if user.role == UserRole.NUTRITIONIST:
            return plan.nutritionist_id == user.id
        if user.role == UserRole.CUSTOMER:
            return plan.customer_id == user.id
        return False

    @staticmethod
    def get_active_plan(customer_id: str) -> Optional[InterventionPlan]:
        plans = InterventionService.list_customer_plans(customer_id, status=InterventionStatus.ACTIVE)
        return plans[0] if plans else None


intervention_service = InterventionService()
