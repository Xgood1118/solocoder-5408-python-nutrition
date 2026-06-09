from __future__ import annotations
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import HTTPException

from app.storage.memory import storage
from app.models.rule import (
    ChronicRule, ChronicRuleCreate, ChronicRuleUpdate,
    RuleCondition, RuleAction, RuleEvaluationResult
)
from app.models.customer import CustomerProfile, User
from app.models.enums import ChronicDisease, RuleStatus, UserRole
from app.models.meal import Meal


class RuleService:
    @staticmethod
    def create_rule(rule_create: ChronicRuleCreate, creator: User) -> ChronicRule:
        rule_id = storage._gen_id()
        now = storage._now()

        rule = ChronicRule(
            id=rule_id,
            **rule_create.model_dump(),
            version=1,
            status=RuleStatus.ACTIVE,
            created_by=creator.id,
            created_by_role=creator.role,
            created_at=now,
            updated_at=now,
        )

        storage.rules[rule_id] = rule

        disease_key = rule.disease.value
        if disease_key not in storage.disease_rules:
            storage.disease_rules[disease_key] = []
        if rule_id not in storage.disease_rules[disease_key]:
            storage.disease_rules[disease_key].append(rule_id)

        if creator.id not in storage.creator_rules:
            storage.creator_rules[creator.id] = []
        if rule_id not in storage.creator_rules[creator.id]:
            storage.creator_rules[creator.id].append(rule_id)

        return rule

    @staticmethod
    def get_rule(rule_id: str) -> Optional[ChronicRule]:
        return storage.rules.get(rule_id)

    @staticmethod
    def get_rule_or_404(rule_id: str) -> ChronicRule:
        rule = storage.rules.get(rule_id)
        if not rule:
            raise HTTPException(status_code=404, detail="规则不存在")
        return rule

    @staticmethod
    def update_rule(
        rule_id: str,
        rule_update: ChronicRuleUpdate,
        updater: User,
    ) -> ChronicRule:
        old_rule = RuleService.get_rule_or_404(rule_id)

        new_rule = ChronicRule(
            id=storage._gen_id(),
            name=rule_update.name or old_rule.name,
            disease=old_rule.disease,
            description=rule_update.description or old_rule.description,
            conditions=rule_update.conditions or old_rule.conditions,
            actions=rule_update.actions or old_rule.actions,
            scope=rule_update.scope or old_rule.scope,
            version=old_rule.version + 1,
            status=RuleStatus.ACTIVE,
            created_by=updater.id,
            created_by_role=updater.role,
            created_at=storage._now(),
            updated_at=storage._now(),
            parent_rule_id=old_rule.id,
        )

        old_rule.status = RuleStatus.DEPRECATED
        old_rule.updated_at = storage._now()
        storage.rules[old_rule.id] = old_rule

        storage.rules[new_rule.id] = new_rule

        disease_key = new_rule.disease.value
        if disease_key not in storage.disease_rules:
            storage.disease_rules[disease_key] = []
        if new_rule.id not in storage.disease_rules[disease_key]:
            storage.disease_rules[disease_key].append(new_rule.id)

        if updater.id not in storage.creator_rules:
            storage.creator_rules[updater.id] = []
        if new_rule.id not in storage.creator_rules[updater.id]:
            storage.creator_rules[updater.id].append(new_rule.id)

        return new_rule

    @staticmethod
    def list_rules(
        disease: Optional[ChronicDisease] = None,
        status: Optional[RuleStatus] = RuleStatus.ACTIVE,
        created_by: Optional[str] = None,
    ) -> List[ChronicRule]:
        rules = list(storage.rules.values())

        if disease:
            rules = [r for r in rules if r.disease == disease]
        if status:
            rules = [r for r in rules if r.status == status]
        if created_by:
            rules = [r for r in rules if r.created_by == created_by]

        rules.sort(key=lambda r: r.created_at, reverse=True)
        return rules

    @staticmethod
    def deprecate_rule(rule_id: str, operator: User) -> ChronicRule:
        rule = RuleService.get_rule_or_404(rule_id)
        rule.status = RuleStatus.DEPRECATED
        rule.updated_at = storage._now()
        storage.rules[rule_id] = rule
        return rule

    @staticmethod
    def evaluate_rule(rule: ChronicRule, context: Dict[str, Any]) -> RuleEvaluationResult:
        triggered = True
        actual_value = None
        threshold = None

        for condition in rule.conditions:
            value = context.get(condition.field)
            if value is None:
                triggered = False
                break

            actual_value = value
            threshold = condition.value

            if condition.operator == ">":
                if not (value > condition.value):
                    triggered = False
                    break
            elif condition.operator == ">=":
                if not (value >= condition.value):
                    triggered = False
                    break
            elif condition.operator == "<":
                if not (value < condition.value):
                    triggered = False
                    break
            elif condition.operator == "<=":
                if not (value <= condition.value):
                    triggered = False
                    break
            elif condition.operator == "==":
                if not (value == condition.value):
                    triggered = False
                    break

        severity = "info"
        message = ""
        if triggered and rule.actions:
            for action in rule.actions:
                if action.severity:
                    severity = action.severity
                if action.message:
                    message = action.message

        return RuleEvaluationResult(
            rule_id=rule.id,
            rule_name=rule.name,
            disease=rule.disease,
            triggered=triggered,
            severity=severity,
            message=message,
            actual_value=actual_value,
            threshold=threshold,
        )

    @staticmethod
    def evaluate_meal_rules(
        meal: Meal,
        profile: CustomerProfile,
    ) -> List[RuleEvaluationResult]:
        results = []

        customer_allergens = set(a.lower() for a in profile.allergens)

        for disease in profile.chronic_diseases:
            disease_key = disease.value
            rule_ids = storage.disease_rules.get(disease_key, [])

            for rule_id in rule_ids:
                rule = storage.rules.get(rule_id)
                if not rule or rule.status != RuleStatus.ACTIVE:
                    continue
                if rule.scope != "meal":
                    continue

                context = {
                    "gl": meal.nutrition_summary.total_gl,
                    "carbs": meal.nutrition_summary.total_carbs,
                    "sodium": meal.nutrition_summary.total_sodium,
                    "purine": meal.nutrition_summary.total_purine,
                    "calories": meal.nutrition_summary.total_calories,
                    "protein": meal.nutrition_summary.total_protein,
                    "fat": meal.nutrition_summary.total_fat,
                    "fiber": meal.nutrition_summary.total_fiber,
                    "cholesterol": meal.nutrition_summary.total_cholesterol,
                }

                has_allergen = False
                for item in meal.items:
                    food = storage.foods.get(item.food_id)
                    if food:
                        food_allergens = set(a.lower() for a in food.allergens)
                        if food_allergens & customer_allergens:
                            has_allergen = True
                            break

                if has_allergen and disease in [ChronicDisease.DIABETES, ChronicDisease.HYPERTENSION]:
                    continue

                result = RuleService.evaluate_rule(rule, context)
                if result.triggered:
                    results.append(result)

        return results

    @staticmethod
    def evaluate_daily_rules(
        customer_id: str,
        daily_nutrition: Dict[str, Any],
        profile: CustomerProfile,
    ) -> List[RuleEvaluationResult]:
        results = []

        for disease in profile.chronic_diseases:
            disease_key = disease.value
            rule_ids = storage.disease_rules.get(disease_key, [])

            for rule_id in rule_ids:
                rule = storage.rules.get(rule_id)
                if not rule or rule.status != RuleStatus.ACTIVE:
                    continue
                if rule.scope != "daily":
                    continue

                context = {
                    "sodium": daily_nutrition.get("total_sodium", 0),
                    "purine": daily_nutrition.get("total_purine", 0),
                    "calories": daily_nutrition.get("total_calories", 0),
                }

                result = RuleService.evaluate_rule(rule, context)
                if result.triggered:
                    results.append(result)

        return results

    @staticmethod
    def init_default_rules():
        if len(storage.rules) > 0:
            return

        default_rules = [
            {
                "name": "糖尿病-高GL餐预警",
                "disease": ChronicDisease.DIABETES,
                "description": "单餐血糖负荷超过20，提示血糖飙升风险",
                "conditions": [
                    RuleCondition(field="gl", operator=">", value=20.0)
                ],
                "actions": [
                    RuleAction(type="warning", message="血糖负荷过高，可能导致血糖飙升，请减少精制碳水摄入", severity="high")
                ],
                "scope": "meal",
            },
            {
                "name": "糖尿病-中GL餐提醒",
                "disease": ChronicDisease.DIABETES,
                "description": "单餐血糖负荷超过10，中等程度",
                "conditions": [
                    RuleCondition(field="gl", operator=">", value=10.0)
                ],
                "actions": [
                    RuleAction(type="info", message="血糖负荷中等，建议搭配蛋白质和蔬菜", severity="medium")
                ],
                "scope": "meal",
            },
            {
                "name": "高血压-高钠餐预警",
                "disease": ChronicDisease.HYPERTENSION,
                "description": "单餐钠摄入超过800mg",
                "conditions": [
                    RuleCondition(field="sodium", operator=">", value=800.0)
                ],
                "actions": [
                    RuleAction(type="warning", message="钠摄入偏高，请选择低钠食物", severity="high")
                ],
                "scope": "meal",
            },
            {
                "name": "高血压-日钠超标",
                "disease": ChronicDisease.HYPERTENSION,
                "description": "每日钠摄入超过1500mg",
                "conditions": [
                    RuleCondition(field="sodium", operator=">", value=1500.0)
                ],
                "actions": [
                    RuleAction(type="warning", message="今日钠摄入已超标，请注意控制盐摄入量", severity="high")
                ],
                "scope": "daily",
            },
            {
                "name": "痛风-高嘌呤餐预警",
                "disease": ChronicDisease.GOUT,
                "description": "单餐嘌呤摄入超过150mg",
                "conditions": [
                    RuleCondition(field="purine", operator=">", value=150.0)
                ],
                "actions": [
                    RuleAction(type="warning", message="嘌呤摄入偏高，可能诱发痛风，请减少高嘌呤食物", severity="high")
                ],
                "scope": "meal",
            },
            {
                "name": "痛风-日嘌呤超标",
                "disease": ChronicDisease.GOUT,
                "description": "每日嘌呤摄入超过400mg",
                "conditions": [
                    RuleCondition(field="purine", operator=">", value=400.0)
                ],
                "actions": [
                    RuleAction(type="warning", message="今日嘌呤摄入已超标，请注意饮食控制", severity="high")
                ],
                "scope": "daily",
            },
        ]

        for rule_data in default_rules:
            rule_id = storage._gen_id()
            now = storage._now()

            rule = ChronicRule(
                id=rule_id,
                name=rule_data["name"],
                disease=rule_data["disease"],
                description=rule_data["description"],
                conditions=rule_data["conditions"],
                actions=rule_data["actions"],
                scope=rule_data["scope"],
                version=1,
                status=RuleStatus.ACTIVE,
                created_by="system",
                created_by_role="system",
                created_at=now,
                updated_at=now,
            )

            storage.rules[rule_id] = rule

            disease_key = rule.disease.value
            if disease_key not in storage.disease_rules:
                storage.disease_rules[disease_key] = []
            storage.disease_rules[disease_key].append(rule_id)

            if "system" not in storage.creator_rules:
                storage.creator_rules["system"] = []
            storage.creator_rules["system"].append(rule_id)


rule_service = RuleService()
