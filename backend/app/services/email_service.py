import imaplib
import email
from email.header import decode_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import aiosmtplib
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.models import Email, UserSettings


class EmailService:
    """Service for reading and sending emails via IMAP/SMTP"""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
        self.settings = db.query(UserSettings).filter(
            UserSettings.user_id == user_id
        ).first()
    
    def _get_imap_connection(self):
        """Create IMAP connection"""
        if not self.settings or not self.settings.email_username:
            raise ValueError("Email settings not configured")
        
        mail = imaplib.IMAP4_SSL(
            self.settings.email_imap_server or settings.email_imap_server,
            settings.email_imap_port
        )
        mail.login(
            self.settings.email_username,
            self.settings.email_password or settings.email_password
        )
        return mail
    
    async def fetch_new_emails(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch new emails from inbox"""
        try:
            mail = self._get_imap_connection()
            mail.select("inbox")
            
            # Search for all emails
            _, messages = mail.search(None, "ALL")
            email_ids = messages[0].split()
            
            # Get last 'limit' emails
            email_ids = email_ids[-limit:]
            
            fetched_emails = []
            
            for email_id in email_ids:
                _, msg_data = mail.fetch(email_id, "(RFC822)")
                raw_email = msg_data[0][1]
                
                # Parse email
                msg = email.message_from_bytes(raw_email)
                
                # Extract data
                subject = self._decode_header(msg.get("Subject", ""))
                sender = self._decode_header(msg.get("From", ""))
                sender_email = self._extract_email(sender)
                sender_name = self._extract_name(sender)
                recipient = self._decode_header(msg.get("To", ""))
                message_id = msg.get("Message-ID", "")
                date_str = msg.get("Date", "")
                
                # Get body
                body_text, body_html = self._get_body(msg)
                
                # Check if already exists
                existing = self.db.query(Email).filter(
                    Email.owner_id == self.user_id,
                    Email.message_id == message_id
                ).first()
                
                if not existing and message_id:
                    # Save to database
                    email_record = Email(
                        owner_id=self.user_id,
                        message_id=message_id,
                        thread_id=msg.get("Thread-Topic", ""),
                        sender=sender_email,
                        sender_name=sender_name,
                        recipient=recipient,
                        subject=subject,
                        body_text=body_text[:10000] if body_text else None,
                        body_html=body_html[:10000] if body_html else None,
                        is_incoming=True,
                        is_read=False,
                        received_at=datetime.utcnow()
                    )
                    self.db.add(email_record)
                    self.db.commit()
                    self.db.refresh(email_record)
                    
                    fetched_emails.append({
                        "id": email_record.id,
                        "sender": sender_email,
                        "subject": subject,
                        "preview": body_text[:200] if body_text else ""
                    })
            
            mail.close()
            mail.logout()
            
            return fetched_emails
            
        except Exception as e:
            print(f"Error fetching emails: {e}")
            return []
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        body_text: str,
        body_html: Optional[str] = None,
        reply_to: Optional[str] = None
    ) -> bool:
        """Send email via SMTP"""
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.settings.email_username if self.settings else settings.email_username
            msg["To"] = to_email
            
            if reply_to:
                msg["Reply-To"] = reply_to
            
            # Add text part
            msg.attach(MIMEText(body_text, "plain"))
            
            # Add HTML part if provided
            if body_html:
                msg.attach(MIMEText(body_html, "html"))
            
            # Send
            await aiosmtplib.send(
                msg,
                hostname=self.settings.email_smtp_server if self.settings else settings.email_smtp_server,
                port=settings.email_smtp_port,
                username=self.settings.email_username if self.settings else settings.email_username,
                password=self.settings.email_password if self.settings else settings.email_password,
                start_tls=True
            )
            
            # Save sent email to database
            sent_email = Email(
                owner_id=self.user_id,
                sender=self.settings.email_username if self.settings else settings.email_username,
                recipient=to_email,
                subject=subject,
                body_text=body_text,
                body_html=body_html,
                is_incoming=False,
                is_read=True,
                received_at=datetime.utcnow()
            )
            self.db.add(sent_email)
            self.db.commit()
            
            return True
            
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    async def send_reply(
        self,
        original_email_id: int,
        reply_text: str
    ) -> bool:
        """Send reply to an email"""
        original = self.db.query(Email).filter(
            Email.id == original_email_id,
            Email.owner_id == self.user_id
        ).first()
        
        if not original:
            return False
        
        subject = f"Re: {original.subject}"
        if not original.subject.startswith("Re:"):
            subject = f"Re: {original.subject}"
        
        # Add quote of original
        full_reply = f"{reply_text}\n\n--- Original Message ---\nFrom: {original.sender}\nSubject: {original.subject}\n\n{original.body_text[:500] if original.body_text else ''}"
        
        success = await self.send_email(
            to_email=original.sender,
            subject=subject,
            body_text=full_reply
        )
        
        if success:
            original.ai_reply_sent = True
            self.db.commit()
        
        return success
    
    def _decode_header(self, header: str) -> str:
        """Decode email header"""
        if not header:
            return ""
        
        decoded_parts = decode_header(header)
        decoded_string = ""
        
        for part, charset in decoded_parts:
            if isinstance(part, bytes):
                try:
                    decoded_string += part.decode(charset or "utf-8", errors="replace")
                except:
                    decoded_string += part.decode("utf-8", errors="replace")
            else:
                decoded_string += part
        
        return decoded_string
    
    def _extract_email(self, from_header: str) -> str:
        """Extract email address from From header"""
        import re
        match = re.search(r'<([^>]+)>', from_header)
        if match:
            return match.group(1)
        # If no angle brackets, assume it's just the email
        if '@' in from_header:
            return from_header.strip()
        return ""
    
    def _extract_name(self, from_header: str) -> str:
        """Extract name from From header"""
        import re
        # Remove email part
        name = re.sub(r'<[^>]+>', '', from_header).strip()
        # Remove quotes
        name = name.strip('"').strip("'")
        return name if name else ""
    
    def _get_body(self, msg) -> tuple:
        """Extract text and HTML body from email"""
        text = ""
        html = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition", ""))
                
                if "attachment" not in content_disposition:
                    try:
                        body = part.get_payload(decode=True)
                        if body:
                            charset = part.get_content_charset() or "utf-8"
                            decoded_body = body.decode(charset, errors="replace")
                            
                            if content_type == "text/plain":
                                text = decoded_body
                            elif content_type == "text/html":
                                html = decoded_body
                    except:
                        pass
        else:
            try:
                body = msg.get_payload(decode=True)
                if body:
                    charset = msg.get_content_charset() or "utf-8"
                    decoded_body = body.decode(charset, errors="replace")
                    
                    if msg.get_content_type() == "text/plain":
                        text = decoded_body
                    elif msg.get_content_type() == "text/html":
                        html = decoded_body
            except:
                pass
        
        return text, html
