from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.meal import Meal, MealCreate
from app.models.customer import User
from app.models.enums import MealType, UserRole
from app.services.meal_service import meal_service
from app.services.customer_service import customer_service
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/meals", tags=["打卡流水"])


@router.post("", response_model=Meal)
def create_meal(
    meal: MealCreate,
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.CUSTOMER and meal.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权为其他客户打卡")

    profile = customer_service.get_profile_by_customer_id(meal.customer_id)
    if profile and current_user.role == UserRole.NUTRITIONIST:
        if profile.nutritionist_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权为该客户打卡")

    return meal_service.create_meal(meal)


@router.get("/{meal_id}", response_model=Meal)
def get_meal(
    meal_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    meal = meal_service.get_meal_or_404(meal_id)
    if not meal_service.can_access_meal(current_user, meal):
        raise HTTPException(status_code=403, detail="无权访问该记录")
    return meal


@router.get("/customer/{customer_id}", response_model=List[Meal])
def list_customer_meals(
    customer_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    meal_type: Optional[MealType] = None,
    timezone: str = "Asia/Shanghai",
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.CUSTOMER and customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他客户数据")

    profile = customer_service.get_profile_by_customer_id(customer_id)
    if profile and current_user.role == UserRole.NUTRITIONIST:
        if profile.nutritionist_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权访问该客户数据")

    meals = meal_service.list_customer_meals(customer_id, start_date, end_date, meal_type, timezone)
    return meals[skip:skip + limit]


@router.get("/daily/{customer_id}/{date_str}")
def get_daily_nutrition(
    customer_id: str,
    date_str: str,
    timezone: str = "Asia/Shanghai",
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.CUSTOMER and customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他客户数据")

    profile = customer_service.get_profile_by_customer_id(customer_id)
    if profile and current_user.role == UserRole.NUTRITIONIST:
        if profile.nutritionist_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权访问该客户数据")

    return meal_service.get_daily_nutrition(customer_id, date_str, timezone)
