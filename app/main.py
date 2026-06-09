from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os

from app.config import settings
from app.routers import auth, foods, customers, meals, rules, reports, interventions
from app.services.rule_service import rule_service
from app.services.food_service import food_service
from app.services.customer_service import customer_service
from app.services.auth_service import auth_service
from app.storage.memory import storage
from app.models.food import FoodCreate
from app.models.customer import UserCreate, CustomerProfileCreate
from app.models.enums import (
    UserRole, FoodCategory, Gender, ActivityLevel,
    CustomerStatus, ChronicDisease
)

app = FastAPI(title="营养健康管理系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(foods.router)
app.include_router(customers.router)
app.include_router(meals.router)
app.include_router(rules.router)
app.include_router(reports.router)
app.include_router(interventions.router)

static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
def read_root():
    return FileResponse(os.path.join(os.path.dirname(__file__), "templates", "index.html"))


@app.get("/health")
def health_check():
    return {"status": "ok", "foods_count": food_service.count()}


@app.on_event("startup")
def startup_event():
    init_default_data()


def init_default_data():
    if len(storage.users) > 0:
        return

    try:
        auth_service.register_user(UserCreate(
            username="admin",
            password="admin123",
            role=UserRole.ADMIN,
            real_name="系统管理员",
            email="admin@example.com",
        ))
    except Exception:
        pass

    try:
        auth_service.register_user(UserCreate(
            username="nutritionist1",
            password="nutri123",
            role=UserRole.NUTRITIONIST,
            real_name="李营养师",
            email="li@example.com",
        ))
    except Exception:
        pass

    try:
        auth_service.register_user(UserCreate(
            username="nutritionist2",
            password="nutri456",
            role=UserRole.NUTRITIONIST,
            real_name="王营养师",
            email="wang@example.com",
        ))
    except Exception:
        pass

    try:
        auth_service.register_user(UserCreate(
            username="customer1",
            password="cust123",
            role=UserRole.CUSTOMER,
            real_name="张三",
            email="zhangsan@example.com",
        ))
    except Exception:
        pass

    try:
        auth_service.register_user(UserCreate(
            username="customer2",
            password="cust456",
            role=UserRole.CUSTOMER,
            real_name="李四",
            email="lisi@example.com",
        ))
    except Exception:
        pass

    sample_foods = [
        FoodCreate(
            name="米饭",
            aliases=["白米饭", "大米饭", "米", "白饭"],
            category=FoodCategory.STAPLE,
            calories_per_100g=116.0,
            protein_per_100g=2.6,
            fat_per_100g=0.3,
            carbs_per_100g=25.9,
            fiber_per_100g=0.3,
            sodium_per_100g=2.5,
            gi_value=83.0,
            common_servings={"1碗": 200.0, "1小碗": 150.0},
            image_url=None,
            allergens=[],
        ),
        FoodCreate(
            name="鸡胸肉",
            aliases=["鸡脯肉", "鸡胸", "鸡大胸"],
            category=FoodCategory.MEAT,
            calories_per_100g=165.0,
            protein_per_100g=31.0,
            fat_per_100g=3.6,
            carbs_per_100g=0.0,
            fiber_per_100g=0.0,
            sodium_per_100g=74.0,
            cholesterol_per_100g=85.0,
            gi_value=0.0,
            common_servings={"1块": 150.0, "100g": 100.0},
            image_url=None,
            allergens=[],
        ),
        FoodCreate(
            name="西兰花",
            aliases=["绿菜花", "青花菜", "西兰花菜"],
            category=FoodCategory.VEGETABLE,
            calories_per_100g=34.0,
            protein_per_100g=2.8,
            fat_per_100g=0.4,
            carbs_per_100g=6.6,
            fiber_per_100g=2.6,
            sodium_per_100g=33.0,
            gi_value=15.0,
            common_servings={"1盘": 200.0, "100g": 100.0},
            image_url=None,
            allergens=[],
        ),
        FoodCreate(
            name="苹果",
            aliases=["红富士", "青苹果", "苹"],
            category=FoodCategory.FRUIT,
            calories_per_100g=52.0,
            protein_per_100g=0.3,
            fat_per_100g=0.2,
            carbs_per_100g=13.8,
            fiber_per_100g=2.4,
            sodium_per_100g=1.0,
            gi_value=36.0,
            common_servings={"1个": 180.0, "100g": 100.0},
            image_url=None,
            allergens=[],
        ),
        FoodCreate(
            name="虾仁",
            aliases=["河虾仁", "海虾仁", "虾", "鲜虾"],
            category=FoodCategory.SEAFOOD,
            calories_per_100g=93.0,
            protein_per_100g=18.6,
            fat_per_100g=0.8,
            carbs_per_100g=2.8,
            fiber_per_100g=0.0,
            sodium_per_100g=165.0,
            cholesterol_per_100g=193.0,
            purine_per_100g=137.7,
            gi_value=0.0,
            common_servings={"1份": 100.0, "50g": 50.0},
            image_url=None,
            allergens=["海鲜", "虾"],
        ),
        FoodCreate(
            name="牛奶",
            aliases=["纯牛奶", "鲜奶", "鲜牛奶", "奶"],
            category=FoodCategory.DAIRY,
            calories_per_100g=54.0,
            protein_per_100g=3.0,
            fat_per_100g=3.2,
            carbs_per_100g=3.4,
            fiber_per_100g=0.0,
            sodium_per_100g=37.0,
            gi_value=27.0,
            common_servings={"1杯": 250.0, "1盒": 250.0},
            image_url=None,
            allergens=["牛奶", "乳制品"],
        ),
        FoodCreate(
            name="鸡蛋",
            aliases=["鸡子", "白皮鸡蛋", "红皮鸡蛋", "蛋"],
            category=FoodCategory.MEAT,
            calories_per_100g=144.0,
            protein_per_100g=13.3,
            fat_per_100g=8.8,
            carbs_per_100g=2.8,
            fiber_per_100g=0.0,
            sodium_per_100g=132.0,
            cholesterol_per_100g=585.0,
            gi_value=0.0,
            common_servings={"1个": 50.0, "100g": 100.0},
            image_url=None,
            allergens=["鸡蛋"],
        ),
    ]

    for food_data in sample_foods:
        try:
            food_service.create_food(food_data)
        except Exception:
            pass

    rule_service.init_default_rules()

    try:
        nutritionist_id = storage.username_index.get("nutritionist1")
        customer1_id = storage.username_index.get("customer1")
        if customer1_id and nutritionist_id:
            profile = customer_service.create_profile(
                CustomerProfileCreate(
                    customer_id=customer1_id,
                    nutritionist_id=nutritionist_id,
                    height_cm=175.0,
                    weight_kg=70.0,
                    age=30,
                    gender=Gender.MALE,
                    activity_level=ActivityLevel.MODERATE,
                    chronic_diseases=[ChronicDisease.DIABETES],
                    allergens=[],
                    target_weight_kg=68.0,
                    timezone="Asia/Shanghai",
                ),
                storage.users.get(nutritionist_id),
            )
    except Exception as e:
        print(f"Error creating customer1 profile: {e}")

    try:
        nutritionist_id = storage.username_index.get("nutritionist1")
        customer2_id = storage.username_index.get("customer2")
        if customer2_id and nutritionist_id:
            customer_service.create_profile(
                CustomerProfileCreate(
                    customer_id=customer2_id,
                    nutritionist_id=nutritionist_id,
                    height_cm=165.0,
                    weight_kg=60.0,
                    age=28,
                    gender=Gender.FEMALE,
                    activity_level=ActivityLevel.LIGHT,
                    chronic_diseases=[ChronicDisease.HYPERTENSION],
                    allergens=["海鲜"],
                    target_weight_kg=55.0,
                    timezone="Asia/Shanghai",
                ),
                storage.users.get(nutritionist_id),
            )
    except Exception as e:
        print(f"Error creating customer2 profile: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.port, reload=True)
