from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import (
    Email, Contact, Invoice, ActivityLog, WeeklyReport,
    ContactStatus, InvoiceStatus, User
)
from app.models.schemas import InvoiceItem
import json


class EmailTool:
    """Tool for email operations"""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
    
    async def get_email(self, email_id: int) -> Optional[Dict[str, Any]]:
        """Get email by ID"""
        email = self.db.query(Email).filter(
            Email.id == email_id,
            Email.owner_id == self.user_id
        ).first()
        
        if not email:
            return None
        
        return {
            "id": email.id,
            "sender": email.sender,
            "sender_name": email.sender_name,
            "recipient": email.recipient,
            "subject": email.subject,
            "body_text": email.body_text,
            "body_html": email.body_html,
            "is_read": email.is_read,
            "category": email.category,
            "sentiment": email.sentiment,
            "received_at": email.received_at.isoformat() if email.received_at else None
        }
    
    async def update_email_analysis(
        self,
        email_id: int,
        category: Optional[str] = None,
        sentiment: Optional[str] = None
    ):
        """Update email with AI analysis"""
        email = self.db.query(Email).filter(
            Email.id == email_id,
            Email.owner_id == self.user_id
        ).first()
        
        if email:
            if category:
                email.category = category
            if sentiment:
                email.sentiment = sentiment
            self.db.commit()
    
    async def save_reply_draft(self, email_id: int, reply_text: str):
        """Save AI-generated reply draft"""
        email = self.db.query(Email).filter(
            Email.id == email_id,
            Email.owner_id == self.user_id
        ).first()
        
        if email:
            email.ai_reply_generated = True
            email.ai_reply_text = reply_text
            self.db.commit()
    
    async def send_reply(self, email_id: int, reply_text: str):
        """Send email reply"""
        email = self.db.query(Email).filter(
            Email.id == email_id,
            Email.owner_id == self.user_id
        ).first()
        
        if email:
            email.ai_reply_sent = True
            self.db.commit()
            
            # Log activity
            activity = ActivityLog(
                user_id=self.user_id,
                activity_type="email_sent",
                description=f"Sent reply to {email.sender}",
                metadata={"email_id": email_id, "subject": email.subject}
            )
            self.db.add(activity)
            self.db.commit()


class CRMTool:
    """Tool for CRM operations"""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
    
    async def add_contact(
        self,
        email: str,
        name: Optional[str] = None,
        company: Optional[str] = None,
        phone: Optional[str] = None,
        source: str = "manual",
        status: str = "lead",
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add new contact to CRM"""
        # Check if contact already exists
        existing = self.db.query(Contact).filter(
            Contact.owner_id == self.user_id,
            Contact.email == email
        ).first()
        
        if existing:
            # Update existing contact
            if name:
                existing.name = name
            if company:
                existing.company = company
            if phone:
                existing.phone = phone
            existing.last_contact_date = datetime.utcnow()
            self.db.commit()
            
            return {
                "id": existing.id,
                "email": existing.email,
                "name": existing.name,
                "status": existing.status.value,
                "updated": True
            }
        
        # Create new contact
        contact = Contact(
            owner_id=self.user_id,
            email=email,
            name=name or email.split('@')[0],
            company=company,
            phone=phone,
            source=source,
            status=ContactStatus(status),
            notes=notes,
            last_contact_date=datetime.utcnow()
        )
        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)
        
        # Log activity
        activity = ActivityLog(
            user_id=self.user_id,
            activity_type="contact_added",
            description=f"Added contact: {contact.name} ({contact.email})",
            metadata={"contact_id": contact.id, "source": source}
        )
        self.db.add(activity)
        self.db.commit()
        
        return {
            "id": contact.id,
            "email": contact.email,
            "name": contact.name,
            "status": contact.status.value,
            "created": True
        }
    
    async def get_or_create_contact(self, email: str, name: str = "") -> Dict[str, Any]:
        """Get existing contact or create new one"""
        return await self.add_contact(email, name, source="email")
    
    async def update_contact_status(
        self,
        contact_id: int,
        status: ContactStatus
    ) -> bool:
        """Update contact status"""
        contact = self.db.query(Contact).filter(
            Contact.id == contact_id,
            Contact.owner_id == self.user_id
        ).first()
        
        if contact:
            contact.status = status
            self.db.commit()
            return True
        return False
    
    async def get_contacts(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get contacts with optional filter"""
        query = self.db.query(Contact).filter(Contact.owner_id == self.user_id)
        
        if status:
            query = query.filter(Contact.status == ContactStatus(status))
        
        contacts = query.order_by(Contact.created_at.desc()).all()
        
        return [{
            "id": c.id,
            "email": c.email,
            "name": c.name,
            "company": c.company,
            "phone": c.phone,
            "status": c.status.value,
            "source": c.source,
            "created_at": c.created_at.isoformat()
        } for c in contacts]


class InvoiceTool:
    """Tool for invoice operations"""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
    
    def _generate_invoice_number(self) -> str:
        """Generate unique invoice number"""
        count = self.db.query(Invoice).filter(
            Invoice.owner_id == self.user_id
        ).count()
        return f"INV-{datetime.utcnow().strftime('%Y%m')}-{count + 1:04d}"
    
    async def create_invoice(
        self,
        contact_id: int,
        amount: float,
        description: str,
        items: List[Dict[str, Any]],
        due_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create new invoice"""
        if not due_date:
            due_date = datetime.utcnow() + timedelta(days=30)
        
        invoice = Invoice(
            owner_id=self.user_id,
            contact_id=contact_id,
            invoice_number=self._generate_invoice_number(),
            amount=amount,
            description=description,
            items=items,
            due_date=due_date,
            status=InvoiceStatus.DRAFT
        )
        self.db.add(invoice)
        self.db.commit()
        self.db.refresh(invoice)
        
        # Log activity
        activity = ActivityLog(
            user_id=self.user_id,
            activity_type="invoice_created",
            description=f"Created invoice {invoice.invoice_number} for £{amount}",
            metadata={
                "invoice_id": invoice.id,
                "invoice_number": invoice.invoice_number,
                "amount": amount
            }
        )
        self.db.add(activity)
        self.db.commit()
        
        return {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "amount": amount,
            "status": invoice.status.value,
            "due_date": due_date.isoformat()
        }
    
    async def send_invoice(self, invoice_id: int) -> bool:
        """Send invoice to customer"""
        invoice = self.db.query(Invoice).filter(
            Invoice.id == invoice_id,
            Invoice.owner_id == self.user_id
        ).first()
        
        if invoice:
            invoice.status = InvoiceStatus.SENT
            invoice.sent_at = datetime.utcnow()
            self.db.commit()
            
            # Log activity
            activity = ActivityLog(
                user_id=self.user_id,
                activity_type="invoice_sent",
                description=f"Sent invoice {invoice.invoice_number}",
                metadata={"invoice_id": invoice_id}
            )
            self.db.add(activity)
            self.db.commit()
            return True
        return False
    
    async def mark_paid(self, invoice_id: int) -> bool:
        """Mark invoice as paid"""
        invoice = self.db.query(Invoice).filter(
            Invoice.id == invoice_id,
            Invoice.owner_id == self.user_id
        ).first()
        
        if invoice:
            invoice.status = InvoiceStatus.PAID
            invoice.paid_date = datetime.utcnow()
            self.db.commit()
            return True
        return False


class AnalyticsTool:
    """Tool for analytics and reporting"""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
    
    async def get_weekly_analytics(self, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Get analytics for the current week"""
        uid = user_id or self.user_id
        
        # Calculate week range
        today = datetime.utcnow()
        week_start = today - timedelta(days=today.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
        
        # Revenue from paid invoices
        revenue = self.db.query(func.sum(Invoice.amount)).filter(
            Invoice.owner_id == uid,
            Invoice.status == InvoiceStatus.PAID,
            Invoice.paid_date >= week_start,
            Invoice.paid_date <= week_end
        ).scalar() or 0
        
        # Invoices sent
        invoices_sent = self.db.query(Invoice).filter(
            Invoice.owner_id == uid,
            Invoice.sent_at >= week_start,
            Invoice.sent_at <= week_end
        ).count()
        
        # Invoices paid
        invoices_paid = self.db.query(Invoice).filter(
            Invoice.owner_id == uid,
            Invoice.status == InvoiceStatus.PAID,
            Invoice.paid_date >= week_start,
            Invoice.paid_date <= week_end
        ).count()
        
        # Emails handled
        emails_handled = self.db.query(Email).filter(
            Email.owner_id == uid,
            Email.created_at >= week_start,
            Email.created_at <= week_end
        ).count()
        
        # New contacts
        new_contacts = self.db.query(Contact).filter(
            Contact.owner_id == uid,
            Contact.created_at >= week_start,
            Contact.created_at <= week_end
        ).count()
        
        return {
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "revenue": float(revenue),
            "invoices_sent": invoices_sent,
            "invoices_paid": invoices_paid,
            "emails_handled": emails_handled,
            "new_contacts": new_contacts
        }
    
    async def save_weekly_report(
        self,
        user_id: int,
        analytics: Dict[str, Any],
        report_content: str
    ) -> Dict[str, Any]:
        """Save weekly report"""
        report = WeeklyReport(
            user_id=user_id,
            week_start=datetime.fromisoformat(analytics['week_start']),
            week_end=datetime.fromisoformat(analytics['week_end']),
            revenue=analytics['revenue'],
            invoices_sent=analytics['invoices_sent'],
            invoices_paid=analytics['invoices_paid'],
            emails_handled=analytics['emails_handled'],
            new_contacts=analytics['new_contacts'],
            report_data={"content": report_content}
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        
        return {
            "id": report.id,
            "week_start": analytics['week_start'],
            "week_end": analytics['week_end']
        }
    
    async def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get stats for dashboard"""
        today = datetime.utcnow()
        
        # This month
        month_start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Last month
        last_month_start = (month_start - timedelta(days=1)).replace(day=1)
        last_month_end = month_start - timedelta(seconds=1)
        
        # Current month revenue
        current_revenue = self.db.query(func.sum(Invoice.amount)).filter(
            Invoice.owner_id == self.user_id,
            Invoice.status == InvoiceStatus.PAID,
            Invoice.paid_date >= month_start
        ).scalar() or 0
        
        # Last month revenue
        last_revenue = self.db.query(func.sum(Invoice.amount)).filter(
            Invoice.owner_id == self.user_id,
            Invoice.status == InvoiceStatus.PAID,
            Invoice.paid_date >= last_month_start,
            Invoice.paid_date <= last_month_end
        ).scalar() or 0
        
        # Calculate change
        revenue_change = 0
        if last_revenue > 0:
            revenue_change = ((current_revenue - last_revenue) / last_revenue) * 100
        
        # Emails this month
        current_emails = self.db.query(Email).filter(
            Email.owner_id == self.user_id,
            Email.created_at >= month_start
        ).count()
        
        last_emails = self.db.query(Email).filter(
            Email.owner_id == self.user_id,
            Email.created_at >= last_month_start,
            Email.created_at <= last_month_end
        ).count()
        
        emails_change = 0
        if last_emails > 0:
            emails_change = ((current_emails - last_emails) / last_emails) * 100
        
        # Invoices sent
        current_invoices = self.db.query(Invoice).filter(
            Invoice.owner_id == self.user_id,
            Invoice.sent_at >= month_start
        ).count()
        
        last_invoices = self.db.query(Invoice).filter(
            Invoice.owner_id == self.user_id,
            Invoice.sent_at >= last_month_start,
            Invoice.sent_at <= last_month_end
        ).count()
        
        invoices_change = 0
        if last_invoices > 0:
            invoices_change = ((current_invoices - last_invoices) / last_invoices) * 100
        
        # Total contacts
        total_contacts = self.db.query(Contact).filter(
            Contact.owner_id == self.user_id
        ).count()
        
        last_contacts = self.db.query(Contact).filter(
            Contact.owner_id == self.user_id,
            Contact.created_at <= last_month_end
        ).count()
        
        contacts_change = 0
        if last_contacts > 0:
            contacts_change = ((total_contacts - last_contacts) / last_contacts) * 100
        
        return {
            "total_revenue": float(current_revenue),
            "revenue_change": round(revenue_change, 1),
            "emails_handled": current_emails,
            "emails_change": round(emails_change, 1),
            "invoices_sent": current_invoices,
            "invoices_change": round(invoices_change, 1),
            "total_contacts": total_contacts,
            "contacts_change": round(contacts_change, 1)
        }


class ToolRegistry:
    """Registry of all available tools"""
    
    def __init__(self, db: Session, user_id: int):
        self.email_tool = EmailTool(db, user_id)
        self.crm_tool = CRMTool(db, user_id)
        self.invoice_tool = InvoiceTool(db, user_id)
        self.analytics_tool = AnalyticsTool(db, user_id)
