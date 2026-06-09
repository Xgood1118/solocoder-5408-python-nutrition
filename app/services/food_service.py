from __future__ import annotations
from typing import List, Optional, Tuple
from datetime import datetime

from fastapi import HTTPException

from app.storage.memory import storage
from app.models.food import Food, FoodCreate, FoodUpdate
from app.models.enums import FoodCategory
from app.utils.pinyin_utils import is_homophone_match, fuzzy_match_score, get_pinyin_initial, get_pinyin_full


class FoodService:
    @staticmethod
    def create_food(food_create: FoodCreate) -> Food:
        food_id = storage._gen_id()
        now = storage._now()

        food = Food(
            id=food_id,
            **food_create.model_dump(),
            created_at=now,
            updated_at=now,
        )

        storage.foods[food_id] = food
        FoodService._update_indexes(food)

        return food

    @staticmethod
    def _update_indexes(food: Food):
        storage.food_name_index[food.name.lower()] = food.id

        for alias in food.aliases:
            alias_lower = alias.lower()
            if alias_lower not in storage.food_alias_index:
                storage.food_alias_index[alias_lower] = []
            if food.id not in storage.food_alias_index[alias_lower]:
                storage.food_alias_index[alias_lower].append(food.id)

        pinyin_initial = get_pinyin_initial(food.name)
        if pinyin_initial:
            if pinyin_initial not in storage.food_pinyin_index:
                storage.food_pinyin_index[pinyin_initial] = []
            if food.id not in storage.food_pinyin_index[pinyin_initial]:
                storage.food_pinyin_index[pinyin_initial].append(food.id)

        pinyin_full = get_pinyin_full(food.name)
        if pinyin_full and pinyin_full != pinyin_initial:
            if pinyin_full not in storage.food_pinyin_index:
                storage.food_pinyin_index[pinyin_full] = []
            if food.id not in storage.food_pinyin_index[pinyin_full]:
                storage.food_pinyin_index[pinyin_full].append(food.id)

        for alias in food.aliases:
            alias_initial = get_pinyin_initial(alias)
            if alias_initial:
                if alias_initial not in storage.food_pinyin_index:
                    storage.food_pinyin_index[alias_initial] = []
                if food.id not in storage.food_pinyin_index[alias_initial]:
                    storage.food_pinyin_index[alias_initial].append(food.id)

            alias_full = get_pinyin_full(alias)
            if alias_full and alias_full != alias_initial:
                if alias_full not in storage.food_pinyin_index:
                    storage.food_pinyin_index[alias_full] = []
                if food.id not in storage.food_pinyin_index[alias_full]:
                    storage.food_pinyin_index[alias_full].append(food.id)

        category = food.category.value
        if category not in storage.food_category_index:
            storage.food_category_index[category] = []
        if food.id not in storage.food_category_index[category]:
            storage.food_category_index[category].append(food.id)

    @staticmethod
    def _remove_from_indexes(food: Food):
        if food.name.lower() in storage.food_name_index:
            del storage.food_name_index[food.name.lower()]

        for alias in food.aliases:
            alias_lower = alias.lower()
            if alias_lower in storage.food_alias_index:
                if food.id in storage.food_alias_index[alias_lower]:
                    storage.food_alias_index[alias_lower].remove(food.id)
                if not storage.food_alias_index[alias_lower]:
                    del storage.food_alias_index[alias_lower]

        for key in list(storage.food_pinyin_index.keys()):
            if food.id in storage.food_pinyin_index[key]:
                storage.food_pinyin_index[key].remove(food.id)
                if not storage.food_pinyin_index[key]:
                    del storage.food_pinyin_index[key]

        category = food.category.value
        if category in storage.food_category_index:
            if food.id in storage.food_category_index[category]:
                storage.food_category_index[category].remove(food.id)
            if not storage.food_category_index[category]:
                del storage.food_category_index[category]

    @staticmethod
    def get_food(food_id: str) -> Optional[Food]:
        return storage.foods.get(food_id)

    @staticmethod
    def get_food_or_404(food_id: str) -> Food:
        food = storage.foods.get(food_id)
        if not food:
            raise HTTPException(status_code=404, detail="食物不存在")
        return food

    @staticmethod
    def list_foods(category: Optional[FoodCategory] = None, skip: int = 0, limit: int = 50) -> List[Food]:
        food_ids = None
        if category:
            food_ids = storage.food_category_index.get(category.value, [])
        else:
            food_ids = list(storage.foods.keys())

        result = []
        for fid in food_ids[skip:skip + limit]:
            food = storage.foods.get(fid)
            if food:
                result.append(food)
        return result

    @staticmethod
    def search_foods(query: str, limit: int = 20) -> List[Food]:
        if not query or not query.strip():
            return FoodService.list_foods(limit=limit)

        query = query.strip()
        query_lower = query.lower()
        scored_foods = []

        if query_lower in storage.food_name_index:
            food_id = storage.food_name_index[query_lower]
            food = storage.foods[food_id]
            scored_foods.append((100.0, food))

        if query_lower in storage.food_alias_index:
            for food_id in storage.food_alias_index[query_lower]:
                food = storage.foods.get(food_id)
                if food and not any(sf[1].id == food.id for sf in scored_foods):
                    scored_foods.append((90.0, food))

        for alias in storage.food_alias_index:
            if is_homophone_match(query, alias):
                for food_id in storage.food_alias_index[alias]:
                    food = storage.foods.get(food_id)
                    if food and not any(sf[1].id == food.id for sf in scored_foods):
                        score = fuzzy_match_score(query, alias) * 0.9
                        scored_foods.append((score, food))

        for food_id, food in storage.foods.items():
            if any(sf[1].id == food_id for sf in scored_foods):
                continue
            if is_homophone_match(query, food.name):
                score = fuzzy_match_score(query, food.name)
                scored_foods.append((score, food))
            else:
                for alias in food.aliases:
                    if is_homophone_match(query, alias):
                        score = fuzzy_match_score(query, alias) * 0.85
                        scored_foods.append((score, food))
                        break

        query_initial = get_pinyin_initial(query)
        if query_initial and query_initial in storage.food_pinyin_index:
            for food_id in storage.food_pinyin_index[query_initial]:
                food = storage.foods.get(food_id)
                if food and not any(sf[1].id == food.id for sf in scored_foods):
                    scored_foods.append((50.0, food))

        scored_foods.sort(key=lambda x: x[0], reverse=True)
        return [food for _, food in scored_foods[:limit]]

    @staticmethod
    def update_food(food_id: str, food_update: FoodUpdate) -> Food:
        food = FoodService.get_food_or_404(food_id)
        FoodService._remove_from_indexes(food)

        update_data = food_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(food, key, value)

        food.updated_at = storage._now()
        storage.foods[food_id] = food
        FoodService._update_indexes(food)

        return food

    @staticmethod
    def delete_food(food_id: str) -> bool:
        food = storage.foods.get(food_id)
        if not food:
            return False
        FoodService._remove_from_indexes(food)
        del storage.foods[food_id]
        return True

    @staticmethod
    def count() -> int:
        return len(storage.foods)


food_service = FoodService()
