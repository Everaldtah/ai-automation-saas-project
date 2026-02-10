"""initial schema

Revision ID: 001_initial
Revises:
Create Date: 2026-02-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=True),
        sa.Column('company_name', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('role', sa.Enum('admin', 'user', name='userrole'), default='user'),
        sa.Column('subscription_tier', sa.Enum('free', 'basic', 'pro', 'automation', name='subscriptiontier'), default='free'),
        sa.Column('stripe_customer_id', sa.String(255), nullable=True),
        sa.Column('stripe_subscription_id', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )

    # User settings table
    op.create_table(
        'user_settings',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), unique=True),
        sa.Column('llm_provider', sa.String(50), default='openai'),
        sa.Column('openai_api_key', sa.String(255), nullable=True),
        sa.Column('anthropic_api_key', sa.String(255), nullable=True),
        sa.Column('local_llm_url', sa.String(255), nullable=True),
        sa.Column('local_llm_model', sa.String(100), nullable=True),
        sa.Column('email_imap_server', sa.String(255), nullable=True),
        sa.Column('email_smtp_server', sa.String(255), nullable=True),
        sa.Column('email_username', sa.String(255), nullable=True),
        sa.Column('email_password', sa.String(255), nullable=True),
        sa.Column('auto_reply_enabled', sa.Boolean(), default=False),
        sa.Column('business_name', sa.String(255), nullable=True),
        sa.Column('business_address', sa.Text(), nullable=True),
        sa.Column('business_vat', sa.String(50), nullable=True),
        sa.Column('currency', sa.String(3), default='GBP'),
        sa.Column('weekly_reports_enabled', sa.Boolean(), default=True),
        sa.Column('auto_invoice_generation', sa.Boolean(), default=False),
    )

    # Contacts table
    op.create_table(
        'contacts',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('owner_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('email', sa.String(255), index=True),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('company', sa.String(255), nullable=True),
        sa.Column('phone', sa.String(50), nullable=True),
        sa.Column('status', sa.Enum('lead', 'prospect', 'customer', 'inactive', name='contactstatus'), default='lead'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('source', sa.String(100), nullable=True),
        sa.Column('last_contact_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Invoices table
    op.create_table(
        'invoices',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('owner_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('contact_id', sa.Integer(), sa.ForeignKey('contacts.id')),
        sa.Column('invoice_number', sa.String(50), unique=True, index=True),
        sa.Column('status', sa.Enum('draft', 'sent', 'paid', 'overdue', name='invoicestatus'), default='draft'),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('currency', sa.String(3), default='GBP'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('due_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('paid_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stripe_payment_intent_id', sa.String(255), nullable=True),
        sa.Column('pdf_url', sa.String(500), nullable=True),
        sa.Column('items', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
    )

    # Emails table
    op.create_table(
        'emails',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('owner_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('message_id', sa.String(500), unique=True, nullable=True),
        sa.Column('thread_id', sa.String(500), nullable=True),
        sa.Column('sender', sa.String(255)),
        sa.Column('sender_name', sa.String(255), nullable=True),
        sa.Column('recipient', sa.String(255)),
        sa.Column('subject', sa.String(500)),
        sa.Column('body_text', sa.Text(), nullable=True),
        sa.Column('body_html', sa.Text(), nullable=True),
        sa.Column('is_incoming', sa.Boolean(), default=True),
        sa.Column('is_read', sa.Boolean(), default=False),
        sa.Column('ai_reply_generated', sa.Boolean(), default=False),
        sa.Column('ai_reply_text', sa.Text(), nullable=True),
        sa.Column('ai_reply_sent', sa.Boolean(), default=False),
        sa.Column('category', sa.String(50), nullable=True),
        sa.Column('sentiment', sa.String(20), nullable=True),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Activity logs table
    op.create_table(
        'activity_logs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('activity_type', sa.String(50)),
        sa.Column('description', sa.Text()),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('ai_thinking', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Weekly reports table
    op.create_table(
        'weekly_reports',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('week_start', sa.DateTime(timezone=True)),
        sa.Column('week_end', sa.DateTime(timezone=True)),
        sa.Column('revenue', sa.Float(), default=0),
        sa.Column('invoices_sent', sa.Integer(), default=0),
        sa.Column('invoices_paid', sa.Integer(), default=0),
        sa.Column('emails_handled', sa.Integer(), default=0),
        sa.Column('new_contacts', sa.Integer(), default=0),
        sa.Column('report_data', sa.JSON(), nullable=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('weekly_reports')
    op.drop_table('activity_logs')
    op.drop_table('emails')
    op.drop_table('invoices')
    op.drop_table('contacts')
    op.drop_table('user_settings')
    op.drop_table('users')

    # Drop enums
    op.execute("DROP TYPE IF EXISTS userrole")
    op.execute("DROP TYPE IF EXISTS subscriptiontier")
    op.execute("DROP TYPE IF EXISTS contactstatus")
    op.execute("DROP TYPE IF EXISTS invoicestatus")
