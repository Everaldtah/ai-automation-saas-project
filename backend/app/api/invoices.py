from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from datetime import datetime

from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User, Invoice, Contact, InvoiceStatus
from app.models.schemas import Invoice as InvoiceSchema, InvoiceCreate, InvoiceUpdate
from app.services.invoice_service import InvoiceService

router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.get("", response_model=List[InvoiceSchema])
def get_invoices(
    status: str = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all invoices"""
    query = db.query(Invoice).filter(Invoice.owner_id == current_user.id)
    
    if status:
        query = query.filter(Invoice.status == InvoiceStatus(status))
    
    invoices = query.order_by(Invoice.created_at.desc()).all()
    return invoices


@router.post("", response_model=InvoiceSchema)
def create_invoice(
    invoice_data: InvoiceCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new invoice"""
    # Verify contact belongs to user
    contact = db.query(Contact).filter(
        Contact.id == invoice_data.contact_id,
        Contact.owner_id == current_user.id
    ).first()
    
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    # Generate invoice number
    count = db.query(Invoice).filter(Invoice.owner_id == current_user.id).count()
    invoice_number = f"INV-{datetime.utcnow().strftime('%Y%m')}-{count + 1:04d}"
    
    invoice = Invoice(
        owner_id=current_user.id,
        contact_id=invoice_data.contact_id,
        invoice_number=invoice_number,
        amount=invoice_data.amount,
        currency=invoice_data.currency,
        description=invoice_data.description,
        due_date=invoice_data.due_date,
        items=[item.model_dump() for item in invoice_data.items],
        status=InvoiceStatus.DRAFT
    )
    
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    
    return invoice


@router.get("/{invoice_id}", response_model=InvoiceSchema)
def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get invoice by ID"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.owner_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    return invoice


@router.put("/{invoice_id}", response_model=InvoiceSchema)
def update_invoice(
    invoice_id: int,
    invoice_data: InvoiceUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update invoice"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.owner_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    # Don't allow updating paid invoices
    if invoice.status == InvoiceStatus.PAID:
        raise HTTPException(status_code=400, detail="Cannot update paid invoice")
    
    update_data = invoice_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if field == 'items' and value:
            setattr(invoice, field, [item.model_dump() if hasattr(item, 'model_dump') else item for item in value])
        else:
            setattr(invoice, field, value)
    
    db.commit()
    db.refresh(invoice)
    
    return invoice


@router.post("/{invoice_id}/send")
def send_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send invoice to customer"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.owner_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status == InvoiceStatus.SENT:
        raise HTTPException(status_code=400, detail="Invoice already sent")
    
    if invoice.status == InvoiceStatus.PAID:
        raise HTTPException(status_code=400, detail="Invoice already paid")
    
    # Generate PDF if not exists
    service = InvoiceService(db)
    pdf_path = service.generate_invoice_pdf(invoice_id)
    
    if not pdf_path:
        raise HTTPException(status_code=500, detail="Failed to generate invoice PDF")
    
    # Update status
    invoice.status = InvoiceStatus.SENT
    invoice.sent_at = datetime.utcnow()
    db.commit()
    
    # TODO: Send email with PDF attachment
    
    return {"message": "Invoice sent successfully", "pdf_path": pdf_path}


@router.post("/{invoice_id}/mark-paid")
def mark_invoice_paid(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Mark invoice as paid"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.owner_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    invoice.status = InvoiceStatus.PAID
    invoice.paid_date = datetime.utcnow()
    db.commit()
    
    return {"message": "Invoice marked as paid"}


@router.get("/{invoice_id}/pdf")
def download_invoice_pdf(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Download invoice PDF"""
    service = InvoiceService(db)
    pdf_bytes = service.get_invoice_pdf(invoice_id)
    
    if not pdf_bytes:
        raise HTTPException(status_code=404, detail="Invoice PDF not found")
    
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.owner_id == current_user.id
    ).first()
    
    filename = f"{invoice.invoice_number if invoice else 'invoice'}.pdf"
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.delete("/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete invoice"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.owner_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status == InvoiceStatus.PAID:
        raise HTTPException(status_code=400, detail="Cannot delete paid invoice")
    
    db.delete(invoice)
    db.commit()
    
    return {"message": "Invoice deleted successfully"}
