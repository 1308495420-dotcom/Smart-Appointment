"""
认证API - 用户注册、登录、获取当前用户信息
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from services.auth_service import AuthService
from api.core.auth import get_current_user

router = APIRouter(prefix="/api/auth", tags=["用户认证"])


class RegisterRequest(BaseModel):
    nickname: str
    account: str
    password: str


class LoginRequest(BaseModel):
    account: str
    password: str


class UserResponse(BaseModel):
    id: int
    nickname: str
    account: str
    created_at: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    nickname: str
    account: str


@router.post("/register", response_model=UserResponse, summary="用户注册")
async def register(request: RegisterRequest):
    if not request.nickname or len(request.nickname) < 2:
        raise HTTPException(status_code=400, detail="昵称至少2个字符")
    if not request.account or len(request.account) < 3:
        raise HTTPException(status_code=400, detail="账户至少3个字符")
    if not request.password or len(request.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少6个字符")
    
    auth_service = AuthService()
    try:
        result = auth_service.register(request.nickname, request.account, request.password)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(request: LoginRequest):
    auth_service = AuthService()
    try:
        result = auth_service.login(request.account, request.password)
        return result
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.post("/logout", summary="用户登出")
async def logout(current_user: dict = Depends(get_current_user)):
    return {"message": "登出成功"}