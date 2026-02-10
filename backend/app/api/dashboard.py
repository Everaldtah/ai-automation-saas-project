from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from app.db.database import get_db
from app.api.auth import get_current_active_user
from app.models.models import User, ActivityLog, Invoice, Email, Contact, InvoiceStatus
from app.models.schemas import DashboardData, DashboardStats, RecentActivity
from app.agents.tools import AnalyticsTool

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get dashboard statistics"""
    analytics = AnalyticsTool(db, current_user.id)
    stats = await analytics.get_dashboard_stats()
    
    return DashboardStats(
        total_revenue=stats['total_revenue'],
        revenue_change=stats['revenue_change'],
        emails_handled=stats['emails_handled'],
        emails_change=stats['emails_change'],
        invoices_sent=stats['invoices_sent'],
        invoices_change=stats['invoices_change'],
        total_contacts=stats['total_contacts'],
        contacts_change=stats['contacts_change']
    )


@router.get("/activities", response_model=List[RecentActivity])
async def get_recent_activities(
    limit: int = 10,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get recent AI activities"""
    activities = db.query(ActivityLog).filter(
        ActivityLog.user_id == current_user.id
    ).order_by(
        ActivityLog.created_at.desc()
    ).limit(limit).all()
    
    return [
        RecentActivity(
            id=act.id,
            activity_type=act.activity_type,
            description=act.description,
            created_at=act.created_at,
            ai_thinking=act.ai_thinking
        )
        for act in activities
    ]


@router.get("/revenue-chart")
async def get_revenue_chart(
    days: int = 30,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get revenue data for chart"""
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get daily revenue
    daily_revenue = db.query(
        func.date(Invoice.paid_date).label('date'),
        func.sum(Invoice.amount).label('revenue')
    ).filter(
        Invoice.owner_id == current_user.id,
        Invoice.status == InvoiceStatus.PAID,
        Invoice.paid_date >= start_date,
        Invoice.paid_date <= end_date
    ).group_by(
        func.date(Invoice.paid_date)
    ).all()
    
    # Fill in missing dates
    revenue_map = {str(r.date): float(r.revenue) for r in daily_revenue}
    
    chart_data = []
    current = start_date
    while current <= end_date:
        date_str = current.strftime('%Y-%m-%d')
        chart_data.append({
            'date': date_str,
            'revenue': revenue_map.get(date_str, 0)
        })
        current += timedelta(days=1)
    
    return chart_data


@router.get("/data", response_model=DashboardData)
async def get_dashboard_data(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all dashboard data"""
    stats = await get_dashboard_stats(current_user, db)
    activities = await get_recent_activities(10, current_user, db)
    revenue_chart = await get_revenue_chart(30, current_user, db)
    
    return DashboardData(
        stats=stats,
        recent_activities=activities,
        revenue_chart=revenue_chart
    )
