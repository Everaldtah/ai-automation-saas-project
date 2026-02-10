from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"


class SubscriptionTier(str, Enum):
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    AUTOMATION = "automation"


class ContactStatus(str, Enum):
    LEAD = "lead"
    PROSPECT = "prospect"
    CUSTOMER = "customer"
    INACTIVE = "inactive"


class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    OVERDUE = "overdue"


# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    company_name: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    company_name: Optional[str] = None


class User(UserBase):
    id: int
    is_active: bool
    role: UserRole
    subscription_tier: SubscriptionTier
    created_at: datetime
    
    class Config:
        from_attributes = True


# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# Settings Schemas
class UserSettingsBase(BaseModel):
    llm_provider: Optional[str] = "openai"
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    local_llm_url: Optional[str] = None
    local_llm_model: Optional[str] = None
    email_imap_server: Optional[str] = None
    email_smtp_server: Optional[str] = None
    email_username: Optional[str] = None
    email_password: Optional[str] = None
    auto_reply_enabled: bool = False
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    business_vat: Optional[str] = None
    currency: str = "GBP"
    weekly_reports_enabled: bool = True
    auto_invoice_generation: bool = False


class UserSettingsUpdate(BaseModel):
    llm_provider: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    local_llm_url: Optional[str] = None
    local_llm_model: Optional[str] = None
    email_imap_server: Optional[str] = None
    email_smtp_server: Optional[str] = None
    email_username: Optional[str] = None
    email_password: Optional[str] = None
    auto_reply_enabled: Optional[bool] = None
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    business_vat: Optional[str] = None
    currency: Optional[str] = None
    weekly_reports_enabled: Optional[bool] = None
    auto_invoice_generation: Optional[bool] = None


class UserSettings(UserSettingsBase):
    id: int
    user_id: int
    
    class Config:
        from_attributes = True


# Contact Schemas
class ContactBase(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    status: ContactStatus = ContactStatus.LEAD
    notes: Optional[str] = None


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[ContactStatus] = None
    notes: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class Contact(ContactBase):
    id: int
    owner_id: int
    source: Optional[str] = None
    last_contact_date: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Invoice Item Schema
class InvoiceItem(BaseModel):
    description: str
    quantity: float
    unit_price: float


# Invoice Schemas
class InvoiceBase(BaseModel):
    contact_id: int
    amount: float
    currency: str = "GBP"
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    items: List[InvoiceItem]


class InvoiceCreate(InvoiceBase):
    pass


class InvoiceUpdate(BaseModel):
    status: Optional[InvoiceStatus] = None
    amount: Optional[float] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    items: Optional[List[InvoiceItem]] = None


class Invoice(InvoiceBase):
    id: int
    owner_id: int
    invoice_number: str
    status: InvoiceStatus
    paid_date: Optional[datetime] = None
    stripe_payment_intent_id: Optional[str] = None
    pdf_url: Optional[str] = None
    created_at: datetime
    sent_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# Email Schemas
class EmailBase(BaseModel):
    sender: str
    sender_name: Optional[str] = None
    recipient: str
    subject: str
    body_text: Optional[str] = None
    body_html: Optional[str] = None


class EmailCreate(EmailBase):
    message_id: Optional[str] = None
    thread_id: Optional[str] = None
    is_incoming: bool = True
    received_at: Optional[datetime] = None


class EmailUpdate(BaseModel):
    is_read: Optional[bool] = None
    ai_reply_text: Optional[str] = None
    ai_reply_sent: Optional[bool] = None
    category: Optional[str] = None


class Email(EmailBase):
    id: int
    owner_id: int
    message_id: Optional[str] = None
    thread_id: Optional[str] = None
    is_incoming: bool
    is_read: bool
    ai_reply_generated: bool
    ai_reply_text: Optional[str] = None
    ai_reply_sent: bool
    category: Optional[str] = None
    sentiment: Optional[str] = None
    received_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Activity Log Schemas
class ActivityLogBase(BaseModel):
    activity_type: str
    description: str
    metadata: Optional[Dict[str, Any]] = None
    ai_thinking: Optional[str] = None


class ActivityLogCreate(ActivityLogBase):
    pass


class ActivityLog(ActivityLogBase):
    id: int
    user_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Dashboard Schemas
class DashboardStats(BaseModel):
    total_revenue: float
    revenue_change: float
    emails_handled: int
    emails_change: float
    invoices_sent: int
    invoices_change: float
    total_contacts: int
    contacts_change: float


class RecentActivity(BaseModel):
    id: int
    activity_type: str
    description: str
    created_at: datetime
    ai_thinking: Optional[str] = None


class DashboardData(BaseModel):
    stats: DashboardStats
    recent_activities: List[RecentActivity]
    revenue_chart: List[Dict[str, Any]]


# AI Agent Schemas
class AIActionRequest(BaseModel):
    action: str  # read_email, generate_reply, create_invoice, etc.
    params: Optional[Dict[str, Any]] = None


class AIActionResponse(BaseModel):
    success: bool
    action: str
    result: Optional[Dict[str, Any]] = None
    thinking: Optional[str] = None
    error: Optional[str] = None


class AIProcessEmailRequest(BaseModel):
    email_id: int


# Weekly Report Schema
class WeeklyReportData(BaseModel):
    id: int
    week_start: datetime
    week_end: datetime
    revenue: float
    invoices_sent: int
    invoices_paid: int
    emails_handled: int
    new_contacts: int
    report_data: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


# Stripe Schemas
class CreateCheckoutSessionRequest(BaseModel):
    price_id: str


class CreateCheckoutSessionResponse(BaseModel):
    session_id: str
    url: str


class SubscriptionData(BaseModel):
    tier: SubscriptionTier
    status: str
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: bool = False
