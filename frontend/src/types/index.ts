// User Types
export interface User {
  id: number;
  email: string;
  full_name?: string;
  company_name?: string;
  is_active: boolean;
  role: 'admin' | 'user';
  subscription_tier: 'free' | 'basic' | 'pro' | 'automation';
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface Token {
  access_token: string;
  token_type: string;
}

// Settings Types
export interface UserSettings {
  id: number;
  user_id: number;
  llm_provider: string;
  openai_api_key?: string;
  anthropic_api_key?: string;
  local_llm_url?: string;
  local_llm_model?: string;
  email_imap_server?: string;
  email_smtp_server?: string;
  email_username?: string;
  email_password?: string;
  auto_reply_enabled: boolean;
  business_name?: string;
  business_address?: string;
  business_vat?: string;
  currency: string;
  weekly_reports_enabled: boolean;
  auto_invoice_generation: boolean;
}

// Contact Types
export type ContactStatus = 'lead' | 'prospect' | 'customer' | 'inactive';

export interface Contact {
  id: number;
  owner_id: number;
  email: string;
  name?: string;
  company?: string;
  phone?: string;
  status: ContactStatus;
  notes?: string;
  source?: string;
  last_contact_date?: string;
  metadata?: Record<string, any>;
  created_at: string;
}

// Invoice Types
export type InvoiceStatus = 'draft' | 'sent' | 'paid' | 'overdue';

export interface InvoiceItem {
  description: string;
  quantity: number;
  unit_price: number;
}

export interface Invoice {
  id: number;
  owner_id: number;
  contact_id: number;
  invoice_number: string;
  status: InvoiceStatus;
  amount: number;
  currency: string;
  description?: string;
  due_date?: string;
  paid_date?: string;
  stripe_payment_intent_id?: string;
  pdf_url?: string;
  items: InvoiceItem[];
  created_at: string;
  sent_at?: string;
}

// Email Types
export interface Email {
  id: number;
  owner_id: number;
  message_id?: string;
  thread_id?: string;
  sender: string;
  sender_name?: string;
  recipient: string;
  subject: string;
  body_text?: string;
  body_html?: string;
  is_incoming: boolean;
  is_read: boolean;
  ai_reply_generated: boolean;
  ai_reply_text?: string;
  ai_reply_sent: boolean;
  category?: string;
  sentiment?: string;
  received_at?: string;
  created_at: string;
}

// Dashboard Types
export interface DashboardStats {
  total_revenue: number;
  revenue_change: number;
  emails_handled: number;
  emails_change: number;
  invoices_sent: number;
  invoices_change: number;
  total_contacts: number;
  contacts_change: number;
}

export interface RecentActivity {
  id: number;
  activity_type: string;
  description: string;
  created_at: string;
  ai_thinking?: string;
}

export interface DashboardData {
  stats: DashboardStats;
  recent_activities: RecentActivity[];
  revenue_chart: Array<{ date: string; revenue: number }>;
}

// AI Agent Types
export interface AIActionResponse {
  success: boolean;
  action: string;
  result?: Record<string, any>;
  thinking?: string;
  error?: string;
}

export interface AgentLog {
  id: number;
  activity_type: string;
  description: string;
  ai_thinking?: string;
  metadata?: Record<string, any>;
  created_at: string;
}

// Billing Types
export interface PricingPlan {
  tier: string;
  name: string;
  price: number;
  price_id?: string;
  description: string;
  features: string[];
}

export interface SubscriptionData {
  tier: string;
  status: string;
  current_period_end?: string;
  cancel_at_period_end?: boolean;
}
