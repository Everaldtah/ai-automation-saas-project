from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.pdfgen import canvas
import os

from app.models.models import Invoice, Contact, UserSettings, User


class InvoiceService:
    """Service for generating PDF invoices"""
    
    def __init__(self, db: Session):
        self.db = db
        self.output_dir = "./invoices"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_invoice_pdf(self, invoice_id: int) -> Optional[str]:
        """Generate PDF invoice and return file path"""
        invoice = self.db.query(Invoice).filter(Invoice.id == invoice_id).first()
        if not invoice:
            return None
        
        contact = self.db.query(Contact).filter(Contact.id == invoice.contact_id).first()
        owner = self.db.query(User).filter(User.id == invoice.owner_id).first()
        settings = self.db.query(UserSettings).filter(
            UserSettings.user_id == invoice.owner_id
        ).first()
        
        # Generate filename
        filename = f"{invoice.invoice_number}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        # Create PDF
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=20*mm,
            leftMargin=20*mm,
            topMargin=20*mm,
            bottomMargin=20*mm
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.HexColor('#1a1a2e')
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=6,
            textColor=colors.HexColor('#16213e')
        )
        
        # Header
        elements.append(Paragraph("INVOICE", title_style))
        elements.append(Spacer(1, 10))
        
        # Invoice info
        invoice_data = [
            ["Invoice Number:", invoice.invoice_number],
            ["Date:", invoice.created_at.strftime("%Y-%m-%d")],
            ["Due Date:", invoice.due_date.strftime("%Y-%m-%d") if invoice.due_date else "N/A"],
            ["Status:", invoice.status.value.upper()]
        ]
        
        invoice_table = Table(invoice_data, colWidths=[40*mm, 60*mm])
        invoice_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(invoice_table)
        elements.append(Spacer(1, 20))
        
        # From / To section
        from_text = f"""
        <b>From:</b><br/>
        {settings.business_name or owner.full_name or owner.email}<br/>
        {settings.business_address or ''}<br/>
        {f"VAT: {settings.business_vat}" if settings and settings.business_vat else ''}
        """
        
        to_text = f"""
        <b>To:</b><br/>
        {contact.name or contact.email}<br/>
        {contact.company or ''}<br/>
        {contact.email}<br/>
        {contact.phone or ''}
        """
        
        from_to_data = [[Paragraph(from_text, styles['Normal']), Paragraph(to_text, styles['Normal'])]]
        from_to_table = Table(from_to_data, colWidths=[85*mm, 85*mm])
        from_to_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        elements.append(from_to_table)
        elements.append(Spacer(1, 30))
        
        # Items table
        elements.append(Paragraph("Invoice Items", heading_style))
        elements.append(Spacer(1, 10))
        
        items_data = [["Description", "Quantity", "Unit Price", "Total"]]
        
        if invoice.items:
            for item in invoice.items:
                qty = float(item.get('quantity', 1))
                price = float(item.get('unit_price', 0))
                total = qty * price
                items_data.append([
                    item.get('description', ''),
                    str(qty),
                    f"£{price:.2f}",
                    f"£{total:.2f}"
                ])
        
        items_table = Table(items_data, colWidths=[80*mm, 25*mm, 35*mm, 30*mm])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        elements.append(items_table)
        elements.append(Spacer(1, 20))
        
        # Total
        total_data = [
            ["", "", "Subtotal:", f"£{invoice.amount:.2f}"],
            ["", "", "Tax:", "£0.00"],
            ["", "", "Total:", f"£{invoice.amount:.2f}"]
        ]
        
        total_table = Table(total_data, colWidths=[80*mm, 25*mm, 35*mm, 30*mm])
        total_table.setStyle(TableStyle([
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTNAME', (3, 2), (3, 2), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
            ('LINEABOVE', (2, 2), (-1, 2), 2, colors.HexColor('#16213e')),
        ]))
        elements.append(total_table)
        elements.append(Spacer(1, 30))
        
        # Footer
        footer_text = """
        <i>Thank you for your business!</i><br/>
        Payment terms: 30 days from invoice date
        """
        elements.append(Paragraph(footer_text, styles['Normal']))
        
        # Build PDF
        doc.build(elements)
        
        # Update invoice with PDF URL
        invoice.pdf_url = filepath
        self.db.commit()
        
        return filepath
    
    def get_invoice_pdf(self, invoice_id: int) -> Optional[bytes]:
        """Get invoice PDF as bytes"""
        invoice = self.db.query(Invoice).filter(Invoice.id == invoice_id).first()
        
        if not invoice:
            return None
        
        # Generate if not exists
        if not invoice.pdf_url or not os.path.exists(invoice.pdf_url):
            filepath = self.generate_invoice_pdf(invoice_id)
            if not filepath:
                return None
            invoice.pdf_url = filepath
            self.db.commit()
        
        # Read and return
        with open(invoice.pdf_url, 'rb') as f:
            return f.read()
