from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.customer import (
    CustomerProfile, CustomerProfileCreate, CustomerProfileUpdate,
    AuditLogEntry, User
)
from app.models.enums import CustomerStatus, UserRole
from app.services.customer_service import customer_service
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/customers", tags=["客户档案"])


@router.post("/profiles", response_model=CustomerProfile)
def create_profile(
    profile: CustomerProfileCreate,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN, UserRole.NUTRITIONIST])),
):
    return customer_service.create_profile(profile, current_user)


@router.get("/profiles/{profile_id}", response_model=CustomerProfile)
def get_profile(
    profile_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    profile = customer_service.get_profile_or_404(profile_id)
    if not customer_service.can_access_profile(current_user, profile):
        raise HTTPException(status_code=403, detail="无权访问该档案")
    return profile


@router.get("/by-customer/{customer_id}", response_model=CustomerProfile)
def get_profile_by_customer(
    customer_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    profile = customer_service.get_profile_by_customer_id_or_404(customer_id)
    if not customer_service.can_access_profile(current_user, profile):
        raise HTTPException(status_code=403, detail="无权访问该档案")
    return profile


@router.get("", response_model=List[CustomerProfile])
def list_profiles(
    status: Optional[CustomerStatus] = None,
    nutritionist_id: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.NUTRITIONIST and not nutritionist_id:
        nutritionist_id = current_user.id

    if current_user.role == UserRole.CUSTOMER:
        profile = customer_service.get_profile_by_customer_id(current_user.id)
        return [profile] if profile else []

    return customer_service.list_profiles(status, nutritionist_id, skip, limit)


@router.put("/profiles/{profile_id}", response_model=CustomerProfile)
def update_profile(
    profile_id: str,
    profile_update: CustomerProfileUpdate,
    current_user: User = Depends(auth_service.get_current_user),
):
    profile = customer_service.get_profile_or_404(profile_id)
    if current_user.role == UserRole.CUSTOMER and profile.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权修改该档案")
    if current_user.role == UserRole.NUTRITIONIST and profile.nutritionist_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权修改该档案")

    return customer_service.update_profile(profile_id, profile_update, current_user)


@router.get("/profiles/{profile_id}/audit-logs", response_model=List[AuditLogEntry])
def get_audit_logs(
    profile_id: str,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN, UserRole.NUTRITIONIST])),
):
    profile = customer_service.get_profile_or_404(profile_id)
    if current_user.role == UserRole.NUTRITIONIST and profile.nutritionist_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问该档案")
    return customer_service.get_audit_logs(profile_id)


@router.post("/transfer")
def transfer_customers(
    from_nutritionist_id: str,
    to_nutritionist_id: str,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN])),
):
    count = customer_service.transfer_customers(from_nutritionist_id, to_nutritionist_id, current_user)
    return {"transferred": count, "message": f"已转移 {count} 位客户"}
