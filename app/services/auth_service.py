from __future__ import annotations
from typing import Optional, List
from datetime import timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings
from app.storage.memory import storage
from app.models.customer import User, UserCreate, UserWithToken
from app.models.enums import UserRole
from app.utils.auth_utils import hash_password, verify_password, create_access_token, decode_access_token

security = HTTPBearer(auto_error=False)


class AuthService:
    @staticmethod
    def register_user(user_create: UserCreate) -> User:
        if user_create.username in storage.username_index:
            raise HTTPException(status_code=400, detail="用户名已存在")

        user_id = storage._gen_id()
        now = storage._now()

        user = User(
            id=user_id,
            username=user_create.username,
            role=user_create.role,
            email=user_create.email,
            phone=user_create.phone,
            real_name=user_create.real_name,
            created_at=now,
        )

        storage.users[user_id] = user
        storage.username_index[user_create.username] = user_id
        storage.password_hashes[user_id] = hash_password(user_create.password)

        return user

    @staticmethod
    def login(username: str, password: str) -> UserWithToken:
        user_id = storage.username_index.get(username)
        if not user_id:
            raise HTTPException(status_code=401, detail="用户名或密码错误")

        if not verify_password(password, storage.password_hashes.get(user_id, "")):
            raise HTTPException(status_code=401, detail="用户名或密码错误")

        user = storage.users[user_id]
        access_token = create_access_token(
            data={"sub": user.id, "role": user.role, "username": user.username}
        )

        return UserWithToken(user=user, access_token=access_token)

    @staticmethod
    def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> User:
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="未提供认证令牌",
            )
        token = credentials.credentials
        payload = decode_access_token(token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="认证令牌无效或已过期",
            )
        user_id = payload.get("sub")
        if not user_id or user_id not in storage.users:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在",
            )
        return storage.users[user_id]

    @staticmethod
    def require_roles(allowed_roles: List[UserRole]):
        def role_checker(current_user: User = Depends(AuthService.get_current_user)) -> User:
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="权限不足",
                )
            return current_user
        return role_checker


auth_service = AuthService()
