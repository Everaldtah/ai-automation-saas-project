from typing import Dict, Any, List, Optional
from datetime import datetime
import json
from sqlalchemy.orm import Session

from app.agents.llm_router import LLMRouter
from app.agents.memory import agent_memory
from app.agents.tools import ToolRegistry
from app.models.models import ActivityLog, UserSettings
from app.models.schemas import AIActionResponse


class BusinessAgent:
    """
    Autonomous Business Agent that handles:
    - Email reading and intelligent replies
    - Invoice generation
    - CRM updates
    - Weekly reporting
    
    Follows the OODA loop: Observe → Orient → Decide → Act
    """
    
    SYSTEM_PROMPT = """You are an AI Business Automation Agent. Your job is to help run a small business by:
1. Reading and intelligently replying to business emails
2. Generating and sending invoices
3. Tracking leads and customers in the CRM
4. Sending weekly business reports

When processing tasks:
- Analyze the context carefully
- Use available tools when appropriate
- Provide professional, helpful responses
- Think step by step about what needs to be done
- Always maintain a business-appropriate tone

You have access to tools for:
- Email operations (read, send, reply)
- Invoice generation (create PDF, send)
- CRM operations (add contacts, update status)
- Business analytics (generate reports)

Think through your actions and explain your reasoning."""

    def __init__(self, user_id: int, db: Session, provider: Optional[str] = None):
        self.user_id = user_id
        self.db = db
        self.llm = LLMRouter(provider)
        self.tools = ToolRegistry(db, user_id)
        self.thinking_log = []
        
        # Load user settings
        self.settings = db.query(UserSettings).filter(
            UserSettings.user_id == user_id
        ).first()
    
    def _log_thinking(self, step: str, thought: str):
        """Log the agent's thinking process"""
        self.thinking_log.append({
            "step": step,
            "thought": thought,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def _save_activity(self, activity_type: str, description: str, metadata: Dict = None):
        """Save activity to database"""
        thinking = "\n".join([f"{t['step']}: {t['thought']}" for t in self.thinking_log])
        
        activity = ActivityLog(
            user_id=self.user_id,
            activity_type=activity_type,
            description=description,
            metadata=metadata or {},
            ai_thinking=thinking
        )
        self.db.add(activity)
        self.db.commit()
    
    async def process_email(self, email_id: int) -> AIActionResponse:
        """
        Process an incoming email:
        1. Read and understand the email
        2. Determine intent (inquiry, support, sales, etc.)
        3. Generate appropriate reply
        4. Create invoice if payment requested
        5. Add contact to CRM
        """
        self.thinking_log = []
        
        try:
            # OBSERVE: Get email data
            self._log_thinking("OBSERVE", f"Fetching email {email_id}")
            email_data = await self.tools.email_tool.get_email(email_id)
            
            if not email_data:
                return AIActionResponse(
                    success=False,
                    action="process_email",
                    error="Email not found"
                )
            
            # ORIENT: Get context from memory
            self._log_thinking("ORIENT", "Gathering context from memory")
            context = agent_memory.get_context_for_task(
                self.user_id,
                email_data['subject'] + " " + email_data.get('body_text', ''),
                self.db
            )
            
            # DECIDE: Analyze email and decide actions
            self._log_thinking("DECIDE", "Analyzing email content and deciding actions")
            
            messages = [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": f"""Context: {context}

Process this incoming email and decide what actions to take:

From: {email_data.get('sender_name', email_data['sender'])} <{email_data['sender']}>
Subject: {email_data['subject']}
Body: {email_data.get('body_text', '')[:2000]}

Analyze:
1. What is the email about? (inquiry, support, sales, complaint, etc.)
2. What is the sentiment? (positive, neutral, negative)
3. Should we reply? If yes, draft a professional response.
4. Is this a new lead/customer that should be added to CRM?
5. Is there a payment request that needs an invoice?

Respond in JSON format:
{{
    "category": "inquiry|support|sales|complaint|spam|other",
    "sentiment": "positive|neutral|negative",
    "should_reply": true|false,
    "reply_draft": "...",
    "add_to_crm": true|false,
    "crm_data": {{"name": "...", "company": "..."}},
    "create_invoice": true|false,
    "invoice_data": {{"amount": 100, "description": "..."}},
    "reasoning": "..."
}}"""}
            ]
            
            response = await self.llm.chat_completion(
                messages=messages,
                temperature=0.3
            )
            
            # Parse AI decision
            try:
                content = response['content']
                # Extract JSON from response
                if '```json' in content:
                    content = content.split('```json')[1].split('```')[0]
                elif '```' in content:
                    content = content.split('```')[1].split('```')[0]
                
                decision = json.loads(content.strip())
            except json.JSONDecodeError:
                # Fallback parsing
                decision = self._parse_decision_from_text(content)
            
            # ACT: Execute decisions
            results = {
                "email_processed": True,
                "category": decision.get('category', 'other'),
                "sentiment": decision.get('sentiment', 'neutral'),
                "actions_taken": []
            }
            
            # Update email with analysis
            await self.tools.email_tool.update_email_analysis(
                email_id,
                category=decision.get('category'),
                sentiment=decision.get('sentiment')
            )
            
            # Add to CRM if decided
            if decision.get('add_to_crm'):
                self._log_thinking("ACT", "Adding contact to CRM")
                crm_data = decision.get('crm_data', {})
                contact = await self.tools.crm_tool.add_contact(
                    email=email_data['sender'],
                    name=crm_data.get('name', email_data.get('sender_name', '')),
                    company=crm_data.get('company'),
                    source="email",
                    status="lead"
                )
                results['actions_taken'].append("added_to_crm")
                results['contact_id'] = contact['id']
            
            # Generate reply if decided
            if decision.get('should_reply') and decision.get('reply_draft'):
                self._log_thinking("ACT", "Generating email reply")
                reply_text = decision['reply_draft']
                
                # Store reply draft
                await self.tools.email_tool.save_reply_draft(email_id, reply_text)
                results['actions_taken'].append("reply_draft_generated")
                results['reply_draft'] = reply_text
                
                # Auto-send if enabled
                if self.settings and self.settings.auto_reply_enabled:
                    await self.tools.email_tool.send_reply(email_id, reply_text)
                    results['actions_taken'].append("reply_sent")
            
            # Create invoice if decided
            if decision.get('create_invoice') and decision.get('invoice_data'):
                self._log_thinking("ACT", "Creating invoice")
                inv_data = decision['invoice_data']
                
                # Get or create contact
                contact = await self.tools.crm_tool.get_or_create_contact(
                    email=email_data['sender'],
                    name=email_data.get('sender_name', '')
                )
                
                invoice = await self.tools.invoice_tool.create_invoice(
                    contact_id=contact['id'],
                    amount=inv_data.get('amount', 0),
                    description=inv_data.get('description', ''),
                    items=[{
                        "description": inv_data.get('description', 'Service'),
                        "quantity": 1,
                        "unit_price": inv_data.get('amount', 0)
                    }]
                )
                results['actions_taken'].append("invoice_created")
                results['invoice_id'] = invoice['id']
                
                # Send invoice if auto-generation enabled
                if self.settings and self.settings.auto_invoice_generation:
                    await self.tools.invoice_tool.send_invoice(invoice['id'])
                    results['actions_taken'].append("invoice_sent")
            
            # Store memory of this interaction
            agent_memory.add_memory(
                self.user_id,
                f"Processed email from {email_data['sender']} about {decision.get('category')}",
                memory_type="email_interaction",
                metadata={
                    "email_id": email_id,
                    "sender": email_data['sender'],
                    "category": decision.get('category'),
                    "actions": results['actions_taken']
                }
            )
            
            # Save activity
            self._save_activity(
                "email_processed",
                f"Processed email from {email_data['sender']}: {decision.get('category')}",
                results
            )
            
            return AIActionResponse(
                success=True,
                action="process_email",
                result=results,
                thinking=json.dumps(self.thinking_log)
            )
            
        except Exception as e:
            self._log_thinking("ERROR", str(e))
            return AIActionResponse(
                success=False,
                action="process_email",
                error=str(e),
                thinking=json.dumps(self.thinking_log)
            )
    
    async def generate_weekly_report(self) -> AIActionResponse:
        """Generate weekly business report"""
        self.thinking_log = []
        
        try:
            self._log_thinking("OBSERVE", "Gathering weekly business data")
            
            # Get analytics data
            analytics = await self.tools.analytics_tool.get_weekly_analytics(self.user_id)
            
            # Generate report with AI
            messages = [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": f"""Generate a weekly business report based on this data:

Week: {analytics['week_start']} to {analytics['week_end']}
Revenue: £{analytics['revenue']}
Invoices Sent: {analytics['invoices_sent']}
Invoices Paid: {analytics['invoices_paid']}
Emails Handled: {analytics['emails_handled']}
New Contacts: {analytics['new_contacts']}

Provide:
1. A brief executive summary
2. Key highlights
3. Areas for attention
4. Suggestions for next week

Keep it professional and concise."""}
            ]
            
            response = await self.llm.chat_completion(
                messages=messages,
                temperature=0.5
            )
            
            report_content = response['content']
            
            # Save report
            report = await self.tools.analytics_tool.save_weekly_report(
                self.user_id,
                analytics,
                report_content
            )
            
            # Store memory
            agent_memory.add_memory(
                self.user_id,
                f"Generated weekly report: £{analytics['revenue']} revenue, {analytics['emails_handled']} emails handled",
                memory_type="weekly_report",
                metadata=analytics
            )
            
            self._save_activity(
                "weekly_report_generated",
                f"Generated weekly report with £{analytics['revenue']} revenue",
                analytics
            )
            
            return AIActionResponse(
                success=True,
                action="generate_weekly_report",
                result={
                    "report_id": report['id'],
                    "content": report_content,
                    **analytics
                },
                thinking=json.dumps(self.thinking_log)
            )
            
        except Exception as e:
            return AIActionResponse(
                success=False,
                action="generate_weekly_report",
                error=str(e)
            )
    
    def _parse_decision_from_text(self, text: str) -> Dict[str, Any]:
        """Fallback parser for AI decisions when JSON parsing fails"""
        decision = {
            "category": "other",
            "sentiment": "neutral",
            "should_reply": False,
            "add_to_crm": False,
            "create_invoice": False,
            "reasoning": text[:500]
        }
        
        text_lower = text.lower()
        
        # Detect category
        if 'inquiry' in text_lower:
            decision['category'] = 'inquiry'
        elif 'support' in text_lower:
            decision['category'] = 'support'
        elif 'sales' in text_lower:
            decision['category'] = 'sales'
        elif 'complaint' in text_lower:
            decision['category'] = 'complaint'
        
        # Detect sentiment
        if 'positive' in text_lower:
            decision['sentiment'] = 'positive'
        elif 'negative' in text_lower:
            decision['sentiment'] = 'negative'
        
        # Detect actions
        if 'reply' in text_lower or 'respond' in text_lower:
            decision['should_reply'] = True
            # Extract reply draft
            if 'draft:' in text_lower or 'response:' in text_lower:
                parts = text.split(':', 2)
                if len(parts) > 1:
                    decision['reply_draft'] = parts[-1].strip()[:1000]
        
        if 'crm' in text_lower or 'contact' in text_lower:
            decision['add_to_crm'] = True
        
        if 'invoice' in text_lower:
            decision['create_invoice'] = True
        
        return decision
