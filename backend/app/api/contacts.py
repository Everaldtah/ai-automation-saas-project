from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User, Contact, ContactStatus
from app.models.schemas import Contact as ContactSchema, ContactCreate, ContactUpdate

router = APIRouter(prefix="/contacts", tags=["CRM"])


@router.get("", response_model=List[ContactSchema])
def get_contacts(
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all contacts with optional filters"""
    query = db.query(Contact).filter(Contact.owner_id == current_user.id)
    
    if status:
        query = query.filter(Contact.status == ContactStatus(status))
    
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Contact.name.ilike(search_filter)) |
            (Contact.email.ilike(search_filter)) |
            (Contact.company.ilike(search_filter))
        )
    
    contacts = query.order_by(Contact.created_at.desc()).all()
    return contacts


@router.post("", response_model=ContactSchema)
def create_contact(
    contact_data: ContactCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new contact"""
    # Check if contact already exists
    existing = db.query(Contact).filter(
        Contact.owner_id == current_user.id,
        Contact.email == contact_data.email
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Contact with this email already exists")
    
    contact = Contact(
        owner_id=current_user.id,
        email=contact_data.email,
        name=contact_data.name,
        company=contact_data.company,
        phone=contact_data.phone,
        status=contact_data.status,
        notes=contact_data.notes,
        source="manual"
    )
    
    db.add(contact)
    db.commit()
    db.refresh(contact)
    
    return contact


@router.get("/{contact_id}", response_model=ContactSchema)
def get_contact(
    contact_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get contact by ID"""
    contact = db.query(Contact).filter(
        Contact.id == contact_id,
        Contact.owner_id == current_user.id
    ).first()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    return contact


@router.put("/{contact_id}", response_model=ContactSchema)
def update_contact(
    contact_id: int,
    contact_data: ContactUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update contact"""
    contact = db.query(Contact).filter(
        Contact.id == contact_id,
        Contact.owner_id == current_user.id
    ).first()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    update_data = contact_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(contact, field, value)
    
    db.commit()
    db.refresh(contact)
    
    return contact


@router.delete("/{contact_id}")
def delete_contact(
    contact_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete contact"""
    contact = db.query(Contact).filter(
        Contact.id == contact_id,
        Contact.owner_id == current_user.id
    ).first()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    db.delete(contact)
    db.commit()
    
    return {"message": "Contact deleted successfully"}
