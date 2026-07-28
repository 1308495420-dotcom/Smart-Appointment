"""
用户行为分析API
"""

from fastapi import APIRouter, HTTPException, Header
from typing import Optional
from pydantic import BaseModel

router = APIRouter(prefix="/api/user-behavior", tags=["用户行为分析"])
router_underscore = APIRouter(prefix="/api/user_behavior", tags=["用户行为分析"])


class UserAnalysisResponse(BaseModel):
    favorite_technician_id: Optional[int] = None
    favorite_technician_name: Optional[str] = None
    favorite_service: Optional[str] = None
    favorite_duration: Optional[int] = None
    total_appointments: int = 0
    days_since_last_appointment: Optional[int] = None
    should_send_reminder: bool = False


async def get_user_id_from_token(authorization: str | None) -> str:
    """从Authorization Header中获取用户ID"""
    if authorization and authorization.startswith("Bearer "):
        try:
            from services.auth_service import decode_token
            payload = decode_token(authorization.split(" ")[1])
            if payload:
                return payload.get("sub", "default_user")
        except Exception:
            pass
    return "default_user"


async def get_user_analysis(user_id: str = "default_user") -> UserAnalysisResponse:
    """获取用户行为分析数据"""
    try:
        from agents.user_behavior_agent import UserBehaviorAgent
        
        agent = UserBehaviorAgent()
        analysis = agent.get_user_analysis(user_id)
        
        if not analysis:
            return UserAnalysisResponse()
        
        technician_name = None
        if analysis.get('favorite_technician_id'):
            from db import TechnicianDBRouter
            db = TechnicianDBRouter()
            tech_info = db.get_technician_by_id(analysis['favorite_technician_id'])
            if tech_info:
                technician_name = tech_info.get('name')
        
        return UserAnalysisResponse(
            favorite_technician_id=analysis.get('favorite_technician_id'),
            favorite_technician_name=technician_name,
            favorite_service=analysis.get('favorite_service'),
            favorite_duration=analysis.get('favorite_duration'),
            total_appointments=analysis.get('total_appointments', 0),
            days_since_last_appointment=analysis.get('days_since_last_appointment'),
            should_send_reminder=analysis.get('should_send_reminder', False)
        )
    except Exception as e:
        import logging
        logging.error(f"获取用户分析数据失败: {e}")
        return UserAnalysisResponse()


@router.get("/analysis", response_model=UserAnalysisResponse)
async def get_user_analysis_endpoint(authorization: str | None = Header(default=None)):
    """获取用户的行为分析数据"""
    user_id = await get_user_id_from_token(authorization)
    return await get_user_analysis(user_id)


@router_underscore.get("/analysis", response_model=UserAnalysisResponse)
async def get_user_analysis_underscore(authorization: str | None = Header(default=None)):
    """获取用户的行为分析数据（下划线版本）"""
    user_id = await get_user_id_from_token(authorization)
    return await get_user_analysis(user_id)


class ReminderRequest(BaseModel):
    user_id: Optional[str] = None


class ReminderResponse(BaseModel):
    message: str
    technician_available_times: Optional[list] = None


@router.post("/send-reminder", response_model=ReminderResponse, summary="发送回访提醒")
async def send_reminder(
    request: ReminderRequest,
    authorization: str | None = Header(default=None)
):
    """生成并返回回访提醒消息"""
    try:
        user_id = request.user_id or await get_user_id_from_token(authorization)
        
        from agents.user_behavior_agent import UserBehaviorAgent
        
        agent = UserBehaviorAgent()
        result = await agent.get_reminder_with_schedule(user_id)
        
        return ReminderResponse(
            message=result["message"],
            technician_available_times=result["technician_available_times"]
        )
        
    except Exception as e:
        import logging
        logging.error(f"生成回访提醒失败: {e}")
        return ReminderResponse(
            message="系统暂时无法查询技师时间，请稍后再试或直接联系我们预约。",
            technician_available_times=[]
        )