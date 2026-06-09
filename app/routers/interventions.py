from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException

from app.models.intervention import (
    InterventionPlan, InterventionPlanCreate, InterventionPlanUpdate,
    InterventionMessage
)
from app.models.customer import User
from app.models.enums import InterventionStatus, UserRole
from app.services.intervention_service import intervention_service
from app.services.customer_service import customer_service
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/interventions", tags=["干预方案"])


@router.post("", response_model=InterventionPlan)
def create_plan(
    plan: InterventionPlanCreate,
    current_user: User = Depends(auth_service.require_roles([UserRole.NUTRITIONIST, UserRole.ADMIN])),
):
    if current_user.role == UserRole.NUTRITIONIST:
        plan.nutritionist_id = current_user.id
        profile = customer_service.get_profile_by_customer_id(plan.customer_id)
        if profile and profile.nutritionist_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权为该客户创建方案")
    return intervention_service.create_plan(plan, current_user)


@router.get("/{plan_id}", response_model=InterventionPlan)
def get_plan(
    plan_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    plan = intervention_service.get_plan_or_404(plan_id)
    if not intervention_service.can_access_plan(current_user, plan):
        raise HTTPException(status_code=403, detail="无权访问该方案")
    return plan


@router.get("/customer/{customer_id}", response_model=List[InterventionPlan])
def list_customer_plans(
    customer_id: str,
    status: Optional[InterventionStatus] = None,
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.CUSTOMER and customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他客户数据")

    if current_user.role == UserRole.NUTRITIONIST:
        profile = customer_service.get_profile_by_customer_id(customer_id)
        if profile and profile.nutritionist_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权访问该客户数据")

    return intervention_service.list_customer_plans(customer_id, status)


@router.get("/nutritionist/{nutritionist_id}", response_model=List[InterventionPlan])
def list_nutritionist_plans(
    nutritionist_id: str,
    status: Optional[InterventionStatus] = None,
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.NUTRITIONIST and nutritionist_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他营养师数据")
    if current_user.role == UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="权限不足")

    return intervention_service.list_nutritionist_plans(nutritionist_id, status)


@router.put("/{plan_id}", response_model=InterventionPlan)
def update_plan(
    plan_id: str,
    plan_update: InterventionPlanUpdate,
    current_user: User = Depends(auth_service.get_current_user),
):
    plan = intervention_service.get_plan_or_404(plan_id)
    if not intervention_service.can_access_plan(current_user, plan):
        raise HTTPException(status_code=403, detail="无权修改该方案")
    if current_user.role == UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="客户不能修改干预方案")

    return intervention_service.update_plan(plan_id, plan_update, current_user)


@router.post("/{plan_id}/pause", response_model=InterventionPlan)
def pause_plan(
    plan_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    plan = intervention_service.get_plan_or_404(plan_id)
    if not intervention_service.can_access_plan(current_user, plan):
        raise HTTPException(status_code=403, detail="无权操作该方案")
    return intervention_service.pause_plan(plan_id, "手动暂停")


@router.post("/{plan_id}/resume", response_model=InterventionPlan)
def resume_plan(
    plan_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    plan = intervention_service.get_plan_or_404(plan_id)
    if not intervention_service.can_access_plan(current_user, plan):
        raise HTTPException(status_code=403, detail="无权操作该方案")
    if current_user.role == UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="客户不能恢复干预方案")
    return intervention_service.resume_plan(plan_id)


@router.post("/{plan_id}/messages", response_model=InterventionMessage)
def add_message(
    plan_id: str,
    content: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    plan = intervention_service.get_plan_or_404(plan_id)
    if not intervention_service.can_access_plan(current_user, plan):
        raise HTTPException(status_code=403, detail="无权访问该方案")
    return intervention_service.add_message(plan_id, content, current_user)


@router.get("/{plan_id}/messages", response_model=List[InterventionMessage])
def get_messages(
    plan_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    plan = intervention_service.get_plan_or_404(plan_id)
    if not intervention_service.can_access_plan(current_user, plan):
        raise HTTPException(status_code=403, detail="无权访问该方案")
    return intervention_service.get_messages(plan_id)
