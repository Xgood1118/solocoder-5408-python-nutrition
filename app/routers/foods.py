from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.models.food import Food, FoodCreate, FoodUpdate
from app.models.customer import User
from app.models.enums import FoodCategory, UserRole
from app.services.food_service import food_service
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/foods", tags=["食物库"])


@router.get("/search", response_model=List[Food])
def search_foods(
    q: str = Query("", description="搜索关键词"),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(auth_service.get_current_user),
):
    return food_service.search_foods(q, limit)


@router.get("/{food_id}", response_model=Food)
def get_food(
    food_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    food = food_service.get_food(food_id)
    if not food:
        raise HTTPException(status_code=404, detail="食物不存在")
    return food


@router.get("", response_model=List[Food])
def list_foods(
    category: Optional[FoodCategory] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(auth_service.get_current_user),
):
    return food_service.list_foods(category, skip, limit)


@router.post("", response_model=Food)
def create_food(
    food: FoodCreate,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN])),
):
    return food_service.create_food(food)


@router.put("/{food_id}", response_model=Food)
def update_food(
    food_id: str,
    food_update: FoodUpdate,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN])),
):
    return food_service.update_food(food_id, food_update)


@router.delete("/{food_id}")
def delete_food(
    food_id: str,
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN])),
):
    if not food_service.delete_food(food_id):
        raise HTTPException(status_code=404, detail="食物不存在")
    return {"message": "删除成功"}


@router.get("/count/total")
def get_food_count(
    current_user: User = Depends(auth_service.get_current_user),
):
    return {"count": food_service.count()}
