"""
认证核心模块 - 提供FastAPI依赖项和Token处理
"""
from fastapi import Header, HTTPException, Depends
from typing import Optional
from services.auth_service import decode_token, AuthService


async def get_current_user(authorization: str = Header(...)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未提供认证Token")
    
    token = authorization.split(" ")[1]
    payload = decode_token(token)
    
    if not payload:
        raise HTTPException(status_code=401, detail="Token无效或已过期")
    
    account = payload.get("sub")
    if not account:
        raise HTTPException(status_code=401, detail="Token无效")
    
    auth_service = AuthService()
    user = auth_service.get_user_by_account(account)
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    
    return user


async def get_optional_user(authorization: Optional[str] = Header(default=None)) -> Optional[dict]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    
    token = authorization.split(" ")[1]
    payload = decode_token(token)
    
    if not payload:
        return None
    
    account = payload.get("sub")
    if not account:
        return None
    
    auth_service = AuthService()
    return auth_service.get_user_by_account(account)