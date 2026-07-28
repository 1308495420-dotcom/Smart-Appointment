"""
认证服务 - 处理用户注册、登录和Token管理
"""
from datetime import datetime, timedelta
from jose import jwt, JWTError
import bcrypt
from db.models import User
from db.base import SessionManager
import os

SECRET_KEY = os.getenv("SECRET_KEY", "smart-appointment-secret-key-2025")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

_session_manager = None

def get_session_manager():
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def create_access_token(account: str, nickname: str, expires_delta: timedelta | None = None) -> str:
    to_encode = {"sub": account, "nickname": nickname}
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        account: str = payload.get("sub")
        if account is None:
            return None
        return payload
    except JWTError:
        return None


class AuthService:
    def __init__(self):
        self.session_manager = get_session_manager()

    def register(self, nickname: str, account: str, password: str) -> dict:
        with self.session_manager.session_scope() as session:
            existing = session.query(User).filter(User.account == account).first()
            if existing:
                raise ValueError(f"账户 {account} 已存在")
            user = User(
                nickname=nickname,
                account=account,
                password_hash=hash_password(password)
            )
            session.add(user)
            session.flush()
            return {"id": user.id, "nickname": user.nickname, "account": user.account}

    def login(self, account: str, password: str) -> dict:
        with self.session_manager.session_scope() as session:
            user = session.query(User).filter(User.account == account).first()
            if not user or not verify_password(password, user.password_hash):
                raise ValueError("账户或密码错误")
            token = create_access_token(account=user.account, nickname=user.nickname)
            return {
                "access_token": token,
                "token_type": "bearer",
                "nickname": user.nickname,
                "account": user.account
            }

    def get_user_by_account(self, account: str) -> dict | None:
        with self.session_manager.session_scope() as session:
            user = session.query(User).filter(User.account == account).first()
            if user:
                return {
                    "id": user.id, 
                    "nickname": user.nickname,
                    "account": user.account,
                    "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S") if user.created_at else None
                }
            return None