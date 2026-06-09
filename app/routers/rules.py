from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.rule import ChronicRule, ChronicRuleCreate, ChronicRuleUpdate, RuleEvaluationResult
from app.models.customer import User
from app.models.enums import ChronicDisease, RuleStatus, UserRole
from app.services.rule_service import rule_service
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/rules", tags=["慢性病规则"])


@router.post("", response_model=ChronicRule)
def create_rule(
    rule: ChronicRuleCreate,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN, UserRole.NUTRITIONIST])),
):
    return rule_service.create_rule(rule, current_user)


@router.get("/{rule_id}", response_model=ChronicRule)
def get_rule(
    rule_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    return rule_service.get_rule_or_404(rule_id)


@router.get("", response_model=List[ChronicRule])
def list_rules(
    disease: Optional[ChronicDisease] = None,
    status: Optional[RuleStatus] = RuleStatus.ACTIVE,
    created_by: Optional[str] = None,
    current_user: User = Depends(auth_service.get_current_user),
):
    return rule_service.list_rules(disease, status, created_by)


@router.put("/{rule_id}", response_model=ChronicRule)
def update_rule(
    rule_id: str,
    rule_update: ChronicRuleUpdate,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN, UserRole.NUTRITIONIST])),
):
    rule = rule_service.get_rule_or_404(rule_id)
    if current_user.role == UserRole.NUTRITIONIST and rule.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="无权修改他人创建的规则")
    return rule_service.update_rule(rule_id, rule_update, current_user)


@router.delete("/{rule_id}", response_model=ChronicRule)
def deprecate_rule(
    rule_id: str,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN, UserRole.NUTRITIONIST])),
):
    rule = rule_service.get_rule_or_404(rule_id)
    if current_user.role == UserRole.NUTRITIONIST and rule.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="无权操作他人创建的规则")
    return rule_service.deprecate_rule(rule_id, current_user)
