from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User
from app.models.schemas import AIActionRequest, AIActionResponse, AIProcessEmailRequest
from app.agents.business_agent import BusinessAgent
from app.agents.memory import agent_memory

router = APIRouter(prefix="/agent", tags=["AI Agent"])


@router.post("/process-email/{email_id}", response_model=AIActionResponse)
async def process_email(
    email_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Process an email with the AI agent"""
    agent = BusinessAgent(
        user_id=current_user.id,
        db=db,
        provider=current_user.settings.llm_provider if current_user.settings else None
    )
    
    result = await agent.process_email(email_id)
    return result


@router.post("/generate-weekly-report", response_model=AIActionResponse)
async def generate_weekly_report(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Generate weekly business report"""
    agent = BusinessAgent(
        user_id=current_user.id,
        db=db,
        provider=current_user.settings.llm_provider if current_user.settings else None
    )
    
    result = await agent.generate_weekly_report()
    return result


@router.get("/thinking-logs")
def get_thinking_logs(
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get AI agent thinking logs (from activity logs)"""
    from app.models.models import ActivityLog
    
    logs = db.query(ActivityLog).filter(
        ActivityLog.user_id == current_user.id
    ).order_by(
        ActivityLog.created_at.desc()
    ).limit(limit).all()
    
    return [
        {
            "id": log.id,
            "activity_type": log.activity_type,
            "description": log.description,
            "ai_thinking": log.ai_thinking,
            "metadata": log.metadata,
            "created_at": log.created_at.isoformat()
        }
        for log in logs
    ]


@router.get("/memories")
def get_memories(
    query: str = None,
    limit: int = 10,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get AI agent memories"""
    if query:
        memories = agent_memory.search_memories(
            user_id=current_user.id,
            query=query,
            n_results=limit
        )
    else:
        memories = agent_memory.get_recent_memories(
            user_id=current_user.id,
            limit=limit
        )
    
    return memories


@router.post("/action", response_model=AIActionResponse)
async def execute_agent_action(
    action_request: AIActionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Execute a specific agent action"""
    agent = BusinessAgent(
        user_id=current_user.id,
        db=db,
        provider=current_user.settings.llm_provider if current_user.settings else None
    )
    
    if action_request.action == "process_email":
        email_id = action_request.params.get("email_id")
        if not email_id:
            raise HTTPException(status_code=400, detail="email_id required")
        return await agent.process_email(email_id)
    
    elif action_request.action == "generate_report":
        return await agent.generate_weekly_report()
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {action_request.action}")
