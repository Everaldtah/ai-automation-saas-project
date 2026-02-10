from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User as UserModel, UserSettings
from app.models.schemas import UserSettings as UserSettingsSchema, UserSettingsUpdate
from app.core.config import settings as app_settings

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=UserSettingsSchema)
def get_settings(
    current_user: UserModel = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user settings"""
    user_settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if not user_settings:
        # Create default settings
        user_settings = UserSettings(user_id=current_user.id)
        db.add(user_settings)
        db.commit()
        db.refresh(user_settings)

    return user_settings


@router.put("", response_model=UserSettingsSchema)
def update_settings(
    settings_data: UserSettingsUpdate,
    current_user: UserModel = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update user settings"""
    user_settings = db.query(UserSettings).filter(
        UserSettings.user_id == current_user.id
    ).first()

    if not user_settings:
        user_settings = UserSettings(user_id=current_user.id)
        db.add(user_settings)

    update_data = settings_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(user_settings, field, value)

    db.commit()
    db.refresh(user_settings)

    return user_settings


@router.get("/llm-providers")
def get_available_llm_providers(
    current_user: UserModel = Depends(get_current_active_user)
):
    """Get available LLM providers"""
    from app.agents.llm_router import LLMRouter

    llm_router = LLMRouter()
    providers = llm_router.get_available_providers()

    return {
        "available_providers": providers,
        "default_provider": app_settings.default_llm_provider
    }
