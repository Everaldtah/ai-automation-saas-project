from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class SubscriptionTier(str, enum.Enum):
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    AUTOMATION = "automation"


class ContactStatus(str, enum.Enum):
    LEAD = "lead"
    PROSPECT = "prospect"
    CUSTOMER = "customer"
    INACTIVE = "inactive"


class InvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    PAID = "paid"
    OVERDUE = "overdue"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    company_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    role = Column(Enum(UserRole), default=UserRole.USER)
    subscription_tier = Column(Enum(SubscriptionTier), default=SubscriptionTier.FREE)
    stripe_customer_id = Column(String(255))
    stripe_subscription_id = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    contacts = relationship("Contact", back_populates="owner")
    invoices = relationship("Invoice", back_populates="owner")
    emails = relationship("Email", back_populates="owner")
    activities = relationship("ActivityLog", back_populates="user")
    settings = relationship("UserSettings", back_populates="user", uselist=False)


class UserSettings(Base):
    __tablename__ = "user_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    # LLM Settings
    llm_provider = Column(String(50), default="openai")
    openai_api_key = Column(String(255))
    anthropic_api_key = Column(String(255))
    local_llm_url = Column(String(255))
    local_llm_model = Column(String(100))
    
    # Email Settings
    email_imap_server = Column(String(255))
    email_smtp_server = Column(String(255))
    email_username = Column(String(255))
    email_password = Column(String(255))
    auto_reply_enabled = Column(Boolean, default=False)
    
    # Business Settings
    business_name = Column(String(255))
    business_address = Column(Text)
    business_vat = Column(String(50))
    currency = Column(String(3), default="GBP")
    
    # Automation Settings
    weekly_reports_enabled = Column(Boolean, default=True)
    auto_invoice_generation = Column(Boolean, default=False)
    
    user = relationship("User", back_populates="settings")


class Contact(Base):
    __tablename__ = "contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"))
    email = Column(String(255), index=True)
    name = Column(String(255))
    company = Column(String(255))
    phone = Column(String(50))
    status = Column(Enum(ContactStatus), default=ContactStatus.LEAD)
    notes = Column(Text)
    source = Column(String(100))  # email, manual, import
    last_contact_date = Column(DateTime(timezone=True))
    metadata = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    owner = relationship("User", back_populates="contacts")
    invoices = relationship("Invoice", back_populates="contact")


class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"))
    contact_id = Column(Integer, ForeignKey("contacts.id"))
    invoice_number = Column(String(50), unique=True, index=True)
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.DRAFT)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="GBP")
    description = Column(Text)
    due_date = Column(DateTime(timezone=True))
    paid_date = Column(DateTime(timezone=True))
    stripe_payment_intent_id = Column(String(255))
    pdf_url = Column(String(500))
    items = Column(JSON)  # [{"description": "...", "quantity": 1, "unit_price": 100}]
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    sent_at = Column(DateTime(timezone=True))
    
    owner = relationship("User", back_populates="invoices")
    contact = relationship("Contact", back_populates="invoices")


class Email(Base):
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"))
    message_id = Column(String(500), unique=True)
    thread_id = Column(String(500))
    sender = Column(String(255))
    sender_name = Column(String(255))
    recipient = Column(String(255))
    subject = Column(String(500))
    body_text = Column(Text)
    body_html = Column(Text)
    is_incoming = Column(Boolean, default=True)
    is_read = Column(Boolean, default=False)
    ai_reply_generated = Column(Boolean, default=False)
    ai_reply_text = Column(Text)
    ai_reply_sent = Column(Boolean, default=False)
    category = Column(String(50))  # inquiry, support, sales, spam
    sentiment = Column(String(20))  # positive, neutral, negative
    received_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    owner = relationship("User", back_populates="emails")


class ActivityLog(Base):
    __tablename__ = "activity_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    activity_type = Column(String(50))  # email_read, email_sent, invoice_created, etc.
    description = Column(Text)
    metadata = Column(JSON)
    ai_thinking = Column(Text)  # Store AI reasoning
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="activities")


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    week_start = Column(DateTime(timezone=True))
    week_end = Column(DateTime(timezone=True))
    revenue = Column(Float, default=0)
    invoices_sent = Column(Integer, default=0)
    invoices_paid = Column(Integer, default=0)
    emails_handled = Column(Integer, default=0)
    new_contacts = Column(Integer, default=0)
    report_data = Column(JSON)
    sent_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
