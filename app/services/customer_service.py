from __future__ import annotations
from typing import List, Optional
from datetime import datetime

from fastapi import HTTPException

from app.storage.memory import storage
from app.models.customer import (
    CustomerProfile, CustomerProfileCreate, CustomerProfileUpdate,
    AuditLogEntry, User
)
from app.models.enums import CustomerStatus, UserRole
from app.utils.nutrition_utils import calculate_recommended_intake


class CustomerService:
    @staticmethod
    def create_profile(profile_create: CustomerProfileCreate, operator: User) -> CustomerProfile:
        customer_id = profile_create.customer_id

        if customer_id in storage.customer_id_to_profile:
            raise HTTPException(status_code=400, detail="该客户已有档案")

        profile_id = storage._gen_id()
        now = storage._now()

        recommended = calculate_recommended_intake(profile_create)

        profile = CustomerProfile(
            id=profile_id,
            **profile_create.model_dump(),
            status=CustomerStatus.ACTIVE,
            recommended=recommended,
            version=1,
            created_at=now,
            updated_at=now,
        )

        storage.customer_profiles[profile_id] = profile
        storage.customer_id_to_profile[customer_id] = profile_id
        storage.audit_logs[profile_id] = []

        if profile_create.nutritionist_id:
            if profile_create.nutritionist_id not in storage.nutritionist_customers:
                storage.nutritionist_customers[profile_create.nutritionist_id] = []
            if customer_id not in storage.nutritionist_customers[profile_create.nutritionist_id]:
                storage.nutritionist_customers[profile_create.nutritionist_id].append(customer_id)

        CustomerService._add_audit_log(
            profile_id=profile_id,
            operator=operator,
            field_name="profile",
            old_value=None,
            new_value="created",
        )

        return profile

    @staticmethod
    def get_profile_by_customer_id(customer_id: str) -> Optional[CustomerProfile]:
        profile_id = storage.customer_id_to_profile.get(customer_id)
        if not profile_id:
            return None
        return storage.customer_profiles.get(profile_id)

    @staticmethod
    def get_profile_or_404(profile_id: str) -> CustomerProfile:
        profile = storage.customer_profiles.get(profile_id)
        if not profile:
            raise HTTPException(status_code=404, detail="客户档案不存在")
        return profile

    @staticmethod
    def get_profile_by_customer_id_or_404(customer_id: str) -> CustomerProfile:
        profile = CustomerService.get_profile_by_customer_id(customer_id)
        if not profile:
            raise HTTPException(status_code=404, detail="客户档案不存在")
        return profile

    @staticmethod
    def update_profile(
        profile_id: str,
        profile_update: CustomerProfileUpdate,
        operator: User,
    ) -> CustomerProfile:
        profile = CustomerService.get_profile_or_404(profile_id)
        update_data = profile_update.model_dump(exclude_unset=True)

        if not update_data:
            return profile

        old_nutritionist = profile.nutritionist_id
        old_status = profile.status

        for field_name, new_value in update_data.items():
            old_value = getattr(profile, field_name)
            if old_value != new_value:
                setattr(profile, field_name, new_value)
                CustomerService._add_audit_log(
                    profile_id=profile_id,
                    operator=operator,
                    field_name=field_name,
                    old_value=str(old_value),
                    new_value=str(new_value),
                )

        if any(k in update_data for k in [
            "height_cm", "weight_kg", "age", "gender", "activity_level", "target_weight_kg"
        ]):
            profile.recommended = calculate_recommended_intake(profile)

        if "nutritionist_id" in update_data and old_nutritionist != profile.nutritionist_id:
            if old_nutritionist and old_nutritionist in storage.nutritionist_customers:
                if profile.customer_id in storage.nutritionist_customers[old_nutritionist]:
                    storage.nutritionist_customers[old_nutritionist].remove(profile.customer_id)

            if profile.nutritionist_id:
                if profile.nutritionist_id not in storage.nutritionist_customers:
                    storage.nutritionist_customers[profile.nutritionist_id] = []
                if profile.customer_id not in storage.nutritionist_customers[profile.nutritionist_id]:
                    storage.nutritionist_customers[profile.nutritionist_id].append(profile.customer_id)

        if "status" in update_data and old_status != profile.status:
            if profile.status == CustomerStatus.FROZEN:
                CustomerService._pause_active_interventions(profile.customer_id)

        profile.version += 1
        profile.updated_at = storage._now()
        storage.customer_profiles[profile_id] = profile

        return profile

    @staticmethod
    def _pause_active_interventions(customer_id: str):
        from app.services.intervention_service import intervention_service
        plan_ids = storage.customer_plans.get(customer_id, [])
        for plan_id in plan_ids:
            plan = storage.intervention_plans.get(plan_id)
            if plan and plan.status == "active":
                try:
                    intervention_service.pause_plan(plan_id, reason="客户档案已冻结")
                except Exception:
                    pass

    @staticmethod
    def _add_audit_log(
        profile_id: str,
        operator: User,
        field_name: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
    ):
        log_entry = AuditLogEntry(
            id=storage._gen_id(),
            profile_id=profile_id,
            operator_id=operator.id,
            operator_role=operator.role,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
            changed_at=storage._now(),
        )
        if profile_id not in storage.audit_logs:
            storage.audit_logs[profile_id] = []
        storage.audit_logs[profile_id].append(log_entry)

    @staticmethod
    def list_profiles(
        status: Optional[CustomerStatus] = None,
        nutritionist_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[CustomerProfile]:
        profiles = []

        if nutritionist_id:
            customer_ids = storage.nutritionist_customers.get(nutritionist_id, [])
            for cid in customer_ids:
                profile = CustomerService.get_profile_by_customer_id(cid)
                if profile:
                    profiles.append(profile)
        else:
            profiles = list(storage.customer_profiles.values())

        if status:
            profiles = [p for p in profiles if p.status == status]

        return profiles[skip:skip + limit]

    @staticmethod
    def get_audit_logs(profile_id: str) -> List[AuditLogEntry]:
        CustomerService.get_profile_or_404(profile_id)
        return storage.audit_logs.get(profile_id, [])

    @staticmethod
    def can_access_profile(user: User, profile: CustomerProfile) -> bool:
        if user.role == UserRole.ADMIN:
            return True
        if user.role == UserRole.NUTRITIONIST:
            return profile.nutritionist_id == user.id
        if user.role == UserRole.CUSTOMER:
            return profile.customer_id == user.id
        return False

    @staticmethod
    def transfer_customers(from_nutritionist_id: str, to_nutritionist_id: str, operator: User) -> int:
        customer_ids = storage.nutritionist_customers.get(from_nutritionist_id, [])
        transferred = 0

        for customer_id in customer_ids:
            profile = CustomerService.get_profile_by_customer_id(customer_id)
            if profile and profile.status == CustomerStatus.ACTIVE:
                CustomerService.update_profile(
                    profile.id,
                    CustomerProfileUpdate(nutritionist_id=to_nutritionist_id),
                    operator,
                )
                transferred += 1

        return transferred

    @staticmethod
    def count_by_nutritionist(nutritionist_id: str, status: Optional[CustomerStatus] = None) -> int:
        profiles = CustomerService.list_profiles(nutritionist_id=nutritionist_id, status=status)
        return len(profiles)


customer_service = CustomerService()
