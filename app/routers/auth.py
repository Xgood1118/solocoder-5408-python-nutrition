from fastapi import APIRouter, Depends, HTTPException, status

from app.models.customer import UserCreate, UserLogin, UserWithToken, User
from app.services.auth_service import auth_service
from app.models.enums import UserRole

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register", response_model=User)
def register(user: UserCreate):
    return auth_service.register_user(user)


@router.post("/login", response_model=UserWithToken)
def login(user_login: UserLogin):
    return auth_service.login(user_login.username, user_login.password)


@router.get("/me", response_model=User)
def get_current_user(current_user: User = Depends(auth_service.get_current_user)):
    return current_user
