from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User, Email
from app.models.schemas import Email as EmailSchema, EmailUpdate, AIProcessEmailRequest, AIActionResponse
from app.services.email_service import EmailService
from app.agents.business_agent import BusinessAgent


class SendReplyRequest(BaseModel):
    reply_text: str

router = APIRouter(prefix="/emails", tags=["Emails"])


@router.get("", response_model=List[EmailSchema])
def get_emails(
    is_incoming: bool = True,
    is_read: bool = None,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get emails"""
    query = db.query(Email).filter(
        Email.owner_id == current_user.id,
        Email.is_incoming == is_incoming
    )
    
    if is_read is not None:
        query = query.filter(Email.is_read == is_read)
    
    emails = query.order_by(Email.received_at.desc()).limit(limit).all()
    return emails


@router.get("/{email_id}", response_model=EmailSchema)
def get_email(
    email_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get email by ID"""
    email = db.query(Email).filter(
        Email.id == email_id,
        Email.owner_id == current_user.id
    ).first()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Mark as read
    if not email.is_read:
        email.is_read = True
        db.commit()
    
    return email


@router.put("/{email_id}")
def update_email(
    email_id: int,
    email_data: EmailUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update email"""
    email = db.query(Email).filter(
        Email.id == email_id,
        Email.owner_id == current_user.id
    ).first()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    update_data = email_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(email, field, value)
    
    db.commit()
    db.refresh(email)
    
    return email


@router.post("/fetch")
async def fetch_emails(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Fetch new emails from server"""
    service = EmailService(db, current_user.id)
    
    try:
        emails = await service.fetch_new_emails()
        return {
            "message": f"Fetched {len(emails)} new emails",
            "emails": emails
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{email_id}/process", response_model=AIActionResponse)
async def process_email_with_ai(
    email_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Process email with AI agent"""
    # Verify email exists
    email = db.query(Email).filter(
        Email.id == email_id,
        Email.owner_id == current_user.id
    ).first()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    # Process with AI agent
    agent = BusinessAgent(current_user.id, db)
    result = await agent.process_email(email_id)
    
    return result


@router.post("/{email_id}/send-reply")
async def send_email_reply(
    email_id: int,
    body: SendReplyRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send reply to email"""
    service = EmailService(db, current_user.id)

    success = await service.send_reply(email_id, body.reply_text)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send reply")
    
    return {"message": "Reply sent successfully"}


@router.delete("/{email_id}")
def delete_email(
    email_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete email"""
    email = db.query(Email).filter(
        Email.id == email_id,
        Email.owner_id == current_user.id
    ).first()
    
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    db.delete(email)
    db.commit()
    
    return {"message": "Email deleted successfully"}
